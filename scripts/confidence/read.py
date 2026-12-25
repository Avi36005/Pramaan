#!/usr/bin/env python3
"""Plain Patram again, storing the log probability of every token. One CUDA GPU; resumes where it stopped.

  python scripts/confidence/read.py payable|fields SET_DIR OUT.jsonl [--model-path DIR] [--limit N]

Uses the published reader unchanged. Answer keys are never opened here."""
import argparse, json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from pramaan import prompts
from pramaan.fields import prompt as field_prompt
from pramaan.readers.patram import PatramReader
from pramaan.render import render_file

a = argparse.ArgumentParser(); a.add_argument("task", choices=["payable", "fields"]); a.add_argument("set"); a.add_argument("out"); a.add_argument("--model-path"); a.add_argument("--limit", type=int); a = a.parse_args()
R = PatramReader(model_path=a.model_path, max_new_tokens=1024 if a.task == "fields" else 768)
ok, why = R.available()
if not ok: raise SystemExit(f"READER UNAVAILABLE: {why}. Nothing was run.")
R._load()
import torch
LOG = []


class Watch:
    """Looks at the scores of each step and returns them unchanged."""
    def __call__(self, ids, scores):
        p = torch.log_softmax(scores.float(), -1).max(-1); LOG.append((int(p.indices[0]), float(p.values[0]))); return scores


real = R._model.generate


def generate(**kw):
    LOG.clear(); from transformers import LogitsProcessorList
    out = real(**kw, logits_processor=LogitsProcessorList([Watch()])); n = kw["input_ids"].shape[-1]
    assert [t for t, _ in LOG] == out[0, n:].tolist(), "watched tokens differ from generated tokens"
    return out


R._model.generate = generate
tok = R._proc.tokenizer; special = set(tok.all_special_ids)
P = prompts.b0("payable_now") if a.task == "payable" else field_prompt("full")
out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
rows = [json.loads(l) for l in (Path(a.set) / "inputs.jsonl").read_text().splitlines()][:a.limit]
with open(out, "a") as f:
    for n, r in enumerate(rows, 1):
        if r["id"] in done: continue
        t = time.time(); LOG.clear(); pg = render_file(Path(a.set) / r["path"])
        if pg.file_sha256 != r["file_sha256"]: raise SystemExit(f"{r['id']}: file changed")
        x = R.read(id=r["id"], png=pg.png, page_sha256=pg.pixel_sha256, prompt=P).model_dump(mode="json")
        keep = [(i, p) for i, p in LOG if i not in special]; ids = [i for i, _ in keep]
        ends = [len(tok.decode(ids[:k + 1], skip_special_tokens=True, clean_up_tokenization_spaces=False)) for k in range(len(ids))]
        raw = tok.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        f.write(json.dumps({"id": r["id"], "read": x, "text": raw, "ends": ends, "logp": [round(p, 6) for _, p in keep]}, ensure_ascii=False) + "\n"); f.flush()
        print(n, len(rows), r["id"], round(time.time() - t, 1), "s", x["error"] or "", flush=True)
