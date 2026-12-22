import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Arith, Case, Dec } from "./types";
import { money, OUTCOME_LABEL, PROMPT_LABEL, reason, STATUS_LABEL } from "./format";

const SIGN: Record<string, string> = { invoice_total: "", previous_balance: "+", advance: "−", payment: "−", credit: "−" };
const ROLE: Record<string, string> = {
  subtotal: "subtotal", tax: "tax", shipping: "shipping", discount: "discount", invoice_total: "invoice total",
  previous_balance: "previous balance", advance: "advance", payment: "payment", credit: "credit", payable_now: "payable now", other: "other",
};

const shown = new Set<string>();

/** Class that starts an entrance animation when the element is on screen: "play", or "play late" if it was scrolled to.
 *  Without the class everything is simply visible. With a key, it plays once per key and page load. */
export function usePlay<T extends Element>(key?: string) {
  const ref = useRef<T>(null);
  const [cls, setCls] = useState("");
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || (key && shown.has(key))) return;
    const play = (c: string) => { if (key) shown.add(key); setCls(c); };
    const r = el.getBoundingClientRect();
    if (r.width && r.top < innerHeight && r.bottom > 0) return play("play");
    if (!("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { io.disconnect(); play("play late"); } });
    io.observe(el);
    return () => io.disconnect();
  }, [key]);
  return [ref, cls] as const;
}

/** Position in a staggered sequence, read by workspace.css. */
const nth = (i: number) => ({ "--i": i }) as React.CSSProperties;

export function StatusMark({ d }: { d: Dec }) {
  return <span className={`status s-${d.status}`}>{STATUS_LABEL[d.status]}</span>;
}

function Reasons({ codes }: { codes: string[] }) {
  return (
    <ul className="reasons">
      {codes.map((c, i) => (
        <li key={c} style={nth(i)}><span className="code">{c}</span><span>{reason(c)}</span></li>
      ))}
    </ul>
  );
}

function Check({ v }: { v?: string }) {
  if (!v || v === "unknown") return <span className="chk unk">not checkable</span>;
  return <span className={`chk ${v}`}>{v === "pass" ? "adds up" : "does not add up"}</span>;
}

/** Patram's rows laid out as a column sum, with the frozen verifier's verdict on each equation. */
export function Reconciliation({ a, unit, title, note }: { a: Arith; unit: string | null; title: string; note: string }) {
  if (!a) return null;
  if (a.parse_error) return <div className="recon"><h4>{title}</h4><p className="muted">Output rejected by the parser: {a.parse_error}</p></div>;
  const rows = a.rows ?? [];
  const exp = Array.isArray(a.payable_expected) ? a.payable_expected : a.payable_expected !== undefined ? [a.payable_expected] : [];
  const u = rows.find((r) => r.unit)?.unit ?? unit;
  return (
    <div className="recon" style={nth(rows.length)}>
      <div className="recon-head"><h4>{title}</h4><span className="muted small">{note}</span></div>
      <table>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className={`role-${r.role}`} style={nth(i)}>
              <td className="sign">{r.role === "payable_now" ? "=" : SIGN[r.role] ?? ""}</td>
              <td className="lbl">{r.label}<span className="role">{ROLE[r.role] ?? r.role}</span></td>
              <td className="num">{r.raw === null ? <span className="muted">blank</span> : money(r.minor, r.unit ?? u)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <dl className="eq">
        <div><dt>subtotal + taxes + shipping − discount = invoice total</dt><dd><Check v={a.total_check} /></dd></div>
        {a.no_payable_row
          ? <div><dt>No usable payable amount in this read. Only the invoice total can be checked.</dt><dd /></div>
          : <div><dt>invoice total + previous − advance − payment − credit = payable</dt><dd><Check v={a.payable_check} /></dd></div>}
        {exp.length > 0 && a.payable_check === "fail" && (
          <div className="exp"><dt>Expected from these rows</dt><dd>{exp.map((e) => money(e, u)).join(" or ")}, printed {money(a.printed_payable ?? null, u)}</dd></div>
        )}
      </dl>
    </div>
  );
}

export function PageView({c,blind=false}:{c:Case;blind?:boolean}) {
  const [zoom, setZoom] = useState(false);
  useEffect(() => {
    if (!zoom) return;
    const f = (e: KeyboardEvent) => { if (e.key === "Escape") setZoom(false); };
    addEventListener("keydown", f);
    return () => removeEventListener("keydown", f);
  }, [zoom]);
  return (
      <figure className={`page ${zoom ? "zoom" : ""}`}>
        <button className="page-btn" onClick={() => setZoom(!zoom)} aria-label={zoom ? "Shrink page" : "Enlarge page"}>
          <img src={c.original ?? c.image} alt={`Synthetic invoice page ${c.id}`} loading="lazy" width={c.dimensions?.[0]} height={c.dimensions?.[1]} />
        </button>
        <figcaption>
          {blind ? "Synthetic invoice · Click to zoom or shrink" : <>Synthetic invoice <span className="id">{c.id}</span> · {c.set === "stress_fresh" ? "Indian stress set" : `international set, ${c.answer_key.locale}`}
          {" "}· condition: {c.answer_key.corruption.replace("_", " ")}. {zoom ? "Click or press Escape to shrink." : "Click to enlarge."}</>}
        </figcaption>
      </figure>
  );
}

export function CaseView({ c, showKey = true, threshold, replay = false }: { c: Case; showKey?: boolean; threshold: number; replay?: boolean }) {
  const [key, setKey] = useState(showKey);
  const [sums, play] = usePlay<HTMLDivElement>(replay ? undefined : c.id);
  const v4 = c.decisions.V3;
  const unit = v4.unit ?? c.v3code.unit ?? c.answer_key.unit;
  const reads = [...c.reads].sort((x, y) => "B0B1A1A2R1".indexOf(x.prompt.slice(0, 2)) - "B0B1A1A2R1".indexOf(y.prompt.slice(0, 2)));
  return (
    <article className="case">
      <PageView c={c}/>

      <div className="case-body">
        <section className="verdict">
          <div className="verdict-row">
            <div>
              <div className="muted small">Pramaan v4 decision</div>
              <div className="big">{v4.status === "accept" ? money(v4.minor, v4.unit) : "No value published"}</div>
            </div>
            {key && c.outcome==="wrong_accept" ? <span className="status s-wrong">Accepted, wrong</span> : <StatusMark d={v4} />}
          </div>
          {v4.status !== "accept" && v4.candidates?.length > 0 && (
            <p className="small">Candidates shown to the reviewer as evidence: {v4.candidates.map((x) => money(x, unit)).join(", ")}</p>
          )}
          <div className="direct"><span>Original Patram answer</span><strong>{reads.find(r=>r.prompt.startsWith("B0"))?.output ?? "No output"}</strong></div>
          <Reasons codes={v4.reason_codes} />
          <div className="compare">
            <div><span className="muted small">v3 code, same reads</span><b>{c.v3code.status === "accept" ? money(c.v3code.minor, c.v3code.unit) : STATUS_LABEL[c.v3code.status]}</b>
              <span className={`out o-${c.outcome_v3code}`}>{OUTCOME_LABEL[c.outcome_v3code]}</span></div>
            <div><span className="muted small">Plain Patram (B0)</span><b>{c.decisions.B0.status === "accept" ? money(c.decisions.B0.minor, c.decisions.B0.unit) : STATUS_LABEL[c.decisions.B0.status]}</b></div>
            <div><span className="muted small">Risk score / threshold</span><b>{v4.risk ?? "—"} / {threshold}</b></div>
          </div>
        </section>

        <section>
          <h3>Arithmetic, recomputed by the frozen verifier</h3>
          <div className={`recons ${play}`} ref={sums}>
            <Reconciliation a={c.arithmetic.B1} unit={unit} title="Structured read" note="rows Patram listed first" />
            <Reconciliation a={c.arithmetic.A2} unit={unit} title="Summary-block recompute" note="v4's extra read, only when the first was unchecked" />
          </div>
        </section>

        <section>
          <h3>Patram 1.5 outputs, verbatim</h3>
          <ol className="reads">
            {reads.map((r, i) => (
              <li key={i}>
                <div className="read-head">
                  <span>{PROMPT_LABEL[r.prompt.slice(0, 2)] ?? r.prompt}</span>
                  <span className="muted small">{r.prompt}{r.crop ? " · cropped" : ""} · {r.elapsed_s ?? "?"} s · {r.new_tokens ?? "?"} tokens</span>
                </div>
                {r.crop && c.dimensions && <details><summary>Recorded crop · {r.crop.join(", ")} px</summary>
                  <svg width="100%" viewBox={[r.crop[0],r.crop[1],r.crop[2]-r.crop[0],r.crop[3]-r.crop[1]].join(" ")} role="img" aria-label="Source region used for the reread">
                    <image href={c.original ?? c.image} width={c.dimensions[0]} height={c.dimensions[1]} />
                  </svg>
                </details>}
                <pre>{r.error ? `ERROR: ${r.error}` : r.output}</pre>
              </li>
            ))}
          </ol>
        </section>

        <section className="key">
          <button className="link" onClick={() => setKey(!key)} aria-expanded={key}>{key ? "Hide answer key" : "Show answer key"}</button>
          {key && (
            <p>
              Answer key from the generator: <b>{c.answer_key.kind === "answerable" ? money(c.answer_key.minor, c.answer_key.unit) : c.answer_key.kind === "missing" ? "no payable printed (correct action: abstain)" : "conflicting amounts printed (correct action: review)"}</b>
              {" "}· scenario {c.answer_key.scenario.replace("_", " ")}. Outcome: <span className={`out o-${c.outcome}`}>{OUTCOME_LABEL[c.outcome]}</span>
              {c.caught_by_v4 && <span className="out o-caught">Caught by v4</span>}
            </p>
          )}
        </section>
      </div>
    </article>
  );
}
