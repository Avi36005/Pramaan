import { StrictMode, useCallback, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Evidence = { page: number; label: string; raw: string | null; role: string | null; region: string };
type Review = { action: string; minor: number | null; note: string; created: number };
type Decision = {
  id: string; task: string; status: "accept" | "review" | "abstain"; minor: number | null; unit: string | null;
  reason_codes: string[]; evidence: Evidence[]; variant: string; error: string | null; risk: number | null;
  candidates: number[]; reader: string; test_fixture: boolean; run_id: string; reviews?: Review[];
};
type Health = { reader: string; reader_available: boolean; reader_status: string; test_fixture: boolean;
  policy: string | null; policy_frozen: boolean; cloud_calls: string };
type Rates = { N: number; A: number; W: number; R: number; U: number; processing_errors: number;
  accepted_accuracy: number | null; coverage: number | null; review_share: number | null;
  abstain_share: number | null; silent_error_share: number | null };
type Experiment = { run: string; label: string; variants: Record<string, Rates>;
  comparisons: Record<string, { paired: Record<string, number>; silent_error_diff?: { diff: number | null; ci95?: number[]; valid_resamples: number } }>;
  curve: { points: { threshold: number; coverage: number | null; accepted_error: number | null; A: number; W: number }[] } | null };

const api = async <T,>(p: string, init?: RequestInit): Promise<T> => {
  const r = await fetch(p, init);
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
};

function money(minor: number | null, unit: string | null): string {
  if (minor === null) return "—";
  const neg = minor < 0; const m = Math.abs(minor);
  const r = Math.floor(m / 100).toString(); const p = (m % 100).toString().padStart(2, "0");
  const grouped = r.length > 3 ? r.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + r.slice(-3) : r;
  return `${neg ? "-" : ""}${unit === "INR" ? "₹" : ""}${grouped}.${p}${unit && unit !== "INR" ? " " + unit : ""}`;
}
const pct = (x: number | null | undefined) => (x === null || x === undefined ? "n/a" : `${(x * 100).toFixed(1)}%`);
const STATUS_LABEL = { accept: "Accepted", review: "Send for review", abstain: "No answer on page" } as const;

function Badge({ s }: { s: Decision["status"] }) {
  return <span className={`badge ${s}`}>{STATUS_LABEL[s]}</span>;
}

function Explain({ d }: { d: Decision }) {
  const t: Record<string, string> = {
    EXPLICIT_BALANCE: "The page prints the amount payable.", MATH_MATCH: "Invoice total and adjustments add up to it.",
    MATH_MISMATCH: "Printed rows do not add up — a person must check.", DUPLICATE_CONFLICTING_TARGET: "Two different payable amounts are printed.",
    FIELD_MISSING: "No payable amount is printed. Nothing was calculated in its place.", ADJUSTMENT_WITHOUT_BALANCE: "Payments or balances are shown but no final amount is readable.",
    TOTAL_AS_PAYABLE_NO_ADJUSTMENT: "No payments or balances appear, so the invoice total is the amount due.",
    MATH_UNCHECKED: "Arithmetic could not be checked (operands missing).", RISK_ABOVE_THRESHOLD: "Risk score above the frozen policy threshold.",
    NO_FROZEN_POLICY: "No calibrated policy yet, so everything goes to a person.", PROCESSING_ERROR: "The reader failed on this page.",
    STATE_CONFLICT: "The reader reported contradictory information.", MODEL_UNKNOWN: "The reader found no answer.",
    REREAD_CONFIRMED: "A second, cropped read confirmed the value.", ADJUSTMENT_UNRECONCILED: "Adjustments could not be tied to the printed amount.",
  };
  return <ul className="explain">{d.reason_codes.map((c) => <li key={c}><code>{c}</code> {t[c] ?? ""}</li>)}</ul>;
}

function ReviewDesk({ health, onChange }: { health: Health | null; onChange: () => void }) {
  const [rows, setRows] = useState<Decision[]>([]);
  const [sel, setSel] = useState<string | null>(null);
  const [zoom, setZoom] = useState(false);
  const [msg, setMsg] = useState("");
  const load = useCallback(() => api<Decision[]>("/api/decisions").then((r) => { setRows(r); if (!sel && r[0]) setSel(r[0].id); }), [sel]);
  useEffect(() => { load().catch((e) => setMsg(String(e))); }, [load]);
  const d = rows.find((r) => r.id === sel) ?? null;

  const upload = async (f: File) => {
    const fd = new FormData(); fd.append("file", f);
    setMsg("Reading page locally…");
    try {
      const r = await api<{ id: string; state: string; reader_status?: string }>("/api/upload", { method: "POST", body: fd });
      setMsg(r.state === "pending_reader" ? `Stored. Not read: ${r.reader_status}` : r.state === "cached" ? "Same page and settings: showing the earlier decision." : "Read complete.");
      await load(); setSel(r.id); onChange();
    } catch (e) { setMsg(String(e)); }
  };

  return (
    <div className="desk">
      <aside className="list" aria-label="Pages">
        <label className="upload">Add invoice (PNG, JPEG or single-page PDF)
          <input type="file" accept=".png,.jpg,.jpeg,.pdf,.webp" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
        </label>
        <p className="hint">Pages stay on this computer. {health?.cloud_calls}</p>
        {msg && <p className="msg" role="status">{msg}</p>}
        {rows.length === 0 && <p className="empty">No decisions yet. Upload a page{health && !health.reader_available ? " (the Patram reader is not available on this machine; uploads will wait)" : ""}.</p>}
        {rows.map((r) => (
          <button key={r.id} className={`row ${r.id === sel ? "on" : ""}`} onClick={() => setSel(r.id)}>
            <span className="mono">{r.id}</span><Badge s={r.status} /><span className="num">{money(r.minor, r.unit)}</span>
          </button>
        ))}
      </aside>
      {d ? (
        <section className="detail">
          <figure className={`page ${zoom ? "zoom" : ""}`}>
            <img src={`/api/page/${d.id}.png`} alt={`Invoice page ${d.id}`} onClick={() => setZoom(!zoom)} />
            <figcaption>Full page. {d.evidence.some((e) => e.region.startsWith("crop:")) ? "A cropped re-read was used (region listed below)." : "No precise location is claimed for the evidence."} Click to {zoom ? "fit" : "zoom"}.</figcaption>
          </figure>
          <div className="facts">
            {d.test_fixture && <p className="fixture">TEST FIXTURE — not a Patram reading</p>}
            <p className="label">Amount payable now</p>
            <p className="amount num">{money(d.minor, d.unit)}</p>
            <Badge s={d.status} />
            {d.unit === null && d.status === "accept" && <p className="warn">Currency not confirmed from the page — check before ledger entry.</p>}
            <Explain d={d} />
            {d.candidates.length > 0 && d.status !== "accept" && <p className="cand">Candidates seen (not accepted): {d.candidates.map((c) => money(c, null)).join(", ")}</p>}
            <table className="ev"><thead><tr><th>Printed label</th><th>Role</th><th className="r">As printed</th></tr></thead>
              <tbody>{d.evidence.map((e, i) => <tr key={i}><td>{e.label || "—"}</td><td>{e.role ?? ""}</td><td className="r num">{e.raw ?? (e.region !== "full_page" ? e.region : "—")}</td></tr>)}</tbody></table>
            <ReviewForm d={d} done={() => { load(); onChange(); }} />
          </div>
        </section>
      ) : <section className="detail empty">Select a page.</section>}
    </div>
  );
}

function ReviewForm({ d, done }: { d: Decision; done: () => void }) {
  const [amt, setAmt] = useState(""); const [note, setNote] = useState(""); const [err, setErr] = useState("");
  const send = async (action: string) => {
    setErr("");
    let minor: number | null = null;
    if (action === "correct") {
      if (!/^\d+(\.\d{1,2})?$/.test(amt.replace(/,/g, ""))) { setErr("Enter digits like 88000.00"); return; }
      const [r, p = ""] = amt.replace(/,/g, "").split("."); minor = parseInt(r) * 100 + parseInt((p + "00").slice(0, 2));
    }
    await api("/api/review", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ run_id: d.run_id, id: d.id, task: d.task, action, minor, note }) });
    setAmt(""); setNote(""); done();
  };
  return (
    <div className="review">
      <h3>Reviewer</h3>
      <p className="hint">Your entry is stored separately. The machine decision and benchmark results never change. No payment is made.</p>
      <div className="frow"><input aria-label="Corrected amount" placeholder="Corrected amount, e.g. 88000.00" value={amt} onChange={(e) => setAmt(e.target.value)} />
        <input aria-label="Note" placeholder="Note" value={note} onChange={(e) => setNote(e.target.value)} /></div>
      <div className="frow">
        <button onClick={() => send("correct")}>Save correction</button>
        <button onClick={() => send("confirm")} disabled={d.status !== "accept"}>Confirm value</button>
        <button onClick={() => send("unresolved")}>Mark unresolved</button>
      </div>
      {err && <p className="warn">{err}</p>}
      {(d.reviews ?? []).length > 0 && <ol className="audit">{d.reviews!.map((r, i) => <li key={i}>{new Date(r.created * 1000).toLocaleString()} · {r.action} {r.minor !== null ? money(r.minor, null) : ""} {r.note}</li>)}</ol>}
    </div>
  );
}

function Queue() {
  const [status, setStatus] = useState("review"); const [rows, setRows] = useState<Decision[]>([]);
  useEffect(() => { api<Decision[]>(`/api/decisions${status ? `?status=${status}` : ""}`).then(setRows); }, [status]);
  const reasons = useMemo(() => { const c: Record<string, number> = {}; rows.forEach((r) => r.reason_codes.forEach((x) => (c[x] = (c[x] ?? 0) + 1))); return c; }, [rows]);
  return (
    <section className="pane">
      <h2>Queue</h2>
      <div className="frow">{["review", "abstain", "accept", ""].map((s) => <button key={s} className={s === status ? "on" : ""} onClick={() => setStatus(s)}>{s ? STATUS_LABEL[s as Decision["status"]] : "All"}</button>)}</div>
      <p className="hint">{Object.entries(reasons).map(([k, v]) => `${k} ×${v}`).join(" · ") || "Nothing in this view."}</p>
      <table className="grid"><thead><tr><th>Page</th><th>Status</th><th className="r">Amount</th><th>Reasons</th><th>Reviewed</th></tr></thead>
        <tbody>{rows.map((r) => <tr key={r.id}><td className="mono">{r.id}</td><td><Badge s={r.status} /></td><td className="r num">{money(r.minor, r.unit)}</td><td>{r.reason_codes.join(", ")}</td><td>{(r.reviews ?? []).length ? (r.reviews!.at(-1)!.action) : "—"}</td></tr>)}</tbody></table>
    </section>
  );
}

function Experiments() {
  const [ex, setEx] = useState<Experiment[] | null>(null); const [t, setT] = useState(0.35);
  useEffect(() => { api<Experiment[]>("/api/experiments").then(setEx); }, []);
  if (!ex) return <section className="pane">Loading…</section>;
  if (ex.length === 0) return <section className="pane"><h2>Experiments</h2><p className="empty">No evaluation runs found in <code>runs/</code>. Run <code>python evaluate.py --config configs/release.yaml --backend cuda --fresh</code> on a CUDA machine. Nothing is shown until real results exist.</p></section>;
  return (
    <section className="pane">
      <h2>Experiments</h2>
      {ex.map((e) => (
        <article key={e.run} className="exp">
          <h3>{e.run} <span className={`kind ${e.label.startsWith("TEST") ? "fx" : ""}`}>{e.label}</span></h3>
          <table className="grid"><thead><tr><th>Variant</th><th className="r">N</th><th className="r">Accepted</th><th className="r">Wrong accepted</th><th className="r">Accepted accuracy</th><th className="r">Coverage</th><th className="r">Review</th><th className="r">Abstain</th><th className="r">Errors</th></tr></thead>
            <tbody>{Object.entries(e.variants).map(([v, r]) => <tr key={v}><td>{v}</td><td className="r num">{r.N}</td><td className="r num">{r.A}</td><td className="r num">{r.W}</td><td className="r num">{pct(r.accepted_accuracy)}</td><td className="r num">{pct(r.coverage)}</td><td className="r num">{pct(r.review_share)}</td><td className="r num">{pct(r.abstain_share)}</td><td className="r num">{r.processing_errors}</td></tr>)}</tbody></table>
          {Object.entries(e.comparisons).map(([k, c]) => <p key={k} className="hint">{k}: {Object.entries(c.paired).map(([a, b]) => `${a} ${b}`).join(", ") || "no paired changes"}{c.silent_error_diff?.ci95 ? ` · silent-error Δ ${pct(c.silent_error_diff.diff)} (95% CI ${pct(c.silent_error_diff.ci95[0])}…${pct(c.silent_error_diff.ci95[1])}, ${c.silent_error_diff.valid_resamples} resamples)` : ""}</p>)}
          {e.curve && (() => { const p = e.curve.points.reduce((a, b) => Math.abs(b.threshold - t) < Math.abs(a.threshold - t) ? b : a);
            return <div className="slider"><label>Exploratory threshold {p.threshold.toFixed(2)} <input type="range" min={0} max={1} step={0.05} value={t} onChange={(ev) => setT(+ev.target.value)} /></label>
              <span className="num">coverage {pct(p.coverage)} · accepted error {pct(p.accepted_error)} ({p.W}/{p.A})</span>
              <p className="hint">Exploratory view of precomputed points. The frozen release result above does not change.</p></div>; })()}
        </article>
      ))}
    </section>
  );
}

function Runs() {
  const [rows, setRows] = useState<{ run_id: string; kind: string; reader?: string; revision?: string | null; status?: string; created?: number }[]>([]);
  useEffect(() => { api<typeof rows>("/api/runs").then(setRows); }, []);
  return (
    <section className="pane"><h2>Run history</h2>
      {rows.length === 0 ? <p className="empty">No runs yet.</p> :
        <table className="grid"><thead><tr><th>Run</th><th>Kind</th><th>Reader</th><th>Model revision</th><th>Status</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.run_id}><td className="mono">{r.run_id}</td><td>{r.kind}</td><td>{r.reader ?? ""}</td><td className="mono">{r.revision ? r.revision.slice(0, 12) : "—"}</td><td>{r.status ?? "complete"}</td></tr>)}</tbody></table>}
    </section>
  );
}

function App() {
  const [tab, setTab] = useState("desk"); const [health, setHealth] = useState<Health | null>(null); const [tick, setTick] = useState(0);
  useEffect(() => { api<Health>("/api/health").then(setHealth).catch(() => setHealth(null)); }, [tick]);
  const tabs: [string, string][] = [["desk", "Review desk"], ["queue", "Queue"], ["exp", "Experiments"], ["runs", "Run history"]];
  return (
    <div className="shell">
      <nav className="side" aria-label="Sections">
        <h1>Pramaan</h1><p className="sub">Amount due, with evidence</p>
        {tabs.map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>)}
        <div className="status">
          <p>Reader: {health ? (health.reader_available ? health.reader : "unavailable") : "server offline"}</p>
          {health && !health.reader_available && <p className="small">{health.reader_status}</p>}
          {health?.test_fixture && <p className="fixture">TEST FIXTURE BACKEND</p>}
          <p className="small">Policy: {health?.policy_frozen ? health.policy : "not frozen — all to review"}</p>
          <p className="small">Never approves invoices or moves money.</p>
        </div>
      </nav>
      <main>{tab === "desk" ? <ReviewDesk health={health} onChange={() => setTick(tick + 1)} /> : tab === "queue" ? <Queue key={tick} /> : tab === "exp" ? <Experiments /> : <Runs />}</main>
    </div>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
