import s from "./compute.json";

const usd = (cents: number) => "$" + (cents / 100).toFixed(2);
const hours = (sec: number) => (sec / 3600).toFixed(1) + " h";
const repo = "https://github.com/Avi36005/Pramaan/blob/main/";
// Counts are the frozen results in docs/results/RESULTS.md and docs/v5/README.md. Each row uses a different test set.
const versions = [
  ["v1", "Direct and structured reads, arithmetic, an audit read and a risk threshold", "100 public invoice totals", "0 of 91", "0 of 15", "Safe but far too strict. The parser rejected several currencies."],
  ["v2", "Parser fixes for currencies and decimal commas", "300 Indian stress pages", "30 of 282", "1 of 252", "First held-out result. Its one error led to v4."],
  ["v3", "Image-quality risk and a targeted reread", "The same 300 pages", "30 of 282", "2 of 254", "Worse than v2. We kept the result."],
  ["v4", "A summary read when the amount is still unchecked", "480 new pages", "66 of 424", "1 of 348", "Frozen before these pages were made. This is Pramaan."],
  ["v5", "Rules that release more pages", "769 of 1,080 planned pages", "101 of 656", "2 of 603", "Accepts more, with one more error than v4 (1 of 553). Not adopted."],
];

export function Build() {
  return <section className="block build">
    <h2>How it was built</h2>
    <p>Five versions, one model and one GPU type. Every Patram answer we score is stored in the repository.</p>
    <dl className="facts">
      <div><dt>GPU</dt><dd>NVIDIA L4, 24 GB</dd></div>
      <div><dt>GPU jobs</dt><dd>{s.jobs}</dd></div>
      <div><dt>Job time</dt><dd>{hours(s.wall_seconds)}</dd></div>
      <div><dt>Patram calls stored</dt><dd>{s.calls.toLocaleString("en-US")}</dd></div>
      <div><dt>Counted spend</dt><dd>{usd(s.guard_cents)}</dd></div>
    </dl>
    <h3>What each version did</h3>
    <div className="table-area" tabIndex={0} role="region" aria-label="Version history"><table>
      <thead><tr><th>Version</th><th>Change</th><th>Tested on</th><th>Plain Patram, wrong of accepted</th><th>Pramaan, wrong of accepted</th><th>Verdict</th></tr></thead>
      <tbody>{versions.map(r => <tr key={r[0]} className={r[0]==="v4"?"main":undefined}>{r.map((x,i)=>i?<td key={i}>{x}</td>:<th key={i} scope="row">{x}</th>)}</tr>)}</tbody>
    </table></div>
    <p className="muted small">Rows use different pages, so compare the two systems inside a row, not one version with another.</p>
    <h3>GPU time and cost</h3>
    <div className="table-area" tabIndex={0} role="region" aria-label="GPU time and cost"><table>
      <thead><tr><th>Work</th><th>Jobs</th><th>Job time</th><th>Counted cost</th></tr></thead>
      <tbody>{s.phases.map(p => <tr key={p.phase}><th scope="row">{p.phase}</th><td>{p.jobs}</td><td>{hours(p.wall_seconds)}</td><td>{usd(p.cents)}</td></tr>)}
        <tr className="main"><th scope="row">Total</th><td>{s.jobs}</td><td>{hours(s.wall_seconds)}</td><td>{usd(s.guard_cents)}</td></tr></tbody>
    </table></div>
    <p className="muted small">Job time includes starting the container and loading the model. Counted cost is our spending guard, which rounds up on purpose. Modal had billed {usd(s.billed_cents)} for v1 to v4. The 22 December jobs, {usd(s.estimated_cents)} by our estimate, were not on the bill when we checked.</p>
    <p><a href={repo+"docs/results/COMPUTE.md"}>Full compute record ↗</a> · <a href={repo+"results/compute/runs.json"}>Every job ↗</a> · <a href={repo+"docs/results/RESULTS.md"}>Every result ↗</a></p>
  </section>;
}
