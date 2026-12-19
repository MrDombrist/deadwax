"""Custom Shop: build models, their option groups and options, rules between options

Example for an electric guitar:
    BuildModel "electric"  ->  OptionGroup "body_shape"  ->  Option "offset", "single_cut" ...
                           ->  OptionGroup "pickups"     ->  Option "hh", "sss" ...
    OptionRule: pickups=sss requires body_shape=offset
"""

import enum
import uuid

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, SmallInteger, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Timestamps, UUIDPk


class BuildKind(enum.StrEnum):
    turntable = "turntable"
    acoustic = "acoustic"
    electric = "electric"


class BuildModel(UUIDPk, Base):
    __tablename__ = "build_models"

    code: Mapped[str] = mapped_column(String(40), unique=True)
    kind: Mapped[BuildKind] = mapped_column(Enum(BuildKind, name="build_kind"))
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(500))
    base_price_cents: Mapped[int] = mapped_column(Integer)
    base_lead_days: Mapped[int] = mapped_column(SmallInteger)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    groups: Mapped[list["OptionGroup"]] = relationship(
        order_by="OptionGroup.position", cascade="all, delete-orphan"
    )
    rules: Mapped[list["OptionRule"]] = relationship(cascade="all, delete-orphan")


class OptionGroup(UUIDPk, Base):
    __tablename__ = "option_groups"
    __table_args__ = (UniqueConstraint("model_id", "code", name="uq_option_groups_model_code"),)

    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("build_models.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(80))
    position: Mapped[int] = mapped_column(SmallInteger, default=0)

    options: Mapped[list["Option"]] = relationship(
        order_by="Option.position", cascade="all, delete-orphan"
    )


class Option(UUIDPk, Base):
    __tablename__ = "options"
    __table_args__ = (UniqueConstraint("group_id", "code", name="uq_options_group_code"),)

    group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("option_groups.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(40))
    name: Mapped[str] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(String(300))
    price_delta_cents: Mapped[int] = mapped_column(Integer, default=0)
    lead_delta_days: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    position: Mapped[int] = mapped_column(SmallInteger, default=0)
    # what the 3d viewer needs: {"node": "Pickups_HH", "color": "#8b1a0e", "texture": "..."}
    viewer: Mapped[dict] = mapped_column(JSONB, default=dict)


class RuleKind(enum.StrEnum):
    requires = "requires"
    excludes = "excludes"


class OptionRule(UUIDPk, Base):
    """if <group>=<option> is picked then <target_group>=<target_option> is required/excluded"""

    __tablename__ = "option_rules"

    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("build_models.id", ondelete="CASCADE"))
    kind: Mapped[RuleKind] = mapped_column(Enum(RuleKind, name="rule_kind"))
    group_code: Mapped[str] = mapped_column(String(40))
    option_code: Mapped[str] = mapped_column(String(40))
    target_group_code: Mapped[str] = mapped_column(String(40))
    target_option_code: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(200))


class Build(UUIDPk, Timestamps, Base):
    __tablename__ = "builds"

    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("build_models.id"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    # short code for share links: /custom/b/7Kq2mX9p
    share_code: Mapped[str] = mapped_column(String(12), unique=True)
    selections: Mapped[dict] = mapped_column(JSONB)  # {"body_shape": "offset", ...}
    price_cents: Mapped[int] = mapped_column(Integer)  # always computed on the server
    lead_days: Mapped[int] = mapped_column(SmallInteger)
    title: Mapped[str | None] = mapped_column(String(80))

    model: Mapped[BuildModel] = relationship()
