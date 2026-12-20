"""Strict parser for model replies. Model output is data; malformed output goes to review."""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field

from .schemas import ROLES

STATES = {"present", "missing", "unreadable", "conflict"}


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Row:
    label: str
    amount: str | None
    role: str


@dataclass(frozen=True)
class Structured:
    rows: tuple[Row, ...]
    state: str


@dataclass(frozen=True)
class Direct:
    kind: str  # "amount" | "unknown" | "conflict"
    text: str
    amounts: tuple[str, ...] = field(default_factory=tuple)


def _no_dupes(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ParseError("DUPLICATE_KEY")
    return dict(pairs)


def _reject_const(name):
    raise ParseError("NON_FINITE")


def _strip_fence(text: str) -> str:
    t = text.strip()
    fences = re.findall(r"```", t)
    if fences:
        m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", t, flags=re.DOTALL)
        if not m or len(fences) != 2:
            raise ParseError("FENCE_OR_TRAILING_PROSE")
        t = m.group(1)
    return t


def load_json(text: str | None):
    if text is None or not text.strip():
        raise ParseError("EMPTY_OUTPUT")
    t = _strip_fence(text)
    try:
        val = json.loads(t, object_pairs_hook=_no_dupes, parse_constant=_reject_const)
    except ParseError:
        raise
    except json.JSONDecodeError as e:
        raise ParseError("TRUNCATED" if e.pos >= len(t) - 1 else "INVALID_JSON") from None
    _check_finite(val)
    return val


def _check_finite(v):
    if isinstance(v, float) and not math.isfinite(v):
        raise ParseError("NON_FINITE")
    if isinstance(v, dict):
        for x in v.values():
            _check_finite(x)
    if isinstance(v, list):
        for x in v:
            _check_finite(x)


def _amount_str(v) -> str | None:
    if v is None:
        return None
    if isinstance(v, bool):
        raise ParseError("BAD_AMOUNT_TYPE")
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return v
    raise ParseError("BAD_AMOUNT_TYPE")


def parse_structured(text: str | None) -> Structured:
    obj = load_json(text)
    if not isinstance(obj, dict) or set(obj) - {"rows", "state"} or "rows" not in obj or "state" not in obj:
        raise ParseError("BAD_SHAPE")
    state = obj["state"]
    if state not in STATES:
        raise ParseError("BAD_STATE")
    if not isinstance(obj["rows"], list):
        raise ParseError("BAD_SHAPE")
    rows = []
    for r in obj["rows"]:
        if not isinstance(r, dict) or set(r) - {"label", "amount", "role"} or "role" not in r:
            raise ParseError("BAD_ROW")
        role = r["role"]
        if role not in ROLES:
            raise ParseError("BAD_ROLE")
        label = r.get("label")
        if label is not None and not isinstance(label, str):
            raise ParseError("BAD_ROW")
        rows.append(Row(label or "", _amount_str(r.get("amount")), role))
    return Structured(tuple(rows), state)


def parse_reread(text: str | None) -> tuple[tuple[str, str | None], ...]:
    obj = load_json(text)
    if not isinstance(obj, list):
        raise ParseError("BAD_SHAPE")
    out = []
    for r in obj:
        if not isinstance(r, dict) or set(r) - {"label", "value"}:
            raise ParseError("BAD_ROW")
        out.append((str(r.get("label") or ""), _amount_str(r.get("value"))))
    return tuple(out)


AMOUNT_RE = re.compile(r"(?:₹|rs\.?|inr|\$|€|£)?\s*\(?-?\d[\d,.\s]*\d\)?(?:\s*/-)?|(?:₹|rs\.?|inr)\s*\d", re.IGNORECASE)


def parse_direct(text: str | None) -> Direct:
    if text is None or not text.strip():
        raise ParseError("EMPTY_OUTPUT")
    t = text.strip()
    up = t.upper()
    if "CONFLICT" in up:
        return Direct("conflict", t)
    if "UNKNOWN" in up:
        return Direct("unknown", t)
    found = [m.group(0).strip() for m in AMOUNT_RE.finditer(t) if re.search(r"\d", m.group(0))]
    found = [f for f in found if len(re.sub(r"\D", "", f)) >= 1]
    if not found:
        return Direct("unknown", t)
    if len(set(found)) > 1:
        return Direct("conflict", t, tuple(found))
    return Direct("amount", t, (found[0],))
