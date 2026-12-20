"""Local review API (FastAPI + SQLite). Binds to 127.0.0.1. No cloud calls, ever, from this process.

Reader for uploads: Patram on a local CUDA GPU if available; otherwise uploads are stored and
marked `pending_reader` (honest unavailable state). The fixture backend exists only for tests/demo
of the UI and every row it produces is labelled TEST FIXTURE.
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictInt

from ..pipeline import run_page
from ..policy import Policy
from ..prompts import manifest as prompt_manifest
from ..readers import ReaderUnavailable, get_reader
from ..render import RenderError, render_bytes
from ..store import Store, request_digest

ROOT = Path(__file__).resolve().parents[3]


class ReviewIn(BaseModel):
    run_id: str
    id: str
    task: str = "payable_now"
    action: str
    minor: StrictInt | None = None
    note: str = ""


def create_app(db_path: str | None = None, backend: str | None = None, fixtures: str | None = None,
               policy_path: str | None = None) -> FastAPI:
    db_path = db_path or os.environ.get("PRAMAAN_DB", str(ROOT / "var" / "pramaan.sqlite"))
    backend = backend or os.environ.get("PRAMAAN_BACKEND", "patram-cuda")
    store = Store(db_path)
    pol_path = Path(policy_path) if policy_path else ROOT / "policies" / "policy-v1.json"
    policy = Policy.load(pol_path) if pol_path.exists() else None
    reader = None
    reader_status = "unavailable"
    try:
        if backend == "fixture":
            reader = get_reader("fixture", publish=False, path=fixtures)
        else:
            reader = get_reader("patram-cuda", publish=True)
        ok, reader_status = reader.available()
        if not ok:
            reader = None
    except ReaderUnavailable as e:
        reader_status = str(e)
    pool = ThreadPoolExecutor(max_workers=1)  # bounded local queue; one page at a time
    lock = threading.Lock()
    run_id = "ui-" + hashlib.sha256(f"{backend}:{policy.sha256 if policy else 'none'}".encode()).hexdigest()[:8]
    store.add_run(run_id, "fixture" if backend == "fixture" else "live-local", backend,
                  getattr(reader, "revision", None), policy.sha256 if policy else None, prompt_manifest())

    app = FastAPI(title="Pramaan local review", docs_url="/api/docs")

    @app.get("/api/health")
    def health():
        return {"ok": True, "reader": backend, "reader_available": reader is not None, "reader_status": reader_status,
                "test_fixture": backend == "fixture", "policy": (policy.version + ":" + policy.sha256[:12]) if policy else None,
                "policy_frozen": policy is not None, "cloud_calls": "This server never contacts Modal or any cloud service."}

    def process(pid: str, page, task: str):
        settings = {"reader": backend, "prompts": prompt_manifest()}
        digest = request_digest(page.pixel_sha256, task, settings, policy.sha256 if policy else "none")
        if store.cached(digest, "V3"):
            return "cached"
        with lock:
            res = run_page(reader, pid, task, page, policy=policy)
        for d in res.decisions.values():
            store.put_decision(digest, run_id, d.model_dump(mode="json"))
        return "new"

    @app.post("/api/upload")
    async def upload(file: UploadFile = File(...), task: str = Query("payable_now")):
        if task not in ("payable_now", "invoice_total"):
            raise HTTPException(422, "bad task")
        data = await file.read(25 * 1024 * 1024 + 1)
        try:
            page = render_bytes(data)
        except RenderError as e:
            raise HTTPException(422, f"rejected: {e}")
        pid = "u" + page.pixel_sha256[:11]
        store.put_page(pid, page.pixel_sha256, page.png, task)
        if reader is None:
            return {"id": pid, "state": "pending_reader", "reader_status": reader_status}
        fut = pool.submit(process, pid, page, task)
        try:
            state = fut.result(timeout=600)
        except Exception as e:  # recorded, never retried silently
            return JSONResponse({"id": pid, "state": "error", "error": type(e).__name__}, status_code=500)
        return {"id": pid, "state": state}

    @app.get("/api/decisions")
    def decisions(status: str | None = None, reason: str | None = None, variant: str = "V3"):
        rows = [d for d in store.decisions(status=status, reason=reason) if d["variant"] == variant]
        for d in rows:
            d["reviews"] = store.reviews(d["id"])
        return rows

    @app.get("/api/decision/{pid}")
    def decision(pid: str):
        rows = [d for d in store.decisions() if d["id"] == pid]
        if not rows:
            raise HTTPException(404, "no decision for this page")
        return {"variants": {d["variant"]: d for d in rows}, "reviews": store.reviews(pid)}

    @app.get("/api/page/{pid}.png")
    def page_png(pid: str):
        r = store.page(pid)
        if not r:
            raise HTTPException(404)
        return Response(r[1], media_type="image/png")

    @app.post("/api/review")
    def review(r: ReviewIn):
        try:
            store.add_review(r.run_id, r.id, r.task, r.action, r.minor, r.note)
        except ValueError as e:
            raise HTTPException(422, str(e))
        return {"ok": True, "note": "machine decision unchanged; review stored separately"}

    @app.get("/api/runs")
    def runs():
        out = store.runs()
        for p in sorted((ROOT / "runs").glob("*/metrics.json")) if (ROOT / "runs").exists() else []:
            m = json.loads(p.read_text())
            out.append({"run_id": p.parent.name, "kind": m["label"], "metrics": m["variants"],
                        "comparisons": m.get("comparisons", {}), "predict": m.get("predict")})
        return out

    @app.get("/api/experiments")
    def experiments():
        res = []
        for p in sorted((ROOT / "runs").glob("*/metrics.json")) if (ROOT / "runs").exists() else []:
            m = json.loads(p.read_text())
            rc = p.parent / "risk_coverage.json"
            res.append({"run": p.parent.name, "label": m["label"], "variants": m["variants"],
                        "comparisons": m.get("comparisons", {}),
                        "curve": json.loads(rc.read_text()) if rc.exists() else None})
        return res

    dist = ROOT / "web" / "dist"
    if dist.exists():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/{path:path}")
        def spa(path: str):
            return FileResponse(dist / "index.html")

    return app


def main():
    import argparse

    import uvicorn
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="patram-cuda", choices=["patram-cuda", "fixture"])
    ap.add_argument("--fixtures")
    ap.add_argument("--db")
    ap.add_argument("--policy", help="policy JSON (default policies/policy-v1.json)")
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    uvicorn.run(create_app(a.db, a.backend, a.fixtures, a.policy), host="127.0.0.1", port=a.port)


if __name__ == "__main__":
    main()
