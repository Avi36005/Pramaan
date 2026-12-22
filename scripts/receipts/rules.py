"""Accept / review / abstain for the printed total of an Indonesian rupiah receipt.

Uses the unchanged Patram prompts for the invoice_total task. A total is accepted only when the direct and the
structured read agree AND other printed numbers prove it. Agreement alone is never enough.
"""
import json
import re

TOTAL = re.compile(r"^(grand|net|nett)?\s*(total|ttl|jumlah|total (due|bayar|amount|sales|belanja))\b")
NOT_TOTAL = re.compile(r"item|qty|quantity|disc|disk|sub|pcs|hemat|saving|tax|pajak|before|sebelum|cash|change|point")
SUB = re.compile(r"sub.?\s*(total|ttl)|^net\d? (total|amt|amount)|^items?\s*\d+$")
CHANGE = re.compile(r"change|kembali|^chg\b")
PAID = re.compile(r"cash|tunai|tender|bayar|paid|payment|visa|master|debit|credit|kartu|card|\bedc\b|\bbca\b|mandiri|gopay|ovo|flazz|gift")
ADD = re.compile(r"tax|pajak|\bppn\b|\bpb\s?[1i]\b|\bpbi\b|p\.?\s?rest|service|srv|\bsvc?\b|serv|round|pembulatan")
LESS = re.compile(r"disc|disk|promo|voucher|potongan|hemat")


def rupiah(text):
    """Whole rupiah or None. A final group of exactly two digits after a separator is a decimal part."""
    if text is None:
        return None
    s = re.sub(r"(?i)\b(rp|idr|tl)\b\.?|rp\.?", " ", str(text)).strip().strip('"').strip()
    neg = s.startswith(("-", "(")) or s.endswith("-")
    if re.search(r"\d\s+\d", s):  # "2 35000.00" is a quantity and a price, never one number
        return None
    s = re.sub(r"\s+", "", s.strip("-()")).lstrip(".,").rstrip(".,")
    if not re.fullmatch(r"\d[\d.,]*", s):
        return None
    m = re.fullmatch(r"(.*\d)[.,](\d{2})", s)
    if m:
        if m[2] != "00":
            return None
        s = m[1]
    if not re.fullmatch(r"\d+|\d{1,3}([.,]\d{3})+", s):
        return None
    value = int(re.sub(r"[.,]", "", s))
    return -value if neg else value


def _json(text):
    try:
        return json.loads(re.sub(r"^```(json)?|```$", "", (text or "").strip()).strip())
    except json.JSONDecodeError:
        return None


def rows_of(read):
    data = _json(read["output"])
    items = data.get("rows") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return []
    out = []
    for r in items:
        if isinstance(r, dict):
            label = " ".join(str(r.get("label") or "").casefold().replace(":", " ").split()).strip(". ")
            raw = r.get("amount", r.get("value"))
            out.append((label, rupiah(raw), r.get("role"), raw))
    return out


def is_total(label):
    return bool(TOTAL.search(label)) and not NOT_TOTAL.search(label) and not SUB.search(label)


def proofs(rows, value):
    """Names of independent printed relations that give exactly this value within one read."""
    found = set()
    paid = [v for k, v, _, _ in rows if v and v > 0 and PAID.search(k) and not CHANGE.search(k) and not is_total(k)]
    change = [abs(v) for k, v, _, _ in rows if v is not None and CHANGE.search(k)]
    if len(set(change)) == 1 and any(p - change[0] == value for p in paid):
        found.add("PAID_MINUS_CHANGE")
    elif not change and value in paid:
        found.add("PAID_EQUALS_TOTAL")
    subs = {v for k, v, _, _ in rows if v and SUB.search(k)}
    skip = lambda k: SUB.search(k) or is_total(k) or CHANGE.search(k)
    add = sum(v for k, v, _, _ in rows if v and ADD.search(k) and not LESS.search(k) and not skip(k))
    less = sum(abs(v) for k, v, _, _ in rows if v and LESS.search(k) and not skip(k))
    if len(subs) == 1 and next(iter(subs)) + add - less == value:
        found.add("SUBTOTAL_RECONCILES")
    items = [v for k, v, role, _ in rows if v and v > 0 and role in ("subtotal", "other") and not skip(k)
             and not PAID.search(k) and not ADD.search(k) and not LESS.search(k)]
    if len(items) >= 2 and sum(items) + add - less == value:
        found.add("ITEMS_ADD_UP")
    if len(items) == 1 and items[0] + add - less == value:
        found.add("SINGLE_ITEM_MATCHES")
    return found


def decide(reads):
    by = {r["prompt_id"].split("_")[0]: r for r in reads}
    out = {"direct": None, "status": "review", "value": None, "reasons": []}
    direct = by.get("B0")
    if direct is None or direct.get("error"):
        out["reasons"] = ["READ_ERROR"]
        return out
    text = direct["output"].strip()
    value = out["direct"] = rupiah(text)
    if "UNKNOWN" in text.upper():
        return {**out, "status": "abstain", "reasons": ["NO_READABLE_TOTAL"]}
    if value is None or value <= 0:
        return {**out, "reasons": ["DIRECT_NOT_AN_AMOUNT"]}
    if any(r.get("error") or r.get("truncated") for r in reads):
        return {**out, "reasons": ["READ_ERROR"]}
    tables = [rows_of(r) for r in reads if not r["prompt_id"].startswith("B0")]
    structured = rows_of(by["B1"]) if "B1" in by else []
    totals = {v for k, v, role, _ in structured if v and (role == "invoice_total" or is_total(k))}
    if value not in totals:
        out["reasons"].append("READS_DISAGREE")
    if any(v != value for t in tables for k, v, _, _ in t if v and is_total(k)) or totals - {value}:
        out["reasons"].append("COMPETING_TOTAL")
    found = set().union(*(proofs(t, value) for t in tables)) if tables else set()
    if not found:
        out["reasons"].append("NO_ARITHMETIC_PROOF")
    if out["reasons"]:
        return out
    return {**out, "status": "accept", "value": value, "reasons": sorted(found)}
