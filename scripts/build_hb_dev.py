"""Development pages from the publisher's own generator (generate.js, CC BY 4.0) with NEW seeds.
Never the benchmark seed (20251113). Pages identical to a benchmark page are rejected.
  python scripts/build_hb_dev.py GENERATE_JS OUT_DIR --seed 4242 --n 100
Gold: invoice_total = labels.entities.total_amount; these invoices print no settlements, so the
payable amount equals the total. Both tasks are emitted as separate rows."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from PIL import Image  # noqa: E402

from pramaan.data.adapters import opaque, render_html_offline, to_minor, trim_margins  # noqa: E402

BENCH_SEED = 20251113


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("generate_js"); ap.add_argument("out")
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--bench", default=str(ROOT / "data" / "built" / "invoice_extraction" / "inputs.jsonl"))
    a = ap.parse_args(argv)
    if a.seed == BENCH_SEED:
        raise SystemExit("refused: benchmark seed")
    js = (f"const {{buildDataset}}=require({json.dumps(str(Path(a.generate_js).resolve()))});"
          f"process.stdout.write(buildDataset({a.seed},{a.n}));")
    rows = [json.loads(l) for l in subprocess.run(["node", "-e", js], capture_output=True, text=True,
                                                   check=True).stdout.splitlines() if l.strip()]
    bench = {json.loads(l)["file_sha256"] for l in Path(a.bench).read_text().splitlines() if l.strip()}
    out = Path(a.out); (out / "pages").mkdir(parents=True, exist_ok=True)
    inputs, gold, dup = [], [], 0
    for r in rows:
        oid = opaque(f"hbdev{a.seed}", r["id"])
        dst = out / "pages" / f"{oid}.png"
        render_html_offline(r["html"], dst)
        trim_margins(Image.open(dst).convert("RGB")).save(dst, format="PNG")
        sha = hashlib.sha256(dst.read_bytes()).hexdigest()
        if sha in bench:
            dup += 1; dst.unlink(); continue
        minor = to_minor(r["labels"]["entities"]["total_amount"])
        cur = r["labels"]["entities"].get("currency")
        for task in ("invoice_total", "payable_now"):
            rid = f"{oid}-{'t' if task == 'invoice_total' else 'p'}"
            inputs.append({"id": rid, "path": f"pages/{oid}.png", "task": task, "file_sha256": sha})
            gold.append({"id": rid, "task": task, "kind": "answerable", "minor": minor, "unit": cur,
                         "group": f"seed{a.seed}-{r['id']}", "source": "hb_dev", "family": r.get("layout"),
                         "country": r.get("country"), "split": "dev"})
    (out / "inputs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in inputs))
    (out / "gold.jsonl").write_text("".join(json.dumps(x) + "\n" for x in gold))
    print(json.dumps({"seed": a.seed, "pages": len(rows) - dup, "rows": len(inputs), "benchmark_duplicates_dropped": dup}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
