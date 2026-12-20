"""Deterministic amount parsing into integer minor units. Never rounds silently."""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

CURRENCY_MARKS = {
    "₹": "INR", "rs": "INR", "rs.": "INR", "inr": "INR", "rupees": "INR",
    "€": "EUR", "eur": "EUR", "£": "GBP", "gbp": "GBP", "usd": "USD", "us$": "USD",
    # explicit dollar variants and ISO codes common on international invoices
    "s$": "SGD", "sgd": "SGD", "ca$": "CAD", "c$": "CAD", "cad": "CAD", "a$": "AUD", "au$": "AUD",
    "aud": "AUD", "nz$": "NZD", "nzd": "NZD", "hk$": "HKD", "hkd": "HKD", "aed": "AED", "chf": "CHF",
    "jpy": "JPY", "¥": "JPY", "sar": "SAR", "myr": "MYR", "rm": "MYR", "zar": "ZAR",
    "$": None,  # ambiguous: USD/CAD/AUD/SGD... never guessed
}


@dataclass(frozen=True)
class Amount:
    raw: str
    minor: int | None
    unit: str | None
    unit_ambiguous: bool
    problem: str | None  # None when minor is trustworthy


def _detect_unit(text: str) -> tuple[str | None, bool, str | None]:
    t = text.lower()
    found = set()
    ambiguous = False
    for mark, code in sorted(CURRENCY_MARKS.items(), key=lambda kv: -len(kv[0])):
        pat = re.escape(mark) if not mark.isalpha() else r"(?<![a-z])" + re.escape(mark) + r"(?![a-z])"
        if re.search(pat, t):
            if mark == "$" and ("us$" in t):
                continue
            if code is None:
                ambiguous = True
            else:
                found.add(code)
            t = re.sub(pat, " ", t)
    if len(found) > 1 or (found and ambiguous):
        return None, False, "MIXED_CURRENCY"
    return (next(iter(found)) if found else None), ambiguous and not found, None


def parse_amount(raw: str | None) -> Amount:
    if raw is None:
        return Amount("", None, None, False, "EMPTY")
    s = str(raw).strip()
    if not s or s.lower() in {"-", "—", "nil", "n/a", "na", "null", "none", "unknown"}:
        return Amount(s, None, None, False, "EMPTY")
    unit, amb, uerr = _detect_unit(s)
    if uerr:
        return Amount(s, None, None, False, uerr)
    body = s.lower()
    for mark in sorted(CURRENCY_MARKS, key=len, reverse=True):
        body = body.replace(mark, " ")
    body = re.sub(r"\b(dr|cr|only|/-)\b", " ", body).replace("/-", " ")
    body = body.strip()
    neg = False
    if body.startswith("(") and body.endswith(")"):
        neg, body = True, body[1:-1].strip()
    if body.startswith(("-", "−", "–")):
        neg, body = True, body[1:].strip()
    elif body.startswith("+"):
        body = body[1:].strip()
    if body.endswith("-") and not neg:
        neg, body = True, body[:-1].strip()
    body = body.replace(" ", "").replace("\u00a0", "").replace("'", "")
    if not body or not re.fullmatch(r"[0-9.,]+", body):
        return Amount(s, None, unit, amb, "UNPARSEABLE")
    norm = _separators(body, decimal_comma=unit in DECIMAL_COMMA_UNITS)
    if norm is None:
        return Amount(s, None, unit, amb, "AMBIGUOUS_SEPARATOR")
    try:
        d = Decimal(norm)
    except InvalidOperation:
        return Amount(s, None, unit, amb, "UNPARSEABLE")
    if d.as_tuple().exponent < -2:  # type: ignore[operator]
        return Amount(s, None, unit, amb, "PRECISION")
    minor = int(d * 100)
    return Amount(s, -minor if neg else minor, unit, amb, None)


DECIMAL_COMMA_UNITS = {"EUR", "CHF"}  # a lone "12,50" is a decimal only with an explicit unit that uses it


def _separators(b: str, decimal_comma: bool = False) -> str | None:
    dots, commas = b.count("."), b.count(",")
    if dots and commas:
        last_dot, last_comma = b.rfind("."), b.rfind(",")
        if last_dot > last_comma:  # 1,18,000.00 or 1,234.56
            dec, grp = ".", ","
        else:  # 1.234,56 european
            dec, grp = ",", "."
        if b.count(dec) != 1:
            return None
        intpart, frac = b.split(dec)
        if len(frac) not in (1, 2) or not _valid_grouping(intpart, grp):
            return None
        return intpart.replace(grp, "") + "." + frac
    if commas:
        parts = b.split(",")
        if commas == 1 and len(parts[1]) in (1, 2):
            if decimal_comma and ("." not in parts[0] or _valid_grouping(parts[0], ".")):
                return parts[0] + "." + parts[1]
            return None  # "12,50" could be 12.50 or a typo: never automatic without a decimal-comma unit
        if _valid_grouping(b, ","):
            return b.replace(",", "")
        return None
    if dots:
        parts = b.split(".")
        if dots == 1:
            if len(parts[1]) == 3:
                return None  # "1.234" thousands or decimal? ambiguous
            return b
        if _valid_grouping(b, "."):
            return b.replace(".", "")
        return None
    return b


def _valid_grouping(intpart: str, sep: str) -> bool:
    if sep not in intpart:
        return intpart.isdigit()
    g = intpart.split(sep)
    if not all(x.isdigit() for x in g) or not g[0] or len(g[0]) > 3:
        return False
    if len(g[-1]) != 3:
        return False
    mids = g[1:-1]
    western = all(len(x) == 3 for x in mids)
    indian = all(len(x) == 2 for x in mids)
    return western or indian


def format_inr(minor: int) -> str:
    sign = "-" if minor < 0 else ""
    m = abs(minor)
    rupees, paise = divmod(m, 100)
    s = str(rupees)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = ",".join(re.findall(r"\d{1,2}", head[::-1]))[::-1]
        s = head + "," + tail
    return f"{sign}₹{s}.{paise:02d}"
