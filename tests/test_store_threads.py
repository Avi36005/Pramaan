"""Several uploads and page views at once must not share one SQLite cursor."""
import importlib.util
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def test_parallel_requests_do_not_collide(tmp_path):
    path = Path(__file__).resolve().parents[1] / "scripts/serve_dashboard.py"
    spec = importlib.util.spec_from_file_location("serve_dashboard_threads", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    store = module.api.Store(tmp_path / "t.sqlite")

    def one(i):
        pid = f"p{i}"
        store.put_page(pid, "x", b"png" * 2000, "payable_now")
        for v in ("B0", "V3"):
            store.put_decision(f"d{i}", "r", {"id": pid, "task": "payable_now", "variant": v, "status": "abstain", "note": "n" * 500})
        found = [d["variant"] for d in store.decisions() if d["id"] == pid]
        return sorted(found) == ["B0", "V3"] and store.page(pid)[0] == "x" and store.reviews(pid) == []

    with ThreadPoolExecutor(12) as pool:
        assert all(pool.map(one, range(250)))
