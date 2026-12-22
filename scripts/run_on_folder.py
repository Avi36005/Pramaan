#!/usr/bin/env python3
"""Run frozen Pramaan v4 on your own invoices (PDF, PNG, JPEG, WebP, TIFF or HEIC). Needs one CUDA GPU + Patram 1.5.

  python scripts/run_on_folder.py path/to/pages --backend cuda [--task payable_now|invoice_total] [--model-path DIR]

No labels are needed or read. Each page of a longer PDF is read and decided separately. Writes runs/folder-<stamp>/ with decisions_V3.jsonl (accept / review / abstain),
raw.jsonl (verbatim Patram outputs) and a printed table. There is no fallback reader: without a GPU it stops.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pramaan import evaluate
from pramaan.evaluate import predict
from pramaan.intake import EXT, pages
from pramaan.money import format_inr
from pramaan.policy import Policy
from pramaan.readers import ReaderUnavailable, get_reader
from pramaan.render import RenderError

REVISION = "02bef1fe7f87ee19288aacca852a7314567e3d96"


def money_plain(minor: int, unit: str | None) -> str:
    """Exact integer formatting (no float rounding) for non-INR amounts."""
    sign = "-" if minor < 0 else ""
    whole, frac = divmod(abs(minor), 100)
    return f"{sign}{whole:,}.{frac:02d} {unit or '(unit unclear)'}"


def build_manifest(src: Path, out: Path, task: str) -> Path:
    if not src.exists():
        raise SystemExit(f"{src} does not exist.")
    found = [src] if src.is_file() else sorted(p for p in src.iterdir() if p.is_file() and not p.name.startswith("."))
    (out / "pages").mkdir(parents=True)
    rows: dict[str, dict] = {}
    names: dict[str, list[str]] = {}
    for p in found:
        if p.suffix.lower() not in EXT:
            print(f"SKIPPED {p.name}: not a supported file type")
            continue
        try:
            items = pages(p)
        except ValueError as e:
            print(f"SKIPPED {p.name}: {e}")
            continue
        for label, ext, data in items:
            h = hashlib.sha256(data).hexdigest()
            pid = "u" + h[:11]
            names.setdefault(pid, []).append(label)
            if pid in rows:  # identical page content: read once, report every name
                continue
            dst = out / "pages" / f"{pid}{ext}"
            dst.write_bytes(data)
            rows[pid] = {"id": pid, "path": f"pages/{dst.name}", "task": task, "file_sha256": h}
    if not rows:
        raise SystemExit(f"No usable PDF or image files in {src}. Add pages and run again.")
    (out / "inputs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows.values()))
    (out / "names.json").write_text(json.dumps({k: " = ".join(v) for k, v in names.items()}, indent=1))
    return out / "inputs.jsonl"


def one_bad_page_is_a_review(run_page):
    """An unexpected read shape becomes a review for that page. GPU and reader faults still stop the run."""
    def safe(reader, id, *args, **kw):
        try:
            return run_page(reader, id, *args, **kw)
        except (TypeError, ValueError, KeyError, IndexError, AttributeError, ArithmeticError) as e:
            raise RenderError(f"UNEXPECTED_READ_{type(e).__name__}") from e
    return safe


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--backend", choices=["cuda"], default="cuda")
    ap.add_argument("--task", choices=["payable_now", "invoice_total"], default="payable_now")
    ap.add_argument("--model-path", help="local Patram 1.5 snapshot directory (else downloaded from Hugging Face)")
    ap.add_argument("--out", default=str(ROOT / "runs"))
    a = ap.parse_args(argv)
    try:
        reader = get_reader("patram-cuda", publish=True, model_path=a.model_path, revision=REVISION)
        ok, why = reader.available()
    except ReaderUnavailable as e:
        ok, why = False, str(e)
    if not ok:
        print(f"READER UNAVAILABLE: {why}\nNothing was run. Pramaan has no fallback reader; it needs a CUDA GPU and Patram 1.5.")
        return 3
    base = Path(a.out) / f"folder-{time.strftime('%Y%m%dT%H%M%S')}"
    man = build_manifest(Path(a.folder), base / "input", a.task)
    policy = Policy.load(ROOT / "policies" / "policy-v4.json")
    evaluate.run_page = one_bad_page_is_a_review(evaluate.run_page)
    predict(man, reader, base / "decisions", policy=policy, config={"dataset": "user_folder"})
    names = json.loads((base / "input" / "names.json").read_text())
    print(f"\n{'file':40} {'status':16} value")
    for l in (base / "decisions" / "decisions_V3.jsonl").read_text().splitlines():
        d = json.loads(l)
        val = "" if d["minor"] is None else format_inr(d["minor"]) if d.get("unit") == "INR" else money_plain(d["minor"], d.get("unit"))
        label = {"accept": "accepted", "review": "send for review", "abstain": "no answer"}[d["status"]]
        print(f"{names[d['id']][:40]:40} {label:16} {val}  {' '.join(d['reason_codes'])}")
    print(f"\nFull outputs: {base / 'decisions'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
