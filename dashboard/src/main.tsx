import { Build } from "./Build";
import { StageCompare } from "./Evidence";
import { StrictMode, useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/hanken-grotesk/400.css";
import "@fontsource/hanken-grotesk/500.css";
import "@fontsource/hanken-grotesk/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "./style.css";
import type { Bundle, Case, Run } from "./types";
import { CaseView, usePlay } from "./CaseView";
import { money, pct, STAGES } from "./format";

import { Brand, Landing } from "./Landing";
import { Challenge } from "./Challenge";
import { Curve } from "./Curve";
import { Fields } from "./Fields";
import { Fresh } from "./Fresh";
import { Impact } from "./Impact";
import { headline } from "./projection";
import "./workspace.css";

const views = [
  ["challenge","Your turn","M4 20h4L21 7l-4-4L4 16zM14 6l4 4"],
  ["results","Evaluation","M4 19V9m8 10V4m8 15v-6"],
  ["fields","20 GST fields","M4 5h4v4H4zM12 7h8M4 14h4v4H4zM12 16h8"],
  ["pages","Invoices","M5 3h14v18H5zM9 8h6m-6 4h6m-6 4h4"],
  ["queue","Review queue","M4 5h16v14H4zM8 12l3 3 5-6"],
  ["stories","Failure analysis","M12 3 2 21h20ZM12 10v4m0 3v.3"],
  ["impact","Impact","M4 5h16v14H4zM4 10h16M9 10v9"],
  ["reproduce","Reproduce","M4 11a8 8 0 1 1 2 7M4 4v7h7"],
  ["fresh","Test your own","M4 16v5h16v-5M12 3v13m-5-8 5-5 5 5"]
];

const embedded = document.getElementById("recorded-data");
const offline: Bundle | undefined = embedded ? JSON.parse(embedded.textContent!) : undefined;
const chartUrl = (name:string)=>offline?.charts?.[name] ?? "data/"+name+".svg";

function useHash(): [string, (h: string) => void] {
  const [h, setH] = useState(location.hash.slice(1));
  useEffect(() => { const f = () => setH(location.hash.slice(1)); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  return [h, (x) => { location.hash = x; }];
}

function Bar({ v, N }: { v: Run["variants"][string]; N: number }) {
  const [ref, play] = usePlay<HTMLDivElement>();
  const ok = v.accepted - v.wrong_accepted;
  const seg = [["ok", ok], ["wrong", v.wrong_accepted], ["review", v.review], ["abstain", v.abstain]] as const;
  return (
    <div ref={ref} className={`bar ${play}`} role="img" aria-label={`${ok} correct accepts, ${v.wrong_accepted} wrong, ${v.review} review, ${v.abstain} abstain of ${N}`}>
      {seg.map(([k, n]) => n > 0 && <span key={k} className={`seg ${k}`} style={{ flexGrow: n }} />)}
    </div>
  );
}

function StageTable({ run }: { run: Run }) {
  return (
    <table className="stages">
      <thead>
        <tr><th>Stage</th><th className="w-bar">Every page, left to right</th><th className="n">Accepted</th><th className="n">Wrong</th>
          <th className="n">Review</th><th className="n">Abstain</th><th className="n">Silent error (95% CI)</th></tr>
      </thead>
      <tbody>
        {Object.entries(run.variants).map(([k, v]) => (
          <tr key={k} className={k === "V3" ? "final" : ""}>
            <td><b>{STAGES[k].name}</b><div className="muted small">{STAGES[k].what}</div></td>
            <td className="w-bar"><Bar v={v} N={run.N} /></td>
            <td className="n">{v.accepted}</td>
            <td className={`n ${v.wrong_accepted ? "neg" : "zero"}`}>{v.wrong_accepted}</td>
            <td className="n">{v.review}</td>
            <td className="n">{v.abstain}</td>
            <td className="n">{pct(v.silent_error_rate)} <span className="muted small">{pct(v.silent_error_ci95[0])}–{pct(v.silent_error_ci95[1])}</span></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

const KIND_NOTE: Record<string, string> = {
  headline: "Headline. New pages in known layouts, scored once after the policy was frozen.",
  comparison: "The same stored reads pushed through the previous (v3) code, for a paired comparison.",
  earlier: "Earlier frozen version. Not rerun under v4.",
  exploratory: "Exploratory. Parser fixes were informed by this set's failures, so treat as post-hoc.",
  "pre-registered": "Pre-registered first result on the public benchmark, before any fix.",
};

function Results({ b }: { b: Bundle }) {
  const [sel, setSel] = useState(0);
  const run = b.runs[sel];
  const plain = headline(b, "B0"), ours = headline(b, "V3");
  return (
    <>
      <h2>Evaluation overview</h2>
      <p className="muted">480 synthetic pages from 160 base invoices · Recorded Patram 1.5 reads</p>
      <p className="note">Plain Patram accepted {plain.accepted} amounts and <b>{plain.wrong} were wrong</b>. Pramaan v4 accepted {ours.accepted} and <b>{ours.wrong} was wrong</b>. The cost is coverage: {pct(plain.accepted / plain.pages)} of pages accepted without a person falls to {pct(ours.accepted / ours.pages)}.</p>
      <p className="note"><b>Is Patram’s own confidence enough?</b> Not here. Keep its 348 most confident amounts and 24 to 28 are wrong, depending on the score used. Pramaan’s 348 have 1 wrong. <a href="https://github.com/Avi36005/Pramaan/blob/main/results/confidence/README.md">See the test</a></p>
      <div className="summary">
        {b.runs.filter(r=>r.kind==="headline").map(r=><div key={r.name}>
          <h3>{r.name.startsWith("intl")?"International":"Indian stress"} · {r.N} pages</h3>
          <div className="metrics">{[["Accepted",r.variants.V3.accepted],["Wrong",r.variants.V3.wrong_accepted],["Review",r.variants.V3.review],["Abstain",r.variants.V3.abstain]].map(([label,n])=>
            <div key={label}><small>{label}</small><strong>{n}</strong></div>)}</div>
          <Bar v={r.variants.V3} N={r.N}/>
          <div className="small muted">Plain Patram had {r.variants.B0.wrong_accepted} wrong accepts · v4 coverage {pct(r.variants.V3.coverage)}</div>
        </div>)}
      </div>
      <StageCompare b={b}/>
      <Curve b={b}/>
      <details className="points"><summary>Accepted accuracy vs. human review</summary>
        <p>Measured operating points. V1 uses structured Patram output plus arithmetic. Each point uses the original settings.</p>
        {["stress_fresh","intl_fresh"].map(s=><figure key={s}><figcaption>{s==="stress_fresh"?"Indian stress · 300 pages":"International · 180 pages"}</figcaption>
          <a href={chartUrl(s)} target="_blank" rel="noreferrer"><img src={chartUrl(s)} alt="Open measured accuracy and review table at full size"/></a></figure>)}
      </details>
      <section className="block">
        <div className="block-head">
          <h2>Every frozen result</h2>
          <label className="sel">
            <span className="muted small">Result set</span>
            <select value={sel} onChange={(e) => setSel(+e.target.value)}>
              {b.runs.map((r, i) => <option key={i} value={i}>{r.version} · {r.label} · {r.N} pages</option>)}
            </select>
          </label>
        </div>
        <p className="note"><b>{run.version}, {run.label}.</b> {KIND_NOTE[run.kind]} Page kinds: {Object.entries(run.kinds).map(([k, n]) => `${n} ${k}`).join(", ")}.</p>
        <div className="table-area"><StageTable run={run} /></div>
        <div className="legend">
          <span><i className="seg ok" />accepted, correct</span><span><i className="seg wrong" />accepted, wrong</span>
          <span><i className="seg review" />sent for review</span><span><i className="seg abstain" />abstained</span>
        </div>
        <p className="muted small">
          The Wilson intervals describe pages. Each headline base has three related variants. For v4, at least one wrong accept affected 0 of 100 stress bases and 1 of 60 international bases. Wrong means an accepted value that differs from the answer key, or any
          value accepted on a page whose correct action is review or abstain. The last two stages agree on both headline sets.
        </p>
      </section>
    </>
  );
}

function Stories({ b, open }: { b: Bundle; open: (id: string) => void }) {
  const caught = b.cases.find((c) => c.id === b.featured.caught)!;
  const fail = b.cases.find((c) => c.id === b.featured.failure)!;
  const all = b.cases.filter((c) => c.caught_by_v4);
  return (
    <>
      <section className="story">
        <h2>The photocopy misread that v4 catches</h2>
        <p className="lede">
          On a faded photocopy, Patram read the amount payable as {money(caught.v3code.minor, "INR")}. The true amount is{" "}
          {money(caught.answer_key.minor, "INR")}. The direct question, the structured read and the audit read all made the
          same mistake, so v3 accepted it: three reads by one model on the same pixels are not independent. v4 asks
          Patram to read the whole summary block instead. In that read the payable row is {money(caught.arithmetic.A2?.printed_payable, "INR")},
          which disagrees with the first read, so the page goes to a person with both candidates shown. The summary read
          is not perfect either: it tagged the brought-forward balance as an advance, so its own equation fails. v4
          blocks on either signal; it never uses the summary read to supply a value.
        </p>
        <CaseView c={caught} threshold={b.provenance.threshold} />
        <p className="small">
          v4 catches all {all.length} of v3's wrong accepts on this set:{" "}
          {all.map((c, i) => <span key={c.id}>{i ? ", " : ""}<button className="link" onClick={() => open(c.id)}>{c.id}</button> ({c.answer_key.corruption})</span>)}.
          Four are the same photocopy misread.
        </p>
      </section>

      <section className="story">
        <h2>The failure v4 still makes</h2>
        <p className="lede">
          This invoice is paid in full, so the answer is {money(0, "EUR")}. Patram's direct answer text was "0,00 €", correct, though the plain
          baseline sent it for review because the separator is ambiguous. The
          structured read misread the summary rows and produced {money(fail.decisions.V3.minor, "EUR")}. Its rows happen to
          add up, so v4 accepted a negative amount payable. A negative payable should never be accepted automatically.
          The v5 candidate adds that rule. It is not in v4, and no v4 number includes it.
        </p>
        <CaseView c={fail} threshold={b.provenance.threshold} />
      </section>
    </>
  );
}

const FILTERS: [string, string, (c: Case) => boolean][] = [
  ["all", "All", () => true],
  ["correct_accept", "Accepted, correct", (c) => c.outcome === "correct_accept"],
  ["wrong_accept", "Accepted, wrong", (c) => c.outcome === "wrong_accept"],
  ["review", "Sent for review", (c) => c.outcome === "review"],
  ["abstain", "Abstained", (c) => c.outcome === "abstain"],
  ["caught", "Caught by v4", (c) => c.caught_by_v4],
  ["needless", "Plain Patram was right, v4 did not accept", (c) => c.needless_review],
];

function Pages({ b, id, open, queue }: { queue: boolean; b: Bundle; id: string | null; open: (id: string) => void }) {
  const [set, setSet] = useState<"all" | "stress_fresh" | "intl_fresh">("all");
  const [f, setF] = useState(queue ? "review" : "all");
  const [q, setQ] = useState("");
  const fn = FILTERS.find((x) => x[0] === f)![2];
  const list = useMemo(() => b.cases.filter((c) => (set === "all" || c.set === set) && fn(c) && c.id.includes(q.trim().toLowerCase())), [b, set, fn, q]);
  // the linked page if the current filter shows it, else the first match (so changing a filter changes the view)
  const cur = list.find((c) => c.id === id) ?? list[0];
  const count = (g: (c: Case) => boolean) => b.cases.filter((c) => (set === "all" || c.set === set) && g(c)).length;
  return (
    <section className="explorer">
      <aside>
        <div className="seg-ctl" role="group" aria-label="Test set">
          {(["all", "stress_fresh", "intl_fresh"] as const).map((s) => (
            <button key={s} aria-pressed={set === s} onClick={() => setSet(s)}>{s === "all" ? "Both" : s === "stress_fresh" ? "Stress (300)" : "International (180)"}</button>
          ))}
        </div>
        {!queue && <ul className="filters">
          {FILTERS.map(([k, label, g]) => (
            <li key={k}><button aria-pressed={f === k} onClick={() => setF(k)}><span>{label}</span><span className="n">{count(g)}</span></button></li>
          ))}
        </ul>}
        {queue && <strong>{list.length} invoices for review</strong>}
        <input className="search" placeholder="Find a page by id" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Find a page by id" />
        <ul className="list">
          {list.map((c) => (
            <li key={c.id}>
              <button aria-current={cur?.id === c.id} onClick={() => open(c.id)}>
                <span className={`dot o-${c.outcome}`} />
                <span className="id">{c.id}</span>
                <span className="muted small">{c.answer_key.corruption.replace("_", " ")}</span>
              </button>
            </li>
          ))}
          {list.length === 0 && <li className="muted small empty">No pages match. Clear the search or choose another filter.</li>}
        </ul>
      </aside>
      <div>{cur ? <CaseView key={cur.id} c={cur} showKey={false} threshold={b.provenance.threshold} /> : null}</div>
    </section>
  );
}

function Reproduce({ b }: { b: Bundle }) {
  const pv = b.provenance;
  return (
    <section className="block prose">
      <h2>Check the main results yourself</h2>
      <p>Everything on this page comes from files in the repository. Three commands, using the CPU environment.</p>
      <pre className="cmd">{`python3.12 -m venv .venv && . .venv/bin/activate
pip install -r requirements-cpu.lock && pip install -e .
python scripts/reproduce.py`}</pre>
      <p>It verifies the checksums of every frozen result and every page, re-fits the v4 threshold from calibration sets
        only, replays the stored Patram outputs for the 480 pages through the frozen v4 code and requires byte-identical decisions, then
        re-scores every result from v1 to v4 with review and abstain counted separately. Run <code>python scripts/audit/recompute.py</code> to recount the receipts and planted-note tests too.</p>
      <h3>Run Patram yourself</h3>
      <p>Use a separate environment for a fresh run on one 24 GB NVIDIA GPU and the official Patram 1.5 weights (accept the model's terms on Hugging Face first):</p>
      <pre className="cmd">{`pip install -r requirements-gpu.txt && pip install -e .
python evaluate.py --config configs/v4_fresh.yaml --backend cuda --fresh
python scripts/run_on_folder.py path/to/your/pages --backend cuda      # your own PDFs or images`}</pre>
      <h3>What produced these outputs</h3>
      <dl className="prov">
        <div><dt>Model</dt><dd>{pv.model} at revision {pv.revision.slice(0, 12)}</dd></div>
        <div><dt>Decoding</dt><dd>greedy, one beam, at most {String(pv.decoding.max_new_tokens)} new tokens</dd></div>
        <div><dt>Hardware</dt><dd>{pv.gpu}, torch {pv.torch}, transformers {pv.transformers}</dd></div>
        <div><dt>Policy</dt><dd>{pv.policy}, threshold {pv.threshold}, sha256 {pv.policy_sha256.slice(0, 16)}…</dd></div>
      </dl>
      <h3>Limits</h3>
      <ul>
        <li>Every page shown in this workspace is synthetic, including both public Hyperbots benchmarks. Real receipts and real Indian invoice photos were tested separately; their images are not shown here.</li>
        <li>This page replays stored outputs. It does not call the model.</li>
        <li>Earlier test sets (v1–v3) were not rerun under v4; their results are shown as they were frozen.</li>
        <li>Acceptance covers one extracted field. Pramaan never approves an invoice or moves money.</li>
      </ul>
    </section>
  );
}

function App() {
  const [b, setB] = useState<Bundle | null>(offline ?? null);
  const [err, setErr] = useState("");
  const [hash, go] = useHash();
  useEffect(() => { if(offline) return; fetch("data/bundle.json").then((r) => { if (!r.ok) throw new Error(`bundle.json returned ${r.status}`); return r.json(); }).then(setB).catch((e) => setErr(String(e))); }, []);
  const [v,id] = hash.split("/");
  const heading = views.find(([k])=>k===v)?.[1];
  useEffect(()=>{window.scrollTo(0,0)},[hash]);
  // On a phone the menu scrolls sideways, so keep the open page in view.
  useEffect(()=>{document.querySelector(".rail [aria-current]")?.scrollIntoView({block:"nearest",inline:"center"})},[v,b]);
  useEffect(()=>{document.title=(heading?heading+" · ":"")+"Pramaan by Team Kryptonite"},[heading]);
  if(err) return <div role="alert" className="notice"><p>The recorded results did not load. Check your connection and try again.</p><button onClick={()=>location.reload()}>Try again</button><p className="muted small">{err}</p></div>;
  if(!b) return <p role="status" className="notice muted">Loading recorded evidence…</p>;
  if(!heading) return <Landing b={b}/>;
  return <div className="shell">
    <aside className="rail"><Brand/><nav aria-label="Workspace">
      {views.map(([k,name,path])=><a key={k} href={"#"+k} aria-current={v===k?"page":undefined}>
        <svg width="19" height="19" viewBox="0 0 24 24" stroke="currentColor" fill="none" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={path}/></svg>{name}
        {k==="queue" && <small>{b.cases.filter(c=>c.outcome==="review").length}</small>}
      </a>)}
    </nav><div className="rail-end">Patram 1.5<br/>Frozen policy · v4</div></aside>
    <main className="desk">
      <header className="crumb"><h1>{heading}</h1><strong>{v==="fresh"?"Needs a 24 GB GPU":v==="impact"?"Hypothetical projection":v==="fields"?"Recorded inference":"Recorded inference · Synthetic"}</strong></header>
      {v==="challenge" && <Challenge b={b}/>}
      {v==="results" && <Results b={b}/>}
      {v==="fields" && <Fields/>}
      {v==="stories" && <Stories b={b} open={x=>go("pages/"+x)}/>}
      {(v==="pages" || v==="queue") && <Pages key={v} queue={v==="queue"} b={b} id={id??null} open={x=>go(v+"/"+x)}/>}
      {v==="impact" && <Impact b={b}/>}
      {v==="reproduce" && <><Reproduce b={b}/><Build/></>}
      {v==="fresh" && <Fresh bHash={b.provenance.policy_sha256}/>}
    </main>
  </div>
}
createRoot(document.getElementById("root")!).render(<StrictMode><App /></StrictMode>);
