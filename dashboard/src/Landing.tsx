import { Candidate } from "./Candidate";
import { Pressure } from "./Pressure";
import { PhotocopySlider } from "./Evidence";
import { useEffect, useState } from "react";
import type { Bundle } from "./types";
import { money, pct } from "./format";
import { headline } from "./projection";
import "./landing.css";
import { Stack } from "./Stack";
import fields from "./fields20.json";
const real = fields.indian as unknown as Record<string, { pages: number; accepted: number; wrong: number }>;
import { Count, useReveal } from "./motion";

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
  const c = b.cases.find(x => x.id === b.featured.caught)!;
  const original = c.reads.find(r => r.prompt.startsWith("B0"))?.output;
  const plain = headline(b, "B0"), ours = headline(b, "V3");
  const findings = useReveal(), lab = useReveal();
  const steps = [
    ["Page pixels", "Render the invoice", "This synthetic photocopy enters as pixels. The model sees no answer key or embedded PDF text."],
    ["Patram 1.5", "Read the amount", "Patram answered “" + original + "”. Its structured read and audit repeated the same digit error."],
    ["Arithmetic", "Check the evidence", "The summary read returned " + money(c.arithmetic.A2?.printed_payable, "INR") + ". It disagreed with the first answer and misclassified a previous balance."],
    ["Decision", "Send for review", "The conflict blocks acceptance before the risk threshold. A reviewer gets both candidates. No amount is published."],
  ];
  return <div className="home">
    <header className="mast"><Brand/><nav><a href="#challenge">Challenge</a><a href="#results">Evaluation</a><a href="#fields">20 fields</a><a href="#stories">Failures</a><a href="#impact">Impact</a><a href="#reproduce">Reproduce</a></nav>
      <a className="enter" href="#pages">Open workspace <span>↗</span></a></header>
    <main>
      <section className="intro">
        <div className="pitch">
          <div className="eyebrow"><i/>Team Kryptonite &nbsp; / &nbsp; Track 3</div>
          <h1>Three reads agreed. All three were <em>wrong.<svg className="swash" viewBox="0 0 300 12" preserveAspectRatio="none" aria-hidden="true"><path pathLength="1" d="M3 8C70 2 190 1 297 6"/></svg></em></h1>
          <p className="tagline">Don’t trust the amount. Make the invoice prove it.</p>
          <p>On one photocopied test invoice, Patram 1.5 read ₹6,84,471 as ₹8,84,471 three times. That is <b>₹2,00,000 too high</b>. Pramaan ran one more check, found the conflict and sent it to a person.</p>
          <small className="proofHead">{plain.pages} recorded synthetic pages &nbsp;·&nbsp; Plain Patram → Pramaan v4</small>
          <dl className="proof">
            <div><dt>Wrong amounts accepted</dt><dd>{plain.wrong} <i>→</i> {ours.wrong}</dd><dd>of {plain.accepted} and {ours.accepted} accepted</dd></div>
            <div><dt>Accepted without a person</dt><dd>{pct(plain.accepted / plain.pages)} <i>→</i> {pct(ours.accepted / ours.pages)}</dd><dd>the cost of being careful</dd></div>
          </dl>
          <div className="actions"><a className="primary" href="#challenge">Can you beat the AI? <span>→</span></a><a href="#fresh">Test your own invoice</a></div>
        </div>
        <div className="assembly">
          <Stack image={c.image} active={active} hold={playing}/>
          <div className="callouts">{steps.map(([label], i)=><button key={i} aria-pressed={active===i} onClick={()=>select(i)}><span>0{i+1}</span>{label}</button>)}</div>
          <button className="tour" onClick={() => {
            if (!playing) setActive(0);
            play(!playing);
          }}>{playing ? "Ⅱ Stop replay" : "▶ Play walkthrough"}</button>
        </div>
      </section>
      <section className="walk">
        <div className="caption"><small>Architecture &nbsp; / &nbsp; 0{active+1} of 04</small><h2 key={active}>{steps[active][1]}</h2></div>
        <p aria-live="polite">{steps[active][2]}</p>
        <div><button aria-label="Previous stage" onClick={()=>select((active+3)%4)}>←</button>
        <button aria-label="Next stage" onClick={()=>select((active+1)%4)}>→</button></div>
      </section>
      <section className="findings" ref={findings}><h2>Where the checks helped</h2><p>Each base invoice appears in three variants. The layouts also appeared in earlier tests. We made 82 pages blank or contradictory on purpose, and they cause 52 of plain Patram’s 66 wrong accepts. On the other 398, wrong accepts fell from 14 to 1.</p>
        <aside className="barKey">{["Correct", "Wrong", "Review", "Abstain"].map(label => <span key={label}>{label}</span>)}</aside>
        <div>{b.runs.filter(r=>r.kind==="headline").map(r=><a href="#results" key={r.name}>
          <strong>{r.N} {r.name.startsWith("intl")?"international":"Indian stress"} pages ↗</strong>
          <b><Count to={r.variants.B0.wrong_accepted}/> → {r.variants.V3.wrong_accepted}</b>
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
              {v.accepted - v.wrong_accepted} of {v.accepted} accepted amounts correct · {share(v.accepted).toFixed(1)}% coverage
              <br/>{pct(v.silent_error_rate)} of pages wrong and accepted (95% interval {pct(v.silent_error_ci95[0])}–{pct(v.silent_error_ci95[1])})
              <br/>{v.review} reviews · {v.abstain} abstentions
            </section>
          })}
        </a>)}</div>
        <p><a className="next" href="#impact">Estimate the effect on your team →</a></p>
      </section>
      <PhotocopySlider b={b}/>
      {real["five readings|all"] && <section className="candidate more">
        <h2>{real["five readings|all"].pages} real Indian photos. {real["plain Patram|all"].wrong} wrong amounts became {real["five readings|all"].wrong}.</h2>
        <p>On photographed grocery and pharmacy bills, our five-reading rule accepted {real["five readings|all"].accepted} amounts. Plain Patram accepted {real["plain Patram|all"].accepted}. The rule was locked first and scored once. Our older v4 accepted only {real["Pramaan v4|all"].accepted}, with {real["Pramaan v4|all"].wrong} wrong.</p>
        <p><a className="next" href="#fields">See the full real-photo result →</a></p>
      </section>}
      <section className="candidate more">
        <h2>Now 20 GST fields. {fields.score["Plain Patram"].wrong_accepts} wrong values became {fields.score["Pramaan Fields"].wrong_accepts}.</h2>
        <p>On 200 unseen synthetic invoices, Pramaan checks GSTINs, tax, totals, dates, words and bank codes. It still accepted {pct(fields.score["Pramaan Fields"].accepted_share_of_printed)} of the printed values without a person.</p>
        <p><a className="next" href="#fields">See the decisions, mistakes included →</a></p>
      </section>
      <Pressure b={b}/>
      <Candidate/>
      <section className="evidenceLab" ref={lab}>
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
    <footer>Pramaan by Team Kryptonite &nbsp; / &nbsp; BharatGen Patram Innovision Hackathon &nbsp; · &nbsp; Track 3, Zero silent errors &nbsp; · &nbsp; <a href="https://github.com/Avi36005/Pramaan/blob/main/docs/guides/JUDGES.md">Two-minute guide for judges ↗</a></footer>
  </div>
}
