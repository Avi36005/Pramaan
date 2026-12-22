import { Candidate } from "./Candidate";
import { Pressure } from "./Pressure";
import { useEffect, useState } from "react";
import type { Bundle } from "./types";
import { money } from "./format";
import "./landing.css";

export function Brand() {
  return <a href="#home" className="brand"><svg width="34" height="36" viewBox="0 0 34 36" aria-hidden="true">
    <path d="M2 8 17 0l15 8-15 8z" fill="#3057ec"/><path d="m2 12 15 8 15-8v6l-15 8L2 18z" fill="#7199ff"/>
    <path d="m2 22 15 8 15-8v6l-15 8-15-8z" fill="#17276e"/></svg>Pramaan</a>;
}

export function Landing({ b }: { b: Bundle }) {
  const [international, switchSet] = useState(false);
  const matrix = international ? "intl_fresh_matrix" : "stress_fresh_matrix";
  const [active, setActive] = useState(1);
  const [playing, play] = useState(false);
  function select(stage: number) {
    play(false);
    setActive(stage);
  }
  useEffect(() => {
    if (!playing) return;
    const timer = window.setTimeout(() => {
      if (active === 2) select(3);
      else setActive(active + 1);
    }, 5000);
    return () => window.clearTimeout(timer);
  }, [active, playing]);
  const [angle, rotate] = useState(-32);
  const c = b.cases.find(x => x.id === b.featured.caught)!;
  const original = c.reads.find(r => r.prompt.startsWith("B0"))?.output;
  const steps = [
    ["Page pixels", "Render the invoice", "This synthetic photocopy enters as pixels. The model sees no answer key or embedded PDF text."],
    ["Patram 1.5", "Read the amount", "Patram answered “" + original + "”. Its structured read and audit repeated the same digit error."],
    ["Arithmetic", "Check the evidence", "The summary read returned " + money(c.arithmetic.A2?.printed_payable, "INR") + ". It disagreed with the first answer and misclassified a previous balance."],
    ["Decision", "Send for review", "The conflict blocks acceptance before the risk threshold. A reviewer gets both candidates. No amount is published."],
  ];
  return <div className="home">
    <header className="mast"><Brand/><nav><a href="#results">Evaluation</a><a href="#stories">Failures</a><a href="#reproduce">Reproduce</a></nav>
      <a className="enter" href="#pages">Open workspace <span>↗</span></a></header>
    <main>
      <section className="intro">
        <div className="pitch">
          <div className="eyebrow"><i/>Patram Innovision &nbsp; / &nbsp; Track 03</div>
          <h1>What’s<br/><em>actually</em> due?</h1>
          <p>Pramaan checks the amount payable on an invoice. Patram 1.5 reads the page, then arithmetic and a review policy decide whether to trust the answer.</p>
          <div className="actions"><a className="primary" href="#challenge">Try an invoice <span>→</span></a><a href="#results">See results</a></div>
          <small>Recorded inference &nbsp;·&nbsp; Synthetic invoices &nbsp;·&nbsp; Frozen v4</small>
        </div>
        <div className="assembly">
          <div className="model" aria-hidden="true">
            <div className="layers" style={{transform:"rotateX(56deg) rotateZ("+angle+"deg)"}}>
              {[3,2,1,0].map(i=><div key={i} className={"slab layer"+i+(i===active?" lit":"")}>
                {i===0 && <><img alt="" src={c.image}/><div className="laser"/></>}
                {i===1 && <><div className="circuits"/><div className="chip"><span>Patram</span><small>1.5 &nbsp; / &nbsp; 7B</small></div></>}
                {i===2 && <div className="equations">{["Σ","−","+","="].map(x=><b key={x}>{x}</b>)}</div>}
                {i===3 && <div className="routes"><b>Accept</b><b>Review</b><b>Abstain</b></div>}
              </div>)}
            </div>
          </div>
          <div className="callouts">{steps.map(([label], i)=><button key={i} aria-pressed={active===i} onClick={()=>select(i)}><span>0{i+1}</span>{label}</button>)}</div>
          <button className="tour" onClick={() => {
            if (!playing) setActive(0);
            play(!playing);
          }}>{playing ? "Ⅱ Stop replay" : "▶ Play walkthrough"}</button>
          <label className="orbit">Rotate <input type="range" aria-label="Rotate 3D pipeline" min="-60" max="8" value={angle} onChange={e=>rotate(+e.target.value)}/></label>
        </div>
      </section>
      <section className="walk">
        <div className="caption"><small>Architecture &nbsp; / &nbsp; 0{active+1} of 04</small><h2 key={active}>{steps[active][1]}</h2></div>
        <p aria-live="polite">{steps[active][2]}</p>
        <div><button aria-label="Previous stage" onClick={()=>select((active+3)%4)}>←</button>
        <button aria-label="Next stage" onClick={()=>select((active+1)%4)}>→</button></div>
      </section>
      <section className="findings"><h2>Where the checks helped</h2><p>Each base invoice appears in three variants. The layouts also appeared in earlier tests.</p>
        <aside className="barKey">{["Correct", "Wrong", "Review", "Abstain"].map(label => <span key={label}>{label}</span>)}</aside>
        <div>{b.runs.filter(r=>r.kind==="headline").map(r=><a href="#results" key={r.name}>
          <strong>{r.N} {r.name.startsWith("intl")?"international":"Indian stress"} pages ↗</strong>
          <b>{r.variants.B0.wrong_accepted} → {r.variants.V3.wrong_accepted}</b>
          wrong accepts, plain Patram to v4
          <hr/>
          {["B0", "V3"].map(key => {
            const v = r.variants[key];
            const share = (n: number) => 100 * n / r.N;
            return <section className="outcomes" key={key}>
              <strong>{key === "B0" ? "Direct Patram" : "Pramaan v4"}</strong>
              <span className="distribution" aria-hidden="true">
                {[v.accepted - v.wrong_accepted, v.wrong_accepted, v.review, v.abstain].map((n,i) =>
                  <i key={i} style={{width:share(n)+"%"}}/>)}
              </span>
              {v.accepted ? (100 * (1 - v.wrong_accepted / v.accepted)).toFixed(2)+"%" : "—"} accepted accuracy · {share(v.accepted).toFixed(1)}% coverage
              <br/>{(1000 * v.wrong_accepted / r.N).toFixed(1)} silent errors per 1,000 pages
              <br/>{v.review} reviews · {v.abstain} abstentions
            </section>
          })}
          <hr/>v4 · {r.variants.V3.accepted} accepted · {r.variants.V3.review} for review · {r.variants.V3.abstain} abstained
        </a>)}</div>
      </section>
      <Pressure b={b}/>
      <Candidate/>
      <section className="evidenceLab">
        <article>
          <h2>What does automation cost?</h2>
          <p>Each point is a recorded method. Hover or tap for model time and review counts. Select a legend item to hide a method.</p>
          <strong>● Indian stress &nbsp; ◆ International</strong>
          <iframe loading="lazy" sandbox="allow-scripts" title="Coverage versus silent errors for five methods"
            srcDoc={b.charts?.risk} src={b.charts?.risk ? undefined : "figures/risk.html"}/>
        </article>
        <article>
          <h2>Where did the errors go?</h2>
          <p>Follow the same pages from v3 rows to v4 columns. Each cell counts pages.</p>
          <div>{["Indian stress","International"].map((s,i)=>
            <button key={s} aria-pressed={international===!!i} onClick={()=>switchSet(!!i)}>{s}</button>)}</div>
          <img key={matrix} src={b.charts?.[matrix] ?? "figures/"+matrix+".svg"} alt={"Page transitions for "+(international?"international":"Indian stress")+" invoices"}/>
          <p aria-live="polite">{international ? "The paid-in-full error remained. One review became a correct answer." :
            "All six wrong answers moved to review. So did 13 correct answers."}</p>
        </article>
      </section>
    </main>
    <footer>Pramaan &nbsp; / &nbsp; BharatGen Patram Innovision Hackathon &nbsp; · &nbsp; Track 3, Zero silent errors</footer>
  </div>
}
