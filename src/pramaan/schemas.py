"""Typed records shared by every stage. Strict: unknown statuses, bool amounts and missing IDs fail."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator, model_validator

Status = Literal["accept", "review", "abstain"]
Task = Literal["payable_now", "invoice_total"]
Variant = Literal["B0", "B1", "V1", "V2", "V3"]
ROLES = (
    "subtotal", "tax", "shipping", "discount", "invoice_total", "advance",
    "payment", "credit", "previous_balance", "payable_now", "other",
)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class InputRow(Strict):
    """Blind input. Only this (plus pixels) reaches a reader."""
    id: StrictStr = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    path: StrictStr
    task: Task
    file_sha256: StrictStr = Field(pattern=r"^[0-9a-f]{64}$")


class Evidence(Strict):
    page: StrictInt = 1
    label: StrictStr
    raw: StrictStr | None
    role: StrictStr | None = None
    region: StrictStr = "full_page"


class Decision(Strict):
    id: StrictStr = Field(min_length=1)
    task: Task
    status: Status
    minor: StrictInt | None = None
    unit: StrictStr | None = None
    reason_codes: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    variant: Variant
    error: StrictStr | None = None
    risk: float | None = None
    candidates: tuple[int, ...] = ()
    reader: StrictStr = "unknown"
    test_fixture: bool = False

    @field_validator("minor", mode="before")
    @classmethod
    def _no_bool(cls, v):
        if isinstance(v, bool):
            raise ValueError("bool is not an amount")
        return v

    @model_validator(mode="after")
    def _shape(self):
        if self.status == "accept" and self.minor is None:
            raise ValueError("accept requires integer minor")
        if self.status != "accept" and self.minor is not None:
            raise ValueError("only accept publishes a value")
        if self.status == "accept" and self.error:
            raise ValueError("errors cannot be accepted")
        return self


class RawRead(Strict):
    id: StrictStr
    prompt_id: StrictStr
    prompt_sha256: StrictStr
    page_sha256: StrictStr
    page_index: StrictInt = 1
    crop: tuple[int, int, int, int] | None = None
    model: StrictStr
    revision: StrictStr
    decoding: dict
    output: StrictStr | None
    elapsed_s: float
    error: StrictStr | None = None
    image_size: tuple[int, int] | None = None
    new_tokens: int | None = None
    truncated: bool = False
    reader_kind: StrictStr
    versions: dict = Field(default_factory=dict)


class GoldRow(Strict):
    """Private scoring record. Never imported by inference code."""
    model_config = ConfigDict(extra="allow", frozen=True)
    id: StrictStr
    task: Task
    kind: Literal["answerable", "missing", "conflict"]
    minor: StrictInt | None = None
    group: str | None = None
    unit: str | None = None
