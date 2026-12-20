"""Exploratory balance-role reconciliation on recorded payable decisions."""
import json
from pathlib import Path
from pramaan.money import parse_amount

ROOT = Path(__file__).resolve().parents[2]
BALANCES = {"previous balance", "balance carried forward", "opening balance b/f",
            "add: balance brought forward", "balance brought forward", "opening balance"}


def reconcile(direct, structured, decision, summary):
    if decision["status"] != "review" or decision.get("error"):
        return None
    target = direct["minor"]
    if target is None or target <= 0 or structured["minor"] != target:
        return None
    if any(d["status"] != "accept" for d in (direct, structured)):
        return None
    reasons = set(decision["reason_codes"])
    if "SUMMARY_MATH_CONFLICT" in reasons:
        if summary.get("state") != "present":
            return None
        rows = summary.get("rows", [])
    elif {"MATH_MISMATCH", "REREAD_UNRESOLVED"} <= reasons:
        rows = structured["evidence"]
    else:
        return None
    amounts = {}
    for row in rows:
        role = row["role"]
        if role in ("subtotal", "tax"):
            continue
        if role in ("previous_balance", "advance", "credit"):
            if row["label"].strip().casefold() not in BALANCES:
                return None
            role = "balance"
        if role not in ("invoice_total", "balance", "payable_now") or role in amounts:
            return None
        amount = parse_amount(row.get("amount", row.get("raw")))
        if amount.problem or not amount.unit or amount.minor is None or amount.minor <= 0:
            return None
        amounts[role] = amount
    if set(amounts) != {"invoice_total", "balance", "payable_now"}:
        return None
    units = {a.unit for a in amounts.values()} | {direct["unit"], structured["unit"]}
    units.discard(None)
    if len(units) != 1 or amounts["payable_now"].minor != target:
        return None
    if amounts["invoice_total"].minor + amounts["balance"].minor != target:
        return None
    return target


def load(path):
    rows = list(map(json.loads, path.read_text().splitlines()))
    data = {x["id"]: x for x in rows}
    assert len(data) == len(rows)
    return data


def evaluate(name, calibration):
    folder = ROOT / "results" / ("calibration_v4" if calibration else "v4_fresh") / ("v4-" + name)
    if not calibration:
        folder /= "decisions_v4"
    b, s, u, r = [load(folder / f"decisions_{v}.jsonl") for v in ("B0", "B1", "V2", "V3")]
    assert b.keys() == s.keys() == u.keys() == r.keys()
    summaries = {}
    for raw in map(json.loads, (folder / "raw.jsonl").read_text().splitlines()):
        if raw["prompt_id"].startswith("A2"):
            try:
                summaries[raw["id"]] = json.loads(raw["output"])
            except (ValueError, TypeError):
                continue
    policy = json.loads((ROOT / "policies/policy-v4.json").read_text())
    base, extra = {}, {}
    for i, d in u.items():
        if d["status"] == "accept" and r[i]["risk"] <= policy["threshold"]:
            base[i] = d["minor"]
        result = reconcile(b[i], s[i], d, summaries.get(i, {}))
        if result is not None:
            extra[i] = result
    if not calibration:
        assert base == {i: d["minor"] for i, d in r.items() if d["status"] == "accept"}
    gold = load(ROOT / "data/built" / name.replace("stress_calib", "stress_calibration") / "gold.jsonl")
    assert gold.keys() == b.keys()
    def wrong(pred):
        return sum(gold[i]["kind"] != "answerable" or gold[i]["minor"] != m for i, m in pred.items())
    print(name, len(b), len(base), wrong(base), len(extra), wrong(extra),
          len({gold[i]["group"] for i in extra}), f"{len(base | extra)/len(b):.2%}")
    return wrong(extra)


if __name__ == "__main__":
    print("set pages base wrong added added_wrong added_sources coverage")
    errors = sum(evaluate(n, True) for n in ("stress_calib", "intl_calib"))
    if errors:
        raise SystemExit("Calibration failed")
    for dataset in ("stress_fresh", "intl_fresh"):
        evaluate(dataset, False)
