import { useEffect, useState } from "react";
import { money, STATUS_LABEL } from "./format";
import type { Dec } from "./types";
type Decision = Dec & { evidence: { label: string; raw: string | null }[] };
type Live = { id:string; state:string; variants:Record<string,Decision> };

async function request(path: string, options?: RequestInit) {
  const res = await fetch("/api/" + path, options);
  if (!res.ok || !res.headers.get("content-type")?.includes("application/json")) {
    throw Error("Reader request failed (" + res.status + "). Check the local server and file format.");
  }
  return res.json();
}

export function Fresh({ bHash }: {bHash:string}) {
  const [info, setInfo] = useState("Connecting to the local reader…");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Live>();
  useEffect(()=>{
    if(!["127.0.0.1","localhost","[::1]"].includes(location.hostname)) {
      setInfo("Fresh uploads are available only on a local server."); return;
    }
    request("health").then(h=>{
      const ok = h.reader_available && h.reader === "patram-cuda" && !h.test_fixture && h.policy?.endsWith(bHash.slice(0,12));
      setReady(!!ok);
      setInfo(ok ? "Local CUDA reader detected. Weights load on first use." : "Reader unavailable. Check CUDA and the v4 policy. " + h.reader_status);
    }).catch(()=>setInfo("Recorded dashboard only. The local reader is disconnected."));
  },[bHash]);
  async function upload(file: File) {
    setBusy(true); setResult(undefined); setInfo("Reading locally with Patram 1.5…");
    try {
      const data = new FormData(); data.append("file",file);
      const job = await request("upload", {method:"POST",body:data});
      if(!["new","cached"].includes(job.state)) throw Error("No decision was produced.");
      const {variants} = await request("decision/" + job.id);
      setResult({...job,variants});
      setInfo(job.state === "cached" ? "Previously computed local result" : "Fresh local run completed");
    } catch(e) { setInfo(String(e)); } finally {setBusy(false);}
  }
  return <section className="block prose"><h2>Local document reader</h2>
    <p>Use synthetic invoices only. A local server stores page pixels and decisions in SQLite. Each document is separate from the recorded evaluation.</p>
    <p role="status">{info}</p>
    {!ready && <pre className="cmd">python scripts/serve_dashboard.py{"\n"}http://127.0.0.1:8765</pre>}
    <label>Single-page PDF, JPEG or PNG · 25 MB maximum<br/>
      <input type="file" accept=".pdf,.jpg,.jpeg,.png" disabled={!ready || busy} onChange={e=>{
        const file=e.target.files?.[0]; if(file) void upload(file); e.target.value="";
      }}/></label>
    {result && <div className="case"><img style={{width:"100%"}} src={"/api/page/"+result.id+".png"} alt="Local synthetic invoice"/>
      <section>{["B0","V3"].map(k=>{
        const d=result.variants[k];
        return <div key={k}><h3>{k==="B0"?"Plain Patram":"Verified decision"}</h3>
        <p>{STATUS_LABEL[d.status]} · {money(d.minor,d.unit)}</p>
        <pre>{d.reason_codes.join("\n")}</pre>
        {d.evidence.map((r,i)=><p key={i}>{r.label} {r.raw}</p>)}</div>
      })}</section></div>}
  </section>;
}
