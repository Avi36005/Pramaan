"""Independent scorer. Joins private gold only after predictions are written. No pipeline imports."""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path


class ScoreError(ValueError):
    pass


def load_jsonl(path) -> list[dict]:
    rows = []
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                raise ScoreError(f"{path}:{i} invalid JSON") from None
    return rows


def _index(rows, what):
    out = {}
    for r in rows:
        if not isinstance(r.get("id"), str) or not r["id"]:
            raise ScoreError(f"{what}: missing id")
        k = (r["id"], r.get("task", "payable_now"))
        if k in out:
            raise ScoreError(f"{what}: duplicate id {r['id']}")
        out[k] = r
    return out


def _check_pred(p):
    if p.get("status") not in ("accept", "review", "abstain"):
        raise ScoreError(f"bad status for {p['id']}")
    m = p.get("minor")
    if p["status"] == "accept":
        if type(m) is not int:
            raise ScoreError(f"accept needs integer minor for {p['id']}")
    elif m is not None:
        raise ScoreError(f"non-accept must have null minor for {p['id']}")


def outcomes(gold: list[dict], preds: list[dict]) -> list[dict]:
    g, p = _index(gold, "gold"), _index(preds, "predictions")
    variants = {r.get("variant") for r in preds}
    if len(variants) > 1:
        raise ScoreError(f"one variant per file, got {sorted(map(str, variants))}")
    missing, extra = set(g) - set(p), set(p) - set(g)
    if missing:
        raise ScoreError(f"{len(missing)} missing ids, e.g. {sorted(missing)[0]}")
    if extra:
        raise ScoreError(f"{len(extra)} extra ids, e.g. {sorted(extra)[0]}")
    out = []
    for k in sorted(g):
        gr, pr = g[k], p[k]
        _check_pred(pr)
        kind = gr["kind"]
        st = pr["status"]
        correct = st == "accept" and kind == "answerable" and pr["minor"] == gr["minor"]
        wrong = st == "accept" and not correct
        unit_ok = None
        if st == "accept" and gr.get("unit"):
            unit_ok = pr.get("unit") == gr["unit"]
        right_route = (kind == "answerable" and correct) or (kind == "missing" and st == "abstain") or \
                      (kind == "conflict" and st == "review")
        out.append({"id": k[0], "task": k[1], "kind": kind, "status": st, "correct": correct,
                    "wrong_accept": wrong, "error": bool(pr.get("error")), "unit_ok": unit_ok,
                    "group": gr.get("group") or k[0], "right_route": right_route,
                    "slice": {x: gr[x] for x in ("scenario", "family", "corruption", "source") if x in gr}})
    return out


def rates(rows: list[dict]) -> dict:
    N = len(rows)
    A = sum(r["status"] == "accept" for r in rows)
    W = sum(r["wrong_accept"] for r in rows)
    R = sum(r["status"] == "review" for r in rows)
    U = sum(r["status"] == "abstain" for r in rows)
    assert A + R + U == N
    div = (lambda a, b: a / b if b else None)
    units = [r["unit_ok"] for r in rows if r["unit_ok"] is not None]
    by_kind = {}
    for kind in ("answerable", "missing", "conflict"):
        sub = [r for r in rows if r["kind"] == kind]
        if sub:
            by_kind[kind] = {"n": len(sub), **Counter(r["status"] for r in sub),
                             "wrong_accept": sum(r["wrong_accept"] for r in sub),
                             "right_route": sum(r["right_route"] for r in sub)}
    return {"N": N, "A": A, "W": W, "R": R, "U": U,
            "processing_errors": sum(r["error"] for r in rows),
            "accepted_accuracy": div(A - W, A), "selective_risk": div(W, A),
            "coverage": div(A, N), "review_share": div(R, N), "abstain_share": div(U, N),
            "silent_error_share": div(W, N), "correct_automated_share": div(A - W, N),
            "withheld_share": div(R + U, N), "unit_valid_rate": div(sum(units), len(units)),
            "by_kind": by_kind}


def paired(base: list[dict], new: list[dict]) -> dict:
    b = {(r["id"], r["task"]): r for r in base}
    c = Counter()
    for r in new:
        o = b[(r["id"], r["task"])]
        if o["wrong_accept"] and not r["wrong_accept"]:
            c["errors_removed"] += 1
            if r["status"] != "accept":
                c["errors_deferred"] += 1
        if not o["wrong_accept"] and r["wrong_accept"]:
            c["errors_introduced"] += 1
        if o["correct"] and not r["correct"]:
            c["correct_lost"] += 1
        if not o["correct"] and r["correct"]:
            c["correct_gained"] += 1
    return dict(c)


def bootstrap_diff(base: list[dict], new: list[dict], metric: str = "silent_error_share",
                   n: int = 2000, seed: int = 20261219) -> dict:
    """Paired cluster bootstrap over source groups for new - base."""
    groups = defaultdict(list)
    bmap = {(r["id"], r["task"]): r for r in base}
    for r in new:
        groups[r["group"]].append((bmap[(r["id"], r["task"])], r))
    keys = sorted(groups)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        pick = [groups[rng.choice(keys)] for _ in keys]
        bb = [x for g in pick for x, _ in g]
        nn = [y for g in pick for _, y in g]
        a, c = rates(bb)[metric], rates(nn)[metric]
        if a is not None and c is not None:
            diffs.append(c - a)
    diffs.sort()
    if not diffs:
        return {"metric": metric, "valid_resamples": 0}
    lo, hi = diffs[int(0.025 * len(diffs))], diffs[min(len(diffs) - 1, int(0.975 * len(diffs)))]
    point_b, point_n = rates(base)[metric], rates(new)[metric]
    return {"metric": metric, "diff": None if point_b is None or point_n is None else point_n - point_b,
            "ci95": [lo, hi], "valid_resamples": len(diffs), "seed": seed, "clusters": len(keys),
            "degenerate": lo == hi}


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Score one predictions file against private gold.")
    ap.add_argument("gold")
    ap.add_argument("predictions")
    a = ap.parse_args(argv)
    try:
        r = rates(outcomes(load_jsonl(a.gold), load_jsonl(a.predictions)))
    except ScoreError as e:
        print(f"INVALID: {e}")
        return 2
    print(json.dumps(r, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
