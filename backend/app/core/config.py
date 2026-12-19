from functools import lru_cache
from typing import Literal, Self
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import Field, PostgresDsn, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All config comes from env vars (or .env locally). Nothing secret is hardcoded"""

    model_config = SettingsConfigDict(env_file=".env", env_prefix="DW_", extra="ignore")

    env: Literal["local", "test", "production"] = "local"
    project_name: str = "Deadwax API"
    api_prefix: str = "/api/v1"

    database_url: PostgresDsn = Field(
        default=PostgresDsn("postgresql+asyncpg://deadwax:deadwax@127.0.0.1:5433/deadwax")
    )
    db_echo: bool = False
    # true on vercel: no local pool, neon pooler does it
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
    # behind vercel the client ip comes in x-forwarded-for, locally we take the socket peer
    trust_proxy: bool = False

    search_timeout_ms: int = 2000

    cors_origins: list[str] = ["http://localhost:5173"]
    max_body_bytes: int = 1_000_000

    @field_validator("database_url", mode="before")
    @classmethod
    def force_async_driver(cls, v: str) -> str:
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
    def real_secret_in_production(self) -> Self:
        if self.is_production and "change-me" in self.jwt_secret.get_secret_value():
            raise ValueError("set DW_JWT_SECRET, the default one is public in the repo")
        return self

    @property
    def is_production(self) -> bool:
        return self.env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
