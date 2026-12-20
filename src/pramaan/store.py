"""SQLite persistence: runs, decisions (immutable machine output) and human reviews (separate)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(run_id TEXT PRIMARY KEY, kind TEXT, reader TEXT, revision TEXT,
  policy_sha TEXT, prompt_manifest TEXT, created REAL, status TEXT, meta TEXT);
CREATE TABLE IF NOT EXISTS decisions(digest TEXT, run_id TEXT, id TEXT, task TEXT, variant TEXT,
  body TEXT, created REAL, PRIMARY KEY(run_id, id, task, variant));
CREATE TABLE IF NOT EXISTS reviews(rid INTEGER PRIMARY KEY AUTOINCREMENT, run_id TEXT, id TEXT, task TEXT,
  action TEXT, minor INTEGER, note TEXT, created REAL);
CREATE TABLE IF NOT EXISTS pages(id TEXT PRIMARY KEY, pixel_sha TEXT, png BLOB, task TEXT, created REAL);
CREATE INDEX IF NOT EXISTS dec_digest ON decisions(digest);
"""


def request_digest(pixel_sha: str, task: str, settings: dict, policy_sha: str) -> str:
    """Dedup key: image + task + reader settings + policy. A policy change never reuses a decision."""
    return hashlib.sha256(json.dumps([pixel_sha, task, settings, policy_sha], sort_keys=True).encode()).hexdigest()


class Store:
    def __init__(self, path: str | Path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, check_same_thread=False)
        self.db.executescript(SCHEMA)

    def add_run(self, run_id, kind, reader, revision, policy_sha, prompt_manifest, meta=None):
        self.db.execute("INSERT OR IGNORE INTO runs VALUES(?,?,?,?,?,?,?,?,?)",
                        (run_id, kind, reader, revision, policy_sha, json.dumps(prompt_manifest), time.time(),
                         "running", json.dumps(meta or {})))
        self.db.commit()

    def finish_run(self, run_id, status="complete"):
        self.db.execute("UPDATE runs SET status=? WHERE run_id=?", (status, run_id))
        self.db.commit()

    def put_page(self, id, pixel_sha, png, task):
        self.db.execute("INSERT OR IGNORE INTO pages VALUES(?,?,?,?,?)", (id, pixel_sha, png, task, time.time()))
        self.db.commit()

    def page(self, id) -> tuple | None:
        return self.db.execute("SELECT pixel_sha, png, task FROM pages WHERE id=?", (id,)).fetchone()

    def put_decision(self, digest, run_id, d: dict):
        self.db.execute("INSERT OR IGNORE INTO decisions VALUES(?,?,?,?,?,?,?)",
                        (digest, run_id, d["id"], d["task"], d["variant"], json.dumps(d), time.time()))
        self.db.commit()

    def cached(self, digest, variant) -> dict | None:
        r = self.db.execute("SELECT body FROM decisions WHERE digest=? AND variant=? LIMIT 1",
                            (digest, variant)).fetchone()
        return json.loads(r[0]) if r else None

    def decisions(self, run_id=None, status=None, reason=None) -> list[dict]:
        q, a = "SELECT body, run_id FROM decisions WHERE 1=1", []
        if run_id:
            q += " AND run_id=?"; a.append(run_id)
        rows = []
        for body, rid in self.db.execute(q + " ORDER BY created DESC", a):
            d = json.loads(body); d["run_id"] = rid
            if status and d["status"] != status:
                continue
            if reason and reason not in d.get("reason_codes", []):
                continue
            rows.append(d)
        return rows

    def runs(self) -> list[dict]:
        cols = ["run_id", "kind", "reader", "revision", "policy_sha", "prompt_manifest", "created", "status", "meta"]
        return [dict(zip(cols, r)) for r in self.db.execute("SELECT * FROM runs ORDER BY created DESC")]

    def add_review(self, run_id, id, task, action, minor, note):
        if action not in ("correct", "confirm", "unresolved"):
            raise ValueError("bad action")
        if minor is not None and (isinstance(minor, bool) or not isinstance(minor, int)):
            raise ValueError("minor must be int")
        self.db.execute("INSERT INTO reviews(run_id,id,task,action,minor,note,created) VALUES(?,?,?,?,?,?,?)",
                        (run_id, id, task, action, minor, (note or "")[:500], time.time()))
        self.db.commit()

    def reviews(self, id=None) -> list[dict]:
        q = "SELECT run_id,id,task,action,minor,note,created FROM reviews"
        rows = self.db.execute(q + (" WHERE id=?" if id else "") + " ORDER BY rid", (id,) if id else ())
        return [dict(zip(["run_id", "id", "task", "action", "minor", "note", "created"], r)) for r in rows]
