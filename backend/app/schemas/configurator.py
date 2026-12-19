from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.models import BuildKind, RuleKind
from app.schemas.common import In, Out

Code = Annotated[str, StringConstraints(pattern=r"^[a-z0-9-]{1,40}$")]
ShareCode = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9]{8}$")]


class OptionOut(Out):
    code: str
    name: str
    description: str | None = None
    price_delta_cents: int
    lead_delta_days: int
    is_default: bool
    viewer: dict


class GroupOut(Out):
    code: str
    name: str
    options: list[OptionOut]


class RuleOut(Out):
    kind: RuleKind
    group_code: str
    option_code: str
    target_group_code: str
    target_option_code: str
    message: str


class ModelCard(Out):
    code: str
    kind: BuildKind
    name: str
    description: str | None = None
    base_price_cents: int
    base_lead_days: int


class ModelOut(ModelCard):
    groups: list[GroupOut]
    rules: list[RuleOut]


class QuoteIn(In):
    model: Code
    # only option codes come from the client. Prices never do
    selections: dict[Code, Code] = Field(default_factory=dict, max_length=20)


class QuoteLine(Out):
    group: str
    group_name: str
    option: str
    option_name: str
    price_delta_cents: int
    lead_delta_days: int


class QuoteOut(Out):
    model: str
    selections: dict[str, str]
    price_cents: int
    lead_days: int
    lines: list[QuoteLine]
    valid: bool
    problems: list[str]


class BuildCreate(QuoteIn):
    title: str | None = Field(default=None, min_length=1, max_length=80)


class BuildOut(Out):
    share_code: str
    model: str
    model_name: str
    title: str | None
    selections: dict[str, str]
    price_cents: int
    lead_days: int
    # prices can move after a build is saved, the page shows both
    current_price_cents: int
    still_buildable: bool
    created_at: datetime
