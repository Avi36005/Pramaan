import { useState } from "react";
import type { Bundle } from "./types";
import { pct } from "./format";
import { usePlay } from "./CaseView";

export function Curve({b}:{b:Bundle}) {
  const [threshold,setThreshold]=useState(b.provenance.threshold);
  const [chart,play]=usePlay<SVGSVGElement>();
  const sets=["stress_fresh","intl_fresh"].map(name=>{
    const cases=b.cases.filter(x=>x.set===name);
    const eligible=cases.filter(x=>x.decisions.V2.status==="accept");
    const points=Array.from({length:21},(_,i)=>{
      const accepted=eligible.filter(x=>(x.decisions.V3.risk??Infinity)<=i/20);
      const wrong=accepted.filter(x=>x.answer_key.kind!=="answerable" || x.answer_key.minor!==x.decisions.V2.minor);
      return {coverage:accepted.length/cases.length,risk:wrong.length/accepted.length,n:accepted.length,w:wrong.length};
    });
    const times=cases.flatMap(x=>x.reads.map(r=>r.elapsed_s)).filter((n):n is number=>n!=null).sort((a,b)=>a-b);
    const median=(times[Math.floor((times.length-1)/2)]+times[Math.floor(times.length/2)])/2;
    return {name:name==="intl_fresh"?"International":"Stress",points,median,calls:times.length};
  });
  const px=(v:number)=>44+v*366, py=(r:number)=>144-r*11000;
  return <div className="analysis"><section>
    <h3>Risk vs. coverage</h3>
    <svg ref={chart} className={play} viewBox="0 0 440 182" role="img" aria-label="Wrong share among accepted values by coverage. Numerical values below.">
      {[0,.005,.01].map(z=><g key={z}><text x="0" y={py(z)+4}>{pct(z)}</text><path d={"M44 "+py(z)+"h366"} stroke="#dee5f0"/></g>)}
      {[0,.25,.5,.75,1].map(z=><text key={z} x={px(z)} y="166" textAnchor="middle">{pct(z,0)}</text>)}
      {sets.map(({name,points},i)=>{
        const p=points[Math.round(threshold*20)],col=i?"#008074":"#3057ea";
        return <g key={name}><polyline pathLength={1} fill="none" stroke={col} strokeWidth="2.5" points={points.map(t=>px(t.coverage)+","+py(t.risk)).join(" ")}/>
          {points.map((t,j)=><circle key={j} cx={px(t.coverage)} cy={py(t.risk)} r={3} fill={col}><title>{name} · {pct(t.coverage)} coverage · {pct(t.risk)} risk</title></circle>)}
          <circle className="marker" style={{transform:`translate(${px(p.coverage)}px,${py(p.risk)}px)`}} r={6} fill={col} stroke="white" strokeWidth={2}/></g>;
      })}
    </svg>
    <label>Risk threshold <b>{threshold.toFixed(2)}</b>
      <input aria-label="Risk threshold" type="range" min="0" max="1" step=".05" value={threshold} onChange={e=>setThreshold(+e.target.value)}/></label>
    <button className="link" onClick={()=>setThreshold(b.provenance.threshold)}>Reset to frozen {b.provenance.threshold}</button>
  </section><section>
    <h3>Headline sets · exploratory sweep</h3>
    <p className="small muted">Only V2 accepts qualify. Moving the threshold changes this simulation. The frozen results below stay fixed.</p>
    <div aria-live="polite">{sets.map(({name,points,median,calls},i)=>{
      const p=points[Math.round(threshold*20)];
      return <div className="reading" key={name}><strong style={{color:i?"#007267":"#2548c7"}}>{name}</strong>
        <b>{pct(p.coverage)} coverage · {pct(p.risk,2)} risk</b>
        <span>{p.w} wrong / {p.n} accepted · {calls} timed calls · {median.toFixed(2)} s median</span></div>
    })}</div>
    <p className="small muted">Risk is wrong accepts divided by accepts. Recorded L4 time is per call. Total reported spend across v1–v4 was ${b.provenance.spend_usd_total.toFixed(2)}.</p>
  </section></div>
}
