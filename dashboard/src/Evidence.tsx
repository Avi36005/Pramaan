import { useState } from "react";
import type { Bundle, Case, Dec } from "./types";
import { money, pct, STATUS_LABEL } from "./format";
import { useReveal } from "./motion";

const CLEAN = "cc824aa5bd38", COPY = "3e940d4e338e";

/** Two pages of the same synthetic invoice. Only the photocopy effect differs. */
export function PhotocopySlider({ b }: { b: Bundle }) {
  const section = useReveal();
  const [at, move] = useState(50);
  const clean = b.cases.find(c => c.id === CLEAN), copy = b.cases.find(c => c.id === COPY);
  if (!clean || !copy) return null;
  const unit = copy.answer_key.unit, due = copy.answer_key.minor!, read = copy.decisions.B0.minor!;
  return <section className="candidate copies" ref={section}>
    <h2>One photocopy. {money(read - due, unit)} too high.</h2>
    <p>This is the same invoice twice. Patram read the clean page correctly. On the photocopy it read the first 6 of the amount due as an 8. Drag to compare.</p>
    <div className="slide">
      <img src={copy.original ?? copy.image} alt={`Photocopied summary. Amount payable now is ${money(due, unit)}, in thick smudged print.`}/>
      <div className="over" style={{ clipPath: `inset(0 ${100 - at}% 0 0)` }}><img src={clean.image} alt={`Clean summary of the same invoice. Amount payable now is ${money(due, unit)}.`}/></div>
      <span className="line" style={{ left: at + "%" }} aria-hidden="true"/>
      <input type="range" min="0" max="100" value={at} aria-label="Compare the clean page with the photocopy" aria-valuetext={`${at}% clean page`} onChange={e => move(+e.target.value)}/>
    </div>
    <div className="slideKey" aria-hidden="true"><span>← Clean page</span><span>Photocopy →</span></div>
    <div className="table-area"><table><thead><tr><th>What was decided</th><th>Clean page</th><th>Photocopy</th></tr></thead><tbody>
      <tr><th>Printed amount due</th><td>{money(clean.answer_key.minor, unit)}</td><td>{money(due, unit)}</td></tr>
      <tr><th>Plain Patram accepted</th><td>{money(clean.decisions.B0.minor, unit)}</td><td className="bad">{money(read, unit)}</td></tr>
      <tr><th>Pramaan v4</th><td>{clean.decisions.V3.status === "accept" ? "Accepted " + money(clean.decisions.V3.minor, unit) : STATUS_LABEL[clean.decisions.V3.status]}</td><td>{STATUS_LABEL[copy.decisions.V3.status]}</td></tr></tbody></table></div>
    <p className="small muted">Synthetic invoice, recorded reads. Pramaan did not find the right amount by itself. It stopped the wrong one and showed a person both candidates.</p>
  </section>;
}

const STAGES: { key: string; name: string; what: string; of: (c: Case) => Dec }[] = [
  { key: "B0", name: "Direct answer (B0)", what: "One plain question. Any amount that parses is accepted.", of: c => c.decisions.B0 },
  { key: "B1", name: "Structured rows (B1)", what: "Patram returns the summary rows as data.", of: c => c.decisions.B1 },
  { key: "V1", name: "+ Arithmetic", what: "The printed sums must not contradict the amount.", of: c => c.decisions.V1 },
  { key: "v3", name: "+ Audit read (v3)", what: "Patram looks again at every “due” label.", of: c => c.v3code },
  { key: "v4", name: "+ Summary read (v4)", what: "Patram reads the whole summary and the sums are redone.", of: c => c.decisions.V3 },
];
const GROUPS: { name: string; has: (c: Case) => boolean }[] = [
  { name: "All 480 pages", has: () => true },
  { name: "Indian", has: c => c.set === "stress_fresh" },
  { name: "International", has: c => c.set === "intl_fresh" },
  { name: "One valid answer", has: c => c.answer_key.kind === "answerable" },
  { name: "Indian photocopies", has: c => c.set === "stress_fresh" && c.answer_key.corruption === "photocopy" },
];
type End = "ok" | "wrong" | "review" | "abstain";
const end = (d: Dec, c: Case): End => d.status !== "accept" ? d.status : c.answer_key.kind === "answerable" && d.minor === c.answer_key.minor ? "ok" : "wrong";

export function StageCompare({ b }: { b: Bundle }) {
  const [group, setGroup] = useState(0), [left, setLeft] = useState(0), [right, setRight] = useState(4);
  const cases = b.cases.filter(GROUPS[group].has);
  const tally = (i: number) => {
    const n: Record<End, number> = { ok: 0, wrong: 0, review: 0, abstain: 0 };
    cases.forEach(c => n[end(STAGES[i].of(c), c)]++);
    return n;
  };
  const moved = (from: End, to: End) => cases.filter(c => end(STAGES[left].of(c), c) === from && end(STAGES[right].of(c), c) === to).length;
  const side = (i: number, set: (n: number) => void, label: string) => {
    const n = tally(i), kept = n.ok + n.wrong;
    return <article>
      <label>{label}<select value={i} onChange={e => set(+e.target.value)}>{STAGES.map((s, j) => <option key={s.key} value={j}>{s.name}</option>)}</select></label>
      <p className="small muted">{STAGES[i].what}</p>
      <div className="bar" role="img" aria-label={`${n.ok} correct, ${n.wrong} wrong, ${n.review} review, ${n.abstain} abstain`}>
        {(["ok", "wrong", "review", "abstain"] as const).map(k => n[k] > 0 && <span key={k} className={`seg ${k}`} style={{ flexGrow: n[k] }}/>)}</div>
      <dl><div><dt>Accepted</dt><dd>{kept}</dd></div><div className={n.wrong ? "bad" : ""}><dt>Wrong</dt><dd>{n.wrong}</dd></div><div><dt>Review</dt><dd>{n.review}</dd></div><div><dt>Abstain</dt><dd>{n.abstain}</dd></div><div><dt>Coverage</dt><dd>{pct(kept / cases.length)}</dd></div></dl>
    </article>;
  };
  const fixed = moved("wrong", "ok"), held = moved("wrong", "review") + moved("wrong", "abstain"), lost = moved("ok", "review") + moved("ok", "abstain"),
    gained = moved("review", "ok") + moved("abstain", "ok"), added = moved("ok", "wrong") + moved("review", "wrong") + moved("abstain", "wrong"), still = moved("wrong", "wrong");
  return <section className="block compareStages">
    <h2>Compare two stages</h2>
    <p className="muted">Counted in your browser from the recorded decisions. Both sides use the same {cases.length} pages.</p>
    <div className="chips" role="group" aria-label="Pages to compare">{GROUPS.map((g, i) => <button key={g.name} aria-pressed={group === i} onClick={() => setGroup(i)}>{g.name}</button>)}</div>
    <div className="sides">{side(left, setLeft, "From")}{side(right, setRight, "To")}</div>
    <ul aria-live="polite">
      {left === right ? <li>Pick two different stages to see what changed.</li> : <>
        <li><b>{fixed + held + still}</b> wrong amounts at the first stage: <b>{fixed}</b> corrected, <b>{held}</b> withheld, <b>{still}</b> still wrong.</li>
        <li><b>{added}</b> new wrong {added === 1 ? "amount" : "amounts"} at the second.</li>
        <li><b>{lost}</b> correct {lost === 1 ? "answer" : "answers"} withheld, <b>{gained}</b> released.</li></>}
    </ul>
    <p className="small muted">The page groups were chosen after the results were known, so treat them as exploratory. v3 here is the earlier code run on the same reads.</p>
  </section>;
}

export function Discrepancies({ b }: { b: Bundle }) {
  const gaps = (key: "B0" | "V3", copies = false) => b.cases.filter(c => c.set === "stress_fresh" && (!copies || c.answer_key.corruption === "photocopy") && c.answer_key.kind === "answerable" && end(c.decisions[key], c) === "wrong")
    .map(c => ({ c, gap: c.decisions[key].minor! - c.answer_key.minor! }));
  const sum = (g: { gap: number }[]) => g.reduce((n, x) => n + Math.abs(x.gap), 0);
  const n = b.cases.filter(c => c.set === "stress_fresh" && c.answer_key.kind === "answerable").length;
  const row = (name: string, g: { gap: number }[]) => {
    const over = g.filter(x => x.gap > 0), under = g.filter(x => x.gap < 0);
    return <tr><td>{name}</td><td className="n">{over.length}</td><td className="n">{money(sum(over), "INR")}</td><td className="n">{under.length}</td><td className="n">{money(sum(under), "INR")}</td></tr>;
  };
  const all = gaps("B0"), big = all.reduce((a, x) => Math.abs(x.gap) > Math.abs(a.gap) ? x : a);
  return <section className="block discrepancies">
    <h2>How large were the wrong amounts?</h2>
    <p className="note"><b>Measured on synthetic invoices. This is not money saved.</b> Each figure is the gap between the amount accepted and the amount printed, on Indian pages with one valid answer.</p>
    <div className="table-area"><table className="stages"><thead><tr><th>Pages and system</th><th className="n">Too high, pages</th><th className="n">Overstated by</th><th className="n">Too low, pages</th><th className="n">Understated by</th></tr></thead><tbody>
      {row("16 photocopies · plain Patram", gaps("B0", true))}{row("16 photocopies · Pramaan v4", gaps("V3", true))}
      {row(`All ${n} pages · plain Patram`, all)}{row(`All ${n} pages · Pramaan v4`, gaps("V3"))}</tbody></table></div>
    <ul>
      <li>On photocopies, plain Patram accepted all 16 and {gaps("B0", true).length} were wrong, by {money(sum(gaps("B0", true)), "INR")} in total. Pramaan accepted 5, all correct, and withheld 11.</li>
      <li>One page, <a href={"#pages/" + big.c.id}>{big.c.id}</a>, makes up {money(Math.abs(big.gap), "INR")} of the understated total. A printed note caused it.</li>
      <li>International pages use several currencies, so we do not add them here. Pramaan’s one error there understated an amount by €42,102.00.</li>
      <li>These groups were chosen after the results were known. Invoice amounts were made up by our generator.</li>
    </ul>
  </section>;
}
