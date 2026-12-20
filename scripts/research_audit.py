"""Read-only release checks. Usage from the repository root: python scripts/research_audit.py"""

import json
import math
import random
from collections import Counter
from itertools import combinations

from reproduce import DATA, FROZEN, RES

from pramaan.data.audit import check_labels, dhash


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def require(test, message):
    if not test:
        raise ValueError(message)


def lineage():
    splits, images, near = {}, [], Counter()
    candidates = []
    for f in sorted(DATA.glob("*/gold.jsonl")):
        ds = f.parent
        labels, inputs = rows(f), rows(ds / "inputs.jsonl")
        ids = {(x["id"], x["task"]) for x in inputs}
        require(len(inputs) == len(labels) == len(ids) and ids == {(x["id"], x["task"]) for x in labels}, ds.name)
        require(not check_labels(f), f"invalid labels in {ds.name}")
        splits[ds.name] = {
            "ids": {x["id"] for x in inputs},
            "groups": {x["group"] for x in labels},
            "digests": {x["file_sha256"] for x in inputs},
            "families": {x["family"] for x in labels if x.get("family")},
        }
        if ds.name not in ("invoice_extraction", "invoice_totals"):
            lookup = {x["id"]: x for x in labels}
            for path, label in sorted({ds / x["path"]: lookup[x["id"]] for x in inputs}.items()):
                if path.suffix == ".png":
                    images.append((ds.name, dhash(path), label))
    for (a, x, g), (b, y, h) in combinations(images, 2):
        if a != b and (x ^ y).bit_count() <= 12:
            near[a + "/" + b] += 1
            candidates.append(
                [
                    g["id"],
                    h["id"],
                    (x ^ y).bit_count(),
                    g.get("invoice_total") == h.get("invoice_total"),
                    g.get("seed") == h.get("seed"),
                ]
            )
    shared = {}
    for a, b in combinations(splits, 2):
        hits = {k: sorted(v & splits[b][k]) for k, v in splits[a].items() if v & splits[b][k]}
        if hits:
            shared[a + "/" + b] = hits
    rest = {}
    for f in sorted(DATA.glob("*_rest*/inputs.jsonl")):
        parent = DATA / f.parent.name.split("_rest")[0]
        original = rows(parent / "inputs.jsonl")
        sub = rows(f)
        require(all(r in original for r in sub), f"rows outside parent in {f}")
        rest[f.parent.name] = len(sub)
    return {
        "near_ids_distance_same_total_same_seed": candidates,
        "counts": {d: {k: len(v) for k, v in s.items()} for d, s in splits.items()},
        "shared": shared,
        "near_pairs": dict(near),
        "pngs": len(images),
        "retry_subsets": rest,
    }


def interval(k, n):
    # Roots of the binomial score-test quadratic, z=1.96 per the frozen convention.
    if not n:
        return [None, None]
    a, b, c = n * n + 1.96**2 * n, -2 * n * k - 1.96**2 * n, k * k
    return [round((-b + s * math.sqrt(b * b - 4 * a * c)) / (2 * a), 4) for s in (-1, 1)]


def exact(left, right):
    n = left + right
    return min(1.0, sum(math.comb(n, i) for i in range(min(left, right) + 1)) * 2 / (1 << n))


def grouped(ds, groups, systems):
    rng = random.Random(20261220)
    bases = sorted(set(groups.values()))
    counts = {k: Counter(groups[i] for i in v) for k, v in systems.items()}
    errors = {k: sorted(c) for k, c in counts.items()}
    draws = {k: [] for k in counts}
    for _ in range(10000):
        sample = rng.choices(bases, k=len(bases))
        for k, c in counts.items():
            draws[k].append(sum(c[x] for x in sample) / len(groups))
    out = {}
    for k, c in counts.items():
        vals = sorted(draws[k])
        a, b = set(c) - set(counts["v4"]), set(counts["v4"]) - set(c)
        out[k] = {
            "wrong_pages": sum(c.values()),
            "affected_bases": len(c),
            "any_error_wilson": interval(len(c), len(bases)),
            "page_rate_cluster_percentiles": [round(vals[j], 5) for j in (249, 9749)],
            "only_this": len(a),
            "only_v4": len(b),
            "paired_any_error_p": exact(len(a), len(b)),
        }
    return {"bases": len(bases), "pages": len(groups), "systems": out, "affected_groups": errors}


def audit():
    checks, pairs, records = 0, 0, {}
    for group, runs in FROZEN.items():
        frozen = {r["name"]: r for r in json.loads((RES / group / "analysis.json").read_text())}
        for name, (folder, ds) in runs.items():
            g = {r["id"]: r for r in rows(DATA / ds / "gold.jsonl")}
            run = frozen[name]
            wrong = {}
            for stage, m in run["variants"].items():
                dec = rows(RES / group / folder / f"decisions_{stage}.jsonl")
                require(len(dec) == len(g) and {x["id"] for x in dec} == g.keys(), name)
                accepted = [x for x in dec if x["status"] == "accept"]
                wrong[stage] = {
                    x["id"] for x in accepted if g[x["id"]]["kind"] != "answerable" or g[x["id"]]["minor"] != x["minor"]
                }
                w, a = len(wrong[stage]), len(accepted)
                require(
                    interval(w, len(g)) == m["silent_error_ci95"] and interval(a - w, a) == m["accepted_accuracy_ci95"],
                    (name, stage),
                )
                checks += 2
            for test in run["paired_wrong_accept_tests"]:
                a, b = wrong[test["a"]], wrong[test["b"]]
                require(
                    (len(a - b), len(b - a), round(exact(len(a - b), len(b - a)), 6))
                    == (test["wrong_only_a"], test["wrong_only_b"], test["p_exact_mcnemar"]),
                    (name, test),
                )
                pairs += 1
            if group == "v4_fresh":
                s = records.setdefault(ds, {})
                if name.endswith("_v4"):
                    s.update(v4=wrong["V3"], B0=wrong["B0"])
                else:
                    s["v3"] = wrong["V3"]
    return {
        "verified_intervals": checks,
        "verified_tests": pairs,
        "lineage": lineage(),
        "clustered": {
            ds: grouped(ds, {x["id"]: x["group"] for x in rows(DATA / ds / "gold.jsonl")}, systems)
            for ds, systems in records.items()
        },
    }


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
