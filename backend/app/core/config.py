import hashlib
import hmac
import os
from functools import lru_cache
from typing import Literal, Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import AliasChoices, Field, PostgresDsn, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_DB = "postgresql+asyncpg://deadwax:deadwax@127.0.0.1:5433/deadwax"


class Settings(BaseSettings):
    """All config comes from env vars (or .env locally). Nothing secret is hardcoded"""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="DW_", extra="ignore")

    env: Literal["local", "test", "production"] = "local"
    project_name: str = "Deadwax API"
    api_prefix: str = "/api/v1"

    # DATABASE_URL is the name neon and most hosts use
    database_url: PostgresDsn = Field(
        default=PostgresDsn(LOCAL_DB),
        validation_alias=AliasChoices("DW_DATABASE_URL", "DATABASE_URL"),
    )
    # direct (not pooled) connection for migrations, neon gives it as DATABASE_URL_UNPOOLED
    migration_database_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("DW_MIGRATION_DATABASE_URL", "DATABASE_URL_UNPOOLED"),
    )
    # migrate and seed an empty database on the first request, on by itself on a host
    auto_migrate: bool = False
    # built site (frontend/dist), when set the api serves it too, one origin for everything
    static_dir: str | None = None
    db_echo: bool = False
    # true on serverless hosts like vercel: no local pool, neon pooler does it
    db_serverless: bool = False

    jwt_secret: SecretStr = SecretStr("change-me-in-env-at-least-32-characters!")
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_issuer: str = "deadwax"
    jwt_audience: str = "deadwax-web"
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 14

    # brute force protection
    login_max_failures: int = 5
    login_lockout_min: int = 15
    auth_rate_limit_per_min: int = 20
    default_rate_limit_per_min: int = 240

    # refresh cookie: Secure is off only in tests, httpx does not send secure cookies over http
    refresh_cookie_name: str = "dw_refresh"
    cookie_secure: bool = True
    # behind a host proxy the client ip comes in x-forwarded-for, locally we take the socket peer
    trust_proxy: bool = False

    search_timeout_ms: int = 2000

    cors_origins: list[str] = ["http://localhost:5173"]
    max_body_bytes: int = 1_000_000

    @field_validator("database_url", "migration_database_url", mode="before")
    @classmethod
    def force_async_driver(cls, v: str | None) -> str | None:
        if v is None:
            return None
        # hosts like neon or render give plain postgres:// urls
        v = str(v)
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                v = "postgresql+asyncpg://" + v[len(prefix) :]
        # neon puts libpq options in the url, asyncpg knows only ssl
        parts = urlsplit(v)
        query = []
        for k, val in parse_qsl(parts.query):
            if k == "sslmode":
                query.append(("ssl", val))
            elif k != "channel_binding":
                query.append((k, val))
        return urlunsplit(parts._replace(query=urlencode(query)))

    @field_validator("jwt_secret")
    @classmethod
    def secret_long_enough(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError("DW_JWT_SECRET must be at least 32 characters")
        return v

    @model_validator(mode="after")
    def host_defaults(self) -> Self:
        # hosts announce themselves in env, no need to set the same flags by hand
        on_vercel = bool(os.environ.get("VERCEL"))
        on_hf_space = bool(os.environ.get("SPACE_ID"))
        if on_vercel or on_hf_space:
            self.env = "production"
            self.trust_proxy = True
            self.auto_migrate = True
        if on_vercel:
            self.db_serverless = True
        return self

    @model_validator(mode="after")
    def real_secret_in_production(self) -> Self:
        default = "change-me" in self.jwt_secret.get_secret_value()
        db = str(self.database_url)
        if self.is_production and default and db != LOCAL_DB:
            # no extra secret to copy around: the signing key comes from the database
            # password the host already keeps secret. DW_JWT_SECRET overrides it
            key = hmac.new(db.encode(), b"deadwax-jwt-v1", hashlib.sha256).hexdigest()
            self.jwt_secret = SecretStr(key)
        if self.is_production and "change-me" in self.jwt_secret.get_secret_value():
            raise ValueError("set DW_JWT_SECRET, the default one is public in the repo")
        return self

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
