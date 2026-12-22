import { useState } from "react";
import study from "./v5.json";
import { money, pct } from "./format";
import { useReveal } from "./motion";

export function Candidate() {
  const section = useReveal();
  const [intl, setIntl] = useState(false);
  const [index, setIndex] = useState(0);
  const data = intl ? study.intl_fresh : study.stress_fresh;
  const {v4,v5,changes} = data;
  const current = changes[index];
  return <section className="candidate" ref={section}>
    <small>V5 CANDIDATE · EXPLORATORY REPLAY</small>
    <h2>Which decisions changed?</h2>
    <p>Both policies use the same recorded reads. These pages were examined during development. The workspace still shows frozen v4.</p>
    <div className="switchSet">{["Indian stress","International"].map((name,i)=>
      <button key={name} aria-pressed={intl===!!i} onClick={()=>{setIntl(!!i);setIndex(0)}}>{name}</button>)}</div>
    <div className="candidate-grid">
      <div>
        <table><thead><tr><th>All {v5.N} pages</th><th>v4</th><th>v5</th></tr></thead>
        <tbody>{[
          ["Coverage",pct(v4.coverage,2),pct(v5.coverage,2)],
          ["Correct accepts",v4.A-v4.W,v5.A-v5.W],
          ["Wrong accepts",v4.W,v5.W],
          ["Reviews",v4.R,v5.R],
          ["Abstentions",v4.U,v5.U],
          ["Currency match on accepts",pct(v4.unit_valid_rate),pct(v5.unit_valid_rate)]
        ].map(([name,a,b])=><tr key={name}><th>{name}</th><td><span className="swap" key={a}>{a}</span></td><td><span className="swap" key={b}>{b}</span></td></tr>)}</tbody></table>
        <p>v5 answered {v5.A-v5.W} of {v5.by_kind.answerable.n} answerable pages correctly ({pct(v5.answerable_correct)}). Amount scoring checks minor units. Currency is measured separately.</p>
      </div>
      <article>
        <strong>{data.transitions["review->accept"]} reviews became correct answers across {data.recoveredSources} invoices.</strong>
        <label>Inspect a changed page
          <select value={index} onChange={e=>setIndex(Number(e.target.value))}>
            {changes.map((c,i)=><option key={c.id} value={i}>{c.id} · {c.status==="accept" ? "Review → Accept" : "Wrong → Review"}</option>)}
          </select>
        </label>
        <div aria-live="polite"><b className="swap" key={current.id}>{current.status==="accept"?money(current.minor,current.unit):"Review"}</b>
          <p>{current.reason==="PRIOR_LABEL_AGREEMENT" ? "The audit read includes a prior balance and one payable. The direct and structured reads agree. This checks labels, without a full arithmetic proof." :
            current.reason==="NEGATIVE_PAYABLE_CHECK" ? "A negative amount triggered review. The invoice was paid in full. No replacement amount was inferred." :
            "The total plus the prior balance, less any deposit, matches the printed amount exactly."}</p></div>
        <a href={"#pages/"+current.id}>Inspect original evidence ↗</a>
      </article>
    </div>
  </section>
}
