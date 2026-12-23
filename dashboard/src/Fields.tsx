import { useState } from "react";
import data from "./fields20.json";
import { pct } from "./format";
import "./fields.css";

type Row = { field: string; printed: string | null; plain: string | null; plain_wrong: boolean; status: "accept" | "review" | "abstain"; value: string | null; wrong: boolean; reasons: string[] };
type Sum = { pages: number; accepted: number; wrong: number; review: number; abstain: number; accuracy: number | null; interval: number[] | null };
const repo = "https://github.com/Avi36005/Pramaan/blob/main/";
const NAME: Record<string, string> = { supplier_gstin: "Supplier GSTIN", buyer_gstin: "Buyer GSTIN", po_number: "PO number", cgst: "CGST", sgst: "SGST", igst: "IGST", bank_ifsc: "Bank IFSC" };
const label = (k: string) => NAME[k] ?? (k[0].toUpperCase() + k.slice(1)).replaceAll("_", " ");
const WHY: Record<string, string> = {
  READS_DIFFER: "Patram’s reads differ", NO_SECOND_READ: "Seen in one read only", SEEN_IN_ONLY_ONE_VIEW: "Seen only in an enlarged part", UNREADABLE_VALUE: "Not readable", NOT_FOUND: "Not printed",
  GSTIN_CHECK_DIGIT: "GSTIN check digit", SAME_GSTIN_TWICE: "Same GSTIN for both parties", IFSC_FORMAT: "Not a valid IFSC format", NOT_A_STATE: "Not an Indian state", MATCHES_BUYER_GSTIN: "Matches the buyer’s GSTIN",
  DUE_BEFORE_INVOICE: "Due before the invoice date", SAME_NUMBER_TWICE: "Same number used twice", CGST_SGST_DIFFER: "CGST and SGST differ", BOTH_TAX_TYPES: "CGST and IGST both charged",
  TAX_ADDS_UP: "Tax adds up", TAX_DOES_NOT_ADD_UP: "Tax does not add up", WORDS_MATCH_FIGURES: "Words match figures", WORDS_DIFFER_FROM_FIGURES: "Words and figures differ",
  BALANCE_ADDS_UP: "Balance adds up", BALANCE_DOES_NOT_ADD_UP: "Balance does not add up", CORRECT_IN_ZOOMED_READ: "taken from the enlarged read",
};
const why = (r: Row) => r.reasons.map(x => x === "GSTIN_CHECK_DIGIT" ? "GSTIN check digit " + (r.status === "accept" ? "passes" : "fails") : WHY[x] ?? x.replace(/^(\d)_READS_AGREE$/, "$1 reads agree")).join(", ");

export function Fields() {
  const [at, open] = useState(0), [all, showAll] = useState(false);
  const page = data.pages[at], plain = data.score["Plain Patram"], ours = data.score["Pramaan Fields"], real = data.indian as unknown as Record<string, Sum> | null;
  const matters = (r: Row) => r.plain_wrong || r.wrong || r.status === "review";
  const rows = (page.rows as Row[]).filter(r => all || matters(r));
  return <div className="fields20">
    <section className="block">
      <h2>Not only the amount. Twenty fields.</h2>
      <p>Names, GSTINs, dates, tax, totals and bank code. Patram 1.5 reads the page three times. Plain code checks what the invoice itself can prove.</p>
      <div className="table-area" tabIndex={0} role="region" aria-label="20-field result"><table>
        <thead><tr><th>200 unseen synthetic invoices</th><th>Plain Patram</th><th>Pramaan</th></tr></thead>
        <tbody>
          <tr className="main"><th scope="row">Wrong values accepted</th><td className="bad">{plain.wrong_accepts}</td><td>{ours.wrong_accepts}</td></tr>
          <tr><th scope="row">Values accepted</th><td>{plain.accepted.toLocaleString("en-IN")}</td><td>{ours.accepted.toLocaleString("en-IN")}</td></tr>
          <tr><th scope="row">Accepted values that were right</th><td>{pct(plain.accuracy_accepted, 2)}</td><td>{pct(ours.accuracy_accepted, 2)}</td></tr>
          <tr><th scope="row">Printed values accepted without a person</th><td>{pct(plain.accepted_share_of_printed)}</td><td>{pct(ours.accepted_share_of_printed)}</td></tr>
        </tbody></table></div>
      <p className="muted small">Rules were locked before the test was opened, and it was scored once. The test used layouts not seen in practice. This is a second system. The frozen payable-amount policy v4 is unchanged.</p>
    </section>
    <section className="block">
      <h2>Look at recorded decisions</h2>
      <p>Four of the 200 test pages, chosen to show how it works and where it fails.</p>
      <div className="chips" role="group" aria-label="Example pages">{data.pages.map((p, i) => <button key={p.id} aria-pressed={at === i} onClick={() => open(i)}>{p.name}</button>)}</div>
      <p aria-live="polite">{page.about}</p>
      <div className="fieldCase">
        <div className="sheet"><img key={page.id} src={page.image} width={page.size[0]} height={page.size[1]} alt={`Synthetic test invoice ${page.id}, ${page.damage}`}/></div>
        <div>
          <label className="toggle"><input type="checkbox" checked={all} onChange={e => showAll(e.target.checked)}/> Show all 20 fields</label>
          <div className="table-area" tabIndex={0} role="region" aria-label="Fields on this page"><table>
            <thead><tr><th>Field</th><th>Printed</th><th>Plain Patram</th><th>Pramaan</th></tr></thead>
            <tbody>{rows.map(r => <tr key={r.field}>
              <th scope="row">{label(r.field)}</th><td>{r.printed ?? "—"}</td>
              <td className={r.plain_wrong ? "bad" : ""}>{r.plain ?? "—"}{r.plain_wrong && <small>Wrong</small>}</td>
              <td className={r.wrong ? "bad" : r.status}>{r.status === "accept" ? r.value : r.status === "review" ? "Send for review" : "No answer"}<small>{r.wrong ? "Wrong. " : ""}{why(r)}</small></td></tr>)}</tbody></table></div>
        </div>
      </div>
    </section>
    {real && <section className="block">
      <h2>Real Indian invoice photos</h2>
      <p>{real["plain Patram|all"].pages} test photos of grocery invoices and pharmacy bills, amount payable only. {real["five readings|all"] ? "The five-reading rule accepts an amount when at least three readings agree and the amount in words does not disagree." : "v4 accepts too few real photos. A new rule that compares five readings is being tested on these photos."}</p>
      <div className="table-area" tabIndex={0} role="region" aria-label="Real photo result"><table>
        <thead><tr><th>System</th><th>Accepted</th><th>Wrong</th><th>Right when accepted</th><th>95% interval</th><th>Review</th><th>No answer</th></tr></thead>
        <tbody>{([["plain Patram", "Plain Patram"], ["Pramaan v4", "Pramaan v4"], ["five readings", "Pramaan, five readings"]] as const).filter(([k]) => real[k + "|all"]).map(([k, n]) => { const s = real[k + "|all"]; return <tr key={k} className={k === "five readings" ? "main" : undefined}>
          <th scope="row">{n}</th><td>{s.accepted}</td><td>{s.wrong}</td><td>{s.accuracy?.toFixed(1)}%</td><td>{s.interval?.map(x => x.toFixed(1) + "%").join(" to ")}</td><td>{s.review}</td><td>{s.abstain}</td></tr>; })}</tbody></table></div>
      <p className="muted small">The answers were made by Claude before any reading. The project owner checked 78 of all 303, including 58 with the answers hidden: 55 matched. Scored with those answers instead, five readings still has 1 wrong of 162.{real["five readings|all"] && " We chose the five-reading rule on 94 other photos, after seeing v4’s totals here but no single page."}</p>
      <p><a href={repo + "docs/results/INDIAN_INVOICES.md"}>Method, limits and data sources ↗</a></p>
    </section>}
    <section className="block">
      <h2>Every field</h2>
      <div className="table-area" tabIndex={0} role="region" aria-label="Result by field"><table>
        <thead><tr><th>Field</th><th>Printed</th><th>Plain Patram, wrong</th><th>Pramaan, accepted</th><th>Pramaan, wrong</th></tr></thead>
        <tbody>{data.by_field.map(f => <tr key={f.field}><th scope="row">{label(f.field)}</th><td>{f.printed}</td><td className={f.plain_wrong ? "bad" : ""}>{f.plain_wrong}</td><td>{f.accepted}</td><td className={f.wrong ? "bad" : ""}>{f.wrong}</td></tr>)}</tbody></table></div>
      <p><a href={repo + "docs/results/FIELDS20.md"}>Method, limits and how to check it ↗</a></p>
    </section>
  </div>;
}
