import { useEffect, useState } from "react";
import { money, reason, STATUS_LABEL } from "./format";
import type { Dec } from "./types";
type Decision = Dec & { evidence: { label: string; raw: string | null }[] };
type Live = { id:string; state:string; variants:Record<string,Decision> };

async function request(path: string, options?: RequestInit) {
  const res = await fetch("/api/" + path, options);
  const body = res.headers.get("content-type")?.includes("application/json") ? await res.json() : null;
  if (!res.ok || !body) {
    if (typeof body?.detail === "string") {
      const why = body.detail.replace("rejected: ", "").replace("CORRUPT_IMAGE", "it is not a readable PDF or image")
        .replace("CORRUPT_PDF", "the PDF is damaged").replace("EMPTY_FILE", "it is empty").replace("BYTE_CAP", "it is larger than 25 MB")
        .replace("PIXEL_CAP", "the image has too many pixels").replace("ENCRYPTED_PDF", "the PDF has a password");
      throw Error("This file was not read: " + why + ".");
    }
    throw Error("The reader failed on this page (" + (body?.error ?? res.status) + "). No decision was made.");
  }
  return body;
}

const local = ["127.0.0.1","localhost","[::1]"].includes(location.hostname);

export function Fresh({ bHash }: {bHash:string}) {
  const [info, setInfo] = useState("Connecting to the local reader…");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Live>();
  useEffect(()=>{
    if(!local) {
      setInfo("This site shows recorded results only and cannot read an upload. The same page accepts files when you serve it yourself:"); return;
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
    } catch(e) { setInfo(e instanceof Error ? e.message : String(e)); } finally {setBusy(false);}
  }
  return <section className="block prose"><h2>Test your own invoice</h2>
    <p>Patram 1.5 needs a GPU, so this happens outside the public site. Use invented or public documents. There are two ways:</p>
    <div className="routes-own">
      <div><h3>In a browser, with Colab</h3><p>Open the notebook, choose an L4 or A100 GPU, choose Run all and upload pages. You get the amount payable and 20 more fields with reasons. Cancel the upload to read our sample pages. You need a Hugging Face token with access to Patram 1.5. We ran every step on a Colab L4 on 23 December 2026, with made-up invoices.</p>
        <a href="https://colab.research.google.com/github/Avi36005/Pramaan/blob/main/notebooks/try_your_invoice.ipynb">Open the notebook ↗</a></div>
      <div><h3>On a machine with a 24 GB NVIDIA GPU</h3><p>Install the project, put PDFs or images in a folder and run:</p>
        <pre className="cmd">python scripts/try_it.py path/to/pages</pre></div>
    </div>
    <p><a href="https://github.com/Avi36005/Pramaan#try-your-own-invoice">Full steps and what we tested ↗</a></p>
    <h3>Upload page on your own GPU machine</h3>
    <p role="status">{info}</p>
    {!ready && <pre className="cmd">python scripts/serve_dashboard.py{"\n"}http://127.0.0.1:8765</pre>}
    {local && <label>Single-page PDF, JPEG, PNG, HEIC, WebP or TIFF · 25 MB maximum<br/>
      <input type="file" accept=".pdf,.jpg,.jpeg,.png,.webp,.tif,.tiff,.heic,.heif" disabled={!ready || busy} onChange={e=>{
        const file=e.target.files?.[0]; if(file) void upload(file); e.target.value="";
      }}/></label>}
    {result && <div className="case"><img style={{width:"100%"}} src={"/api/page/"+result.id+".png"} alt="Local synthetic invoice"/>
      <section>{["B0","V3"].map(k=>{
        const d=result.variants[k];
        return <div key={k}><h3>{k==="B0"?"Plain Patram":"Verified decision"}</h3>
        <p><b>{STATUS_LABEL[d.status]} · {d.status==="accept" ? money(d.minor,d.unit) : "no amount published"}</b></p>
        <ul className="reasons">{d.reason_codes.map(r=><li key={r}><span className="code">{r}</span><span>{reason(r)}</span></li>)}</ul>
        {d.evidence.map((r,i)=><p key={i}>{r.label} {r.raw}</p>)}</div>
      })}</section></div>}
  </section>;
}
