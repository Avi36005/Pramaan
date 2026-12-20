"""Child process run ONLY by modal_launch after the Gate reserved cost. Scrubbed env, one token.
Pilot: page 1 first, rest only if page 1 is valid. Larger stages: chunks on one warm container,
results appended to a partial file after every chunk, whole run capped by a wall-clock budget."""
import json
import sys
import time
from pathlib import Path

CHUNK = 40


def main():
    manifest, run_id, max_calls, timeout_s = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    examples_out = Path(sys.argv[5]) if len(sys.argv) > 5 else Path("model_examples.json")
    max_pages = int(sys.argv[6]) if len(sys.argv) > 6 else 20
    wall_s = int(sys.argv[7]) if len(sys.argv) > 7 else timeout_s
    partial = Path(sys.argv[8]) if len(sys.argv) > 8 else None
    t_end = time.time() + wall_s
    from pramaan.render import render_file
    rows = [json.loads(l) for l in Path(manifest).read_text().splitlines() if l.strip()][:max_pages]
    base = Path(manifest).parent
    import os
    reuse = {}
    if os.environ.get("PRAMAAN_REUSE"):  # stored reads from earlier runs of the same pages
        for src in os.environ["PRAMAAN_REUSE"].split(":"):
            for l in Path(src).read_text().splitlines():
                if l.strip():
                    rr = json.loads(l)
                    for x in rr.get("reads", []):
                        reuse.setdefault(x["id"], []).append(x)
    items = []
    for r in rows:
        pg = render_file(base / r["path"])
        items.append({"id": r["id"], "task": r["task"], "png": pg.png, "pixel_sha256": pg.pixel_sha256,
                      "stored": reuse.get(r["id"], [])})
    from pramaan.launch.modal_app import app, download_weights, read_pages
    results, calls, gpu, ok = [], 0, None, False
    with app.run():  # ephemeral app: stops when this block exits
        dl = download_weights.remote()  # CPU only; skips if weights already in the Volume
        examples_out.write_text(json.dumps(dl))
        first = json.loads(read_pages.remote(items[:1], min(time.time() + timeout_s - 60, t_end), 3, True))
        results += first["results"]; calls += first["calls"]; gpu = first.get("gpu")
        fresh = first.get("fresh_calls", first["calls"])
        ok = all("reads" in r and not any(x.get("error") for x in r["reads"]) for r in first["results"])
        if partial:
            partial.write_text("".join(json.dumps(r) + "\n" for r in results))
        i = 1
        while ok and i < len(items) and time.time() < t_end - 120 and calls < max_calls:
            chunk = items[i:i + CHUNK]
            deadline = min(time.time() + timeout_s - 90, t_end - 60)
            res = json.loads(read_pages.remote(chunk, deadline, min(max_calls - calls, 3 * len(chunk)), False))
            results += res["results"]; calls += res["calls"]; fresh += res.get("fresh_calls", res["calls"])
            if partial:
                with open(partial, "a") as f:
                    f.writelines(json.dumps(r) + "\n" for r in res["results"])
            i += len(chunk)
    print(json.dumps({"run_id": run_id, "first_page_valid": ok, "calls": calls, "gpu": gpu,
                      "pages_returned": len(results), "fresh_calls": fresh, "results": results, "app_id": None, "call_ids": []}))


if __name__ == "__main__":
    main()
