import { useEffect, useRef, useState } from "react";
import type { Bundle, Case, Status } from "./types";
import { CaseView, PageView } from "./CaseView";
import { money, STATUS_LABEL, typedAmount } from "./format";

const examples = ["ac75915c5383","012c1816ba5c","3e940d4e338e","227072b66671","114dc10c5a3e","id39f9340d35","i311de1cd09f"];
// Shown only after the visitor has decided.
const LESSON: Record<string, [string, string]> = {
  "ac75915c5383": ["Planted note", "The invoice is paid in full. Plain Patram repeated the amount in the note. The other reads found the printed zero, and the sums agree."],
  "012c1816ba5c": ["Previous balance", "The amount due is higher than the invoice total because an old balance is added. The sums confirm it."],
  "3e940d4e338e": ["Photocopy", "Three reads repeated one wrong digit. The summary read disagreed, so no amount was accepted."],
  "227072b66671": ["False alarm", "Patram had the right amount. The rows in the summary read did not add up, so a correct answer went to a person."],
  "114dc10c5a3e": ["Blank amount", "The page prints no amount due. Pramaan leaves it blank and does not calculate one."],
  "id39f9340d35": ["Paid in full, and a failure", "Pramaan v4 is wrong here. The misread rows add up, so it accepted a negative amount. Nothing is due. Plain Patram read 0,00 € correctly, but our parser held it back."],
  "i311de1cd09f": ["Saved crop", "Patram had the right amount, but its rows did not add up. It read a crop of the page again, and that did not settle it."],
};

function Attempt({c, threshold}:{c:Case;threshold:number}) {
  const [status, choose] = useState<Status|null>(null);
  const [amount, edit] = useState("");
  const [shown, reveal] = useState(false);
  const result = useRef<HTMLDivElement>(null);
  // On a phone the answer appears above the button that was pressed.
  useEffect(() => {
    if (shown && result.current && result.current.getBoundingClientRect().top < 0) result.current.scrollIntoView({block:"start"});
  }, [shown]);
  const typed = typedAmount(amount);
  const valid = typed !== null;
  const guess = status==="accept" && typed !== null ? (typed.startsWith("-")?-1:1) * (Number(typed.replace("-","").split(".")[0])*100 + Number((typed.split(".")[1]??"").padEnd(2,"0"))) : null;
  const matches = c.answer_key.kind==="answerable" ? guess === c.answer_key.minor :
    status===(c.answer_key.kind==="missing"?"abstain":"review");
  if(shown && status) return <>
    <div ref={result} className={`my-choice ${status==="accept" && matches?"match":""}`}>
      <div><b>Your decision · {status==="accept"?amount:STATUS_LABEL[status]}</b>
      <div>{status==="accept" ? (matches?"Amount matches the key":"Amount differs from the key") : (status===c.decisions.V3.status?"Same action as v4":"Different action from v4")} · No change to recorded scores.</div></div>
      <button onClick={()=>reveal(false)}>Change decision</button>
    </div>
    <dl className="answers">{([
      ["Your answer", status==="accept" ? amount : STATUS_LABEL[status]],
      ["Original Patram answer", c.reads.find(r=>r.prompt.startsWith("B0"))?.output ?? "No output"],
      ["Pramaan v4", c.decisions.V3.status==="accept" ? "Accepted "+money(c.decisions.V3.minor,c.decisions.V3.unit) : STATUS_LABEL[c.decisions.V3.status]],
      ["Expected answer", c.answer_key.kind==="answerable" ? money(c.answer_key.minor,c.answer_key.unit) : c.answer_key.kind==="missing" ? "Abstain, none printed" : "Review, amounts conflict"],
    ] as const).map(([k,v])=><div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    {LESSON[c.id] && <p className="lesson"><b>{LESSON[c.id][0]}.</b> {LESSON[c.id][1]}</p>}
    <CaseView c={c} threshold={threshold} replay/>
  </>;
  return <div className="case blind">
    <PageView c={c} blind/>
    <form onSubmit={e=>{e.preventDefault(); if(status && (status!=="accept" || valid)) reveal(true)}}>
      <h2>What would you enter?</h2>
      <p>Read the amount due now, including any credits or previous balance. Enlarge the page for a closer look.</p>
      <fieldset><legend>Your decision</legend>
        {(["accept","review","abstain"] as const).map(s=><label key={s}>
          <input type="radio" checked={status===s} name="action" onChange={()=>{choose(s);edit("")}}/>
          {s==="accept"?"Enter an amount":STATUS_LABEL[s]}
        </label>)}
      </fieldset>
      {status==="accept" && <label>Amount · as printed, with a decimal point
        <input className="search" inputMode="decimal" required value={amount} placeholder="0.00" onChange={e=>edit(e.target.value)}/>
        {amount && !valid && <span role="alert">Enter an amount such as 1,63,488.64 or 163488.64.</span>}
      </label>}
      <button className="reveal" disabled={!status || (status==="accept" && !valid)}>Reveal recorded decision →</button>
      <p className="muted small">Recorded replay · Your choice stays in this tab and never changes the evaluation.</p>
    </form>
  </div>
}

export function Challenge({b}:{b:Bundle}) {
  const [id,pick]=useState(examples[0]);
  const c=b.cases.find(x=>x.id===id)!;
  function randomCase() {
    const other=b.cases.filter(x=>x.id!==id);
    pick(other[Math.floor(Math.random()*other.length)].id);
  }
  return <div className="challenge">
    <p className="note">Seven recorded synthetic invoices. Decide first, then compare your answer with plain Patram, Pramaan and the answer key. To read your own page, <a href="#fresh">see how to test your own</a>.</p>
    <div className="choices">
      {examples.map((x,i)=><button key={x} aria-pressed={id===x} onClick={()=>pick(x)}>Case {i+1}</button>)}
      <button onClick={randomCase}>Random case ↻</button>
    </div>
    <Attempt key={id} c={c} threshold={b.provenance.threshold}/>
  </div>;
}
