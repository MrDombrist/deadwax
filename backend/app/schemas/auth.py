import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.models import Role
from app.schemas.common import In, Out
from app.security.passwords import password_problem


class RegisterIn(In):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    display_name: str = Field(min_length=2, max_length=60)

    @field_validator("email")
    @classmethod
    def lower(cls, v: str) -> str:
        return v.lower()

    @model_validator(mode="after")
    def strong_password(self) -> "RegisterIn":
        if problem := password_problem(self.password, self.email):
            raise ValueError(problem)
        return self


class LoginIn(In):
    email: EmailStr
    # no strength rules here, only a cap so nobody hashes a megabyte
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def lower(cls, v: str) -> str:
        return v.lower()


class TokenOut(Out):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105 not a password
    expires_in: int


class UserOut(Out):
    id: uuid.UUID
    email: str
    display_name: str
    role: Role
    created_at: datetime


class SessionOut(TokenOut):
    user: UserOut


class ProfileUpdate(In):
    display_name: str = Field(min_length=2, max_length=60)


class PasswordChange(In):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class AccountDelete(In):
    password: str = Field(min_length=1, max_length=128)
