#!/usr/bin/env python3
"""Read 20 fields per page with official Patram 1.5 on one CUDA GPU. Resumes where it stopped.

  python scripts/fields/read_pages.py SET_DIR READS.jsonl [--model-path DIR]

SET_DIR holds inputs.jsonl and pages/. Answers are never opened here."""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pramaan.fields import VIEWS, prompt, view_png
from pramaan.quality import assess
from pramaan.readers.patram import PatramReader
from pramaan.render import render_file

a = argparse.ArgumentParser(); a.add_argument("set"); a.add_argument("out"); a.add_argument("--model-path"); a.add_argument("--limit", type=int); a = a.parse_args()
R = PatramReader(model_path=a.model_path, max_new_tokens=1024); ok, why = R.available()
if not ok: raise SystemExit(f"READER UNAVAILABLE: {why}. Nothing was run.")
out = Path(a.out); done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
rows = [json.loads(l) for l in (Path(a.set) / "inputs.jsonl").read_text().splitlines()][:a.limit]
with open(out, "a") as f:
    for n, r in enumerate(rows, 1):
        if r["id"] in done: continue
        t = time.time(); pg = render_file(Path(a.set) / r["path"])
        if pg.file_sha256 != r["file_sha256"]: raise SystemExit(f"{r['id']}: file changed")
        reads = [R.read(id=r["id"], png=view_png(pg.png, v), page_sha256=pg.pixel_sha256, prompt=prompt(v)).model_dump(mode="json") for v in VIEWS]
        f.write(json.dumps({"id": r["id"], "views": list(VIEWS), "quality": assess(pg.png), "reads": reads}, ensure_ascii=False) + "\n"); f.flush()
        print(n, len(rows), r["id"], round(time.time() - t, 1), "s", flush=True)
