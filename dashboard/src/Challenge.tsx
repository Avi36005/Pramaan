import { useState } from "react";
import type { Bundle, Case, Status } from "./types";
import { CaseView, PageView } from "./CaseView";
import { STATUS_LABEL, typedAmount } from "./format";

const examples = ["ac75915c5383","012c1816ba5c","3e940d4e338e","227072b66671","114dc10c5a3e","id39f9340d35","i311de1cd09f"];

function Attempt({c, threshold}:{c:Case;threshold:number}) {
  const [status, choose] = useState<Status|null>(null);
  const [amount, edit] = useState("");
  const [shown, reveal] = useState(false);
  const typed = typedAmount(amount);
  const valid = typed !== null;
  const guess = status==="accept" && typed !== null ? (typed.startsWith("-")?-1:1) * (Number(typed.replace("-","").split(".")[0])*100 + Number((typed.split(".")[1]??"").padEnd(2,"0"))) : null;
  const matches = c.answer_key.kind==="answerable" ? guess === c.answer_key.minor :
    status===(c.answer_key.kind==="missing"?"abstain":"review");
  if(shown && status) return <>
    <div className={`my-choice ${status==="accept" && matches?"match":""}`}>
      <div><b>Your decision · {status==="accept"?amount:STATUS_LABEL[status]}</b>
      <div>{status==="accept" ? (matches?"Amount matches the key":"Amount differs from the key") : (status===c.decisions.V3.status?"Same action as v4":"Different action from v4")} · No change to recorded scores.</div></div>
      <button onClick={()=>reveal(false)}>Change decision</button>
    </div>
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
    <div className="choices">
      {examples.map((x,i)=><button key={x} aria-pressed={id===x} onClick={()=>pick(x)}>Case {i+1}</button>)}
      <button onClick={randomCase}>Random case ↻</button>
    </div>
    <Attempt key={id} c={c} threshold={b.provenance.threshold}/>
  </div>;
}
