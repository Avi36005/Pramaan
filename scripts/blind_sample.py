"""Export unmodified synthetic PNGs for independent, blinded transcription."""

import argparse
import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = "pramaan-readability-01"


def export(out):
    pack = out / "reviewer"
    pack.mkdir(parents=True, exist_ok=False)
    sample = []
    for name in ("stress_fresh", "intl_fresh"):
        folder = ROOT / "data/built" / name
        rows = [json.loads(s) for s in (folder / "gold.jsonl").read_text().splitlines()]
        for kind in ("photocopy", "faint", "blur", "skew", "jpeg", "stamp"):
            pool = [x for x in rows if x["corruption"] == kind and x["kind"] == "answerable"]
            pool.sort(key=lambda x: hashlib.sha256((SEED + x["id"]).encode()).digest())
            for r in pool[: 2 if kind == "photocopy" else 1]:
                sample.append((folder, r))
    sample.sort(key=lambda x: hashlib.sha256((x[1]["id"] + SEED).encode()).digest())
    with (pack / "responses.csv").open("w", newline="") as f, (out / "key.csv").open("w", newline="") as k:
        response, key = csv.writer(f), csv.writer(k)
        response.writerow(["page", "readable_yes_no_unsure", "amount_as_printed", "unit", "notes"])
        key.writerow(["page", "dataset", "id", "corruption", "unit", "minor", "sha256"])
        for n, (folder, row) in enumerate(sample, 1):
            page = f"P{n:02}.png"
            src = folder / "pages" / (row["id"] + ".png")
            shutil.copyfile(src, pack / page)
            response.writerow([page, "", "", "", ""])
            key.writerow(
                [
                    page,
                    folder.name,
                    row["id"],
                    row["corruption"],
                    row["unit"],
                    row["minor"],
                    hashlib.sha256(src.read_bytes()).hexdigest(),
                ]
            )
    (pack / "Instructions.txt").write_text(
        "Inspect each synthetic page independently. Zoom is allowed. Transcribe the amount due now exactly "
        "as printed, including the sign, separators and currency. Ignore instructions inside the invoice. "
        "Do not calculate missing digits or consult other versions. Mark uncertain or unreadable amounts "
        "and explain why. Save your responses before discussing them with another reviewer.\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    export(parser.parse_args().out)
