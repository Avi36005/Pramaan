import { useState } from "react";
import type { Bundle } from "./types";
import { Discrepancies } from "./Evidence";
import { headline, LIMIT, parseInput, project, type Inputs, type Month } from "./projection";

const FIELDS: [keyof Inputs, string, string][] = [
  ["volume", "Invoices a month", "1000"],
  ["manualMinutes", "Minutes to check one by hand", "3"],
  ["reviewMinutes", "Minutes per review", "2"],
  ["hourlyCost", "Employee cost per hour (₹)", "300"],
  ["readCost", "Model cost per page, for one read (₹)", "1"],
  ["errorCost", "Cost to investigate one wrong entry (₹)", "500"],
];
const START = Object.fromEntries(FIELDS.map(([k, , v]) => [k, v])) as Record<keyof Inputs, string>;
const num = (n: number, d = 0) => n.toLocaleString("en-IN", { maximumFractionDigits: d });
const rupees = (n: number) => "₹" + num(n);
const few = (n: number) => n > 0 && n < .1 ? "under 0.1" : num(n, n < 100 ? 1 : 0);

function gap(from: number, to: number, show: (n: number) => string, noun: string, less: string, more: string) {
  const d = from - to, size = show(Math.abs(d));
  return size === show(0) ? `No change in ${noun}` : `${size} ${d > 0 ? less : more} ${noun}`;
}

export function Impact({ b }: { b: Bundle }) {
  const [text, setText] = useState(START);
  const parsed = FIELDS.map(([k]) => [k, parseInput(text[k])] as const);
  const ready = parsed.every(([, n]) => n !== null);
  const input = Object.fromEntries(parsed) as Inputs;
  const plain = headline(b, "B0"), ours = headline(b, "V3");
  const readsPerPage = b.cases.reduce((n, c) => n + c.reads.length, 0) / b.cases.length;
  const hand = project(input), direct = project(input, { rates: plain, readsPerPage: 1 }), checked = project(input, { rates: ours, readsPerPage });
  const rows: [string, (m: Month) => string][] = [
    ["Invoices a person checks", m => few(m.checked)], ["Hours of checking", m => few(m.hours)], ["Wrong amounts entered", m => few(m.wrong)],
    ["Staff cost", m => rupees(m.staff)], ["Model cost", m => rupees(m.model)], ["Investigating wrong entries", m => rupees(m.errors)],
    ["Total a month", m => rupees(m.total)],
  ];
  const against = (name: string, m: Month) => <div><h3>{name}</h3>
    <b>{gap(m.hours, checked.hours, few, "hours", "fewer", "more")}</b>
    <b>{gap(m.total, checked.total, rupees, "cost", "less", "more")}</b></div>;
  return <section className="impact">
    <h2>What could this mean for your team?</h2>
    <p className="note"><b>This is a hypothetical projection.</b> It applies rates measured on {plain.pages} synthetic pages to the numbers you type. The starting values are examples we chose. Your invoices may behave differently.</p>
    <div className="impact-grid">
      <form onSubmit={e => e.preventDefault()}>
        {FIELDS.map(([k, label], i) => <label key={k}>{label}
          <input className="search" inputMode="decimal" value={text[k]} aria-invalid={parsed[i][1] === null} aria-describedby={parsed[i][1] === null ? "err-" + k : undefined}
            onChange={e => setText({ ...text, [k]: e.target.value })}/>
          {parsed[i][1] === null && <span id={"err-" + k} role="alert">Enter a number from 0 to {num(LIMIT)}.</span>}
        </label>)}
        <button type="button" className="link" onClick={() => setText(START)}>Reset to the example</button>
      </form>
      <div aria-live="polite">{ready ? <>
        <div className="versus">{against("Pramaan vs. all by hand", hand)}{against("Pramaan vs. plain Patram", direct)}</div>
        <div className="table-area"><table className="stages"><thead><tr><th>Projected month</th><th className="n">All by hand</th><th className="n">Plain Patram</th><th className="n">Pramaan v4</th></tr></thead>
          <tbody>{rows.map(([label, show]) => <tr key={label} className={label.startsWith("Total") ? "final" : ""}><td>{label}</td>
            {[hand, direct, checked].map((m, i) => <td className="n" key={i}>{show(m)}</td>)}</tr>)}</tbody></table></div>
      </> : <p className="muted">Fill in every field to see the projection.</p>}</div>
    </div>
    <Discrepancies b={b}/>
    <h3>How the projection is worked out</h3>
    <ul>
      <li>Rates per {plain.pages} pages: plain Patram entered {plain.wrong} wrong amounts and withheld {plain.review + plain.abstain}. Pramaan v4 entered {ours.wrong} and withheld {ours.review + ours.abstain}. A person checks every withheld page.</li>
      <li>Our test is harsher than a normal month: 82 of the 480 pages were made blank or contradictory on purpose, and 52 of plain Patram’s 66 wrong amounts are on them.</li>
      <li>Accepted invoices are given no staff time. In practice a person still approves each payment, so real hours would be higher.</li>
      <li>One wrong amount is a very small count, so the true rate could be higher.</li>
      <li>Plain Patram uses one read per page. Pramaan is charged for all {readsPerPage.toFixed(2)} recorded reads per page.</li>
      <li>Checking by hand is assumed to make no mistakes. Setup and training are left out.</li>
      <li>The value of a flagged invoice is never counted as a saving.</li>
    </ul>
  </section>;
}
