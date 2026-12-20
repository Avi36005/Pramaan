"""Split audit: duplicate ids, exact and near-duplicate pages, family/lineage overlap, label math."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from PIL import Image


def dhash(path: Path, size: int = 32) -> int:
    img = Image.open(path).convert("L").resize((size + 1, size), Image.BILINEAR)
    px = list(img.getdata())
    bits = 0
    for y in range(size):
        for x in range(size):
            bits = (bits << 1) | (px[y * (size + 1) + x] > px[y * (size + 1) + x + 1])
    return bits


def load(d: Path):
    inp = [json.loads(l) for l in (d / "inputs.jsonl").read_text().splitlines() if l.strip()]
    gold = [json.loads(l) for l in (d / "gold.jsonl").read_text().splitlines() if l.strip()]
    return inp, gold


def audit(splits: dict[str, Path], near_threshold: int = 12, raster=None) -> dict:
    """raster: optional callable(path)->PIL path for PDFs. Fails on any overlap between splits."""
    problems, counts = [], {}
    seen_id, seen_digest, fam_split, group_split, hashes = {}, {}, {}, {}, []
    for split, d in splits.items():
        inp, gold = load(d)
        gmap = {g["id"]: g for g in gold}
        if set(gmap) != {r["id"] for r in inp}:
            problems.append(f"{split}: inputs/gold id mismatch")
        c = Counter()
        for r in inp:
            g = gmap.get(r["id"], {})
            if r["id"] in seen_id:
                problems.append(f"duplicate id {r['id']} in {split} and {seen_id[r['id']]}")
            seen_id[r["id"]] = split
            if r["file_sha256"] in seen_digest and seen_digest[r["file_sha256"]] != split:
                problems.append(f"same page digest across {split}/{seen_digest[r['file_sha256']]}")
            seen_digest[r["file_sha256"]] = split
            fam = g.get("family")
            if fam:
                if fam_split.setdefault(fam, split) != split:
                    problems.append(f"layout family {fam} in {split} and {fam_split[fam]}")
            grp = g.get("group")
            if grp and group_split.setdefault(grp, split) != split:
                problems.append(f"lineage {grp} in {split} and {group_split[grp]}")
            p = d / r["path"]
            if p.suffix.lower() == ".png" or p.suffix.lower() in (".jpg", ".jpeg"):
                hashes.append((split, r["id"], g.get("group"), dhash(p)))
            c[(fam or "-", g.get("scenario", "-"), g.get("kind", "-"), g.get("corruption", "-"))] += 1
        counts[split] = {"pages": len(inp), "by_kind": dict(Counter(g["kind"] for g in gold)),
                         "by_family": dict(Counter(g.get("family", "-") for g in gold)),
                         "by_scenario": dict(Counter(g.get("scenario", "-") for g in gold)),
                         "groups": len({g.get("group") for g in gold})}
    # near duplicates across splits (different lineage)
    for i in range(len(hashes)):
        for j in range(i + 1, len(hashes)):
            a, b = hashes[i], hashes[j]
            if a[0] != b[0] and bin(a[3] ^ b[3]).count("1") <= near_threshold:
                problems.append(f"near-duplicate {a[1]}({a[0]}) ~ {b[1]}({b[0]})")
    return {"ok": not problems, "problems": problems[:50], "n_problems": len(problems), "counts": counts}


def check_labels(gold_path: Path) -> list[str]:
    """Independent arithmetic: answerable labels are non-negative ints; missing/conflict have no value."""
    bad = []
    for l in gold_path.read_text().splitlines():
        g = json.loads(l)
        if g["kind"] == "answerable" and (type(g["minor"]) is not int or g["minor"] < 0):
            bad.append(g["id"])
        if g["kind"] != "answerable" and g.get("minor") is not None:
            bad.append(g["id"])
    return bad
