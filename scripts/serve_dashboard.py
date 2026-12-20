"""Serve the recorded dashboard and local v4 CUDA reader together on loopback."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from pramaan.app.api import create_app


def dashboard():
    dist = ROOT / "dashboard/dist"
    if not (dist / "data/bundle.json").exists():
        raise SystemExit("Build the dashboard first. See docs/INSTALL.md.")
    service = create_app(
        db_path=str(ROOT / "var/dashboard-v4.sqlite"),
        backend="patram-cuda",
        policy_path=str(ROOT / "policies/policy-v4.json"),
    )
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/")
    def index():
        return FileResponse(dist / "index.html")

    for name in ("assets", "data"):
        app.mount("/" + name, StaticFiles(directory=dist / name))
    app.mount("/", service)
    return app


if __name__ == "__main__":
    uvicorn.run(dashboard(), host="127.0.0.1", port=8765)
