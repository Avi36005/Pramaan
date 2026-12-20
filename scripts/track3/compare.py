"""Compare frozen invoice decisions with the same gold IDs. Offline, Python 3.10+."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from xml.sax.saxutils import escape

CATEGORIES = ("correct", "wrong", "review", "abstain")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def index(rows, name):
    out = {}
    for i, row in enumerate(rows, 1):
        require(isinstance(row, dict), f"{name} row {i} must be an object")
        key = row.get("id")
        require(isinstance(key, str) and key.strip() == key and key and key not in out,
                f"{name} row {i} has a missing, invalid or duplicate ID")
        require(row.get("task") == "payable_now", f"{name} row {i} has a different task")
        out[key] = row
    require(out, f"{name} is empty")
    return out


def evaluate(gold, models, target, expected):
    g = index(gold, "gold")
    require(len(g) == expected > 0, f"Gold has {len(g)} pages, expected {expected}")
    require(len(models) >= 2 and target in models, "Provide at least two systems including the target")
    for r in g.values():
        require(r.get("kind") in ("answerable", "missing", "conflict"), "Invalid answerability")
        require("minor" in r and (type(r["minor"]) is int if r["kind"] == "answerable"
                                  else r["minor"] is None), "Invalid gold amount")
    scores, decisions = {}, {}
    for name, rows in models.items():
        require(re.fullmatch(r"[A-Za-z0-9_.-]{1,22}", name), "Use a short system ID")
        p = index(rows, name)
        require(p.keys() == g.keys(), f"{name} has {len(g.keys()-p.keys())} missing and "
                f"{len(p.keys()-g.keys())} extra IDs")
        require(len({r.get("variant") for r in p.values()}) == 1, f"{name} mixes variants")
        states, failures = {}, 0
        for key, r in p.items():
            status = r.get("status")
            require(status in ("accept", "review", "abstain"), f"{name} has an invalid status")
            require("minor" in r and (type(r["minor"]) is int if status == "accept"
                                      else r["minor"] is None), f"{name} has an invalid value")
            if r.get("error"):
                require(status == "review", f"{name} has an unrouted technical error")
                failures += 1
            if status == "accept":
                states[key] = "correct" if r["minor"] == g[key]["minor"] else "wrong"
            else:
                states[key] = status
        decisions[name] = states
        c = Counter(states.values())
        n, w, a = len(g), c["wrong"], c["correct"] + c["wrong"]
        scores[name] = dict(pages=n, accepted=a, correct=c["correct"], wrong=w,
                            review=c["review"], abstain=c["abstain"], processing_errors_in_review=failures,
                            accepted_accuracy=c["correct"]/a if a else None,
                            coverage=a/n, review_share=c["review"]/n, abstention_share=c["abstain"]/n,
                            silent_error_share=w/n, correct_automated_share=c["correct"]/n)
    comparisons = {}
    for name, old in decisions.items():
        if name == target:
            continue
        pairs = Counter((old[key], decisions[target][key]) for key in g)
        matrix = {i: {j: pairs[i, j] for j in CATEGORIES} for i in CATEGORIES}
        base, new = scores[name], scores[target]
        a, k = base["accepted"], new["accepted"]
        comparisons[name] = dict(
            from_rows_to_target_columns=matrix,
            fewer_wrong=base["wrong"]-new["wrong"],
            change_in_correct_automatic=new["correct"]-base["correct"],
            change_in_human_reviews=new["review"]-base["review"],
            change_in_abstentions=new["abstain"]-base["abstain"],
            expected_wrong_if_uniformly_subsampled_to_target_accept_count=(
                k*base["wrong"]/a if 0 < k <= a else None))
    return dict(task="payable_now", target=target, systems=scores, comparisons=comparisons)


def chart(report):
    """Standalone SVG. X is human review only. Results at actual operating points."""
    systems = report["systems"]
    width, height = 1000, 494 + len(systems)*27
    doc = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           '<rect width="100%" height="100%" fill="#fff"/>',
           '<g font-family="Arial, sans-serif" fill="#182433">']
    def label(x, y, s, size=14, anchor="start", bold=False, col="#182433"):
        doc.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" '
                   f'font-weight="{700 if bold else 400}" fill="{col}">{escape(s)}</text>')
    def line(x, y, x2, y2):
        doc.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="#d7e0e5"/>')
    def pct(value):
        return "—" if value is None else f"{value:.2%}"
    label(36,36,"Pramaan   /   Accuracy and human review",24,bold=True)
    label(36,62,"Each dot is a measured setting. Higher accuracy and fewer reviews put a result nearer the top left.",15)
    label(36,96,"Correct among accepted answers",14,bold=True)
    for i in range(6):
        x, y = 107+164*i, 116+43*i
        line(107,y,927,y)
        line(x,116,x,331)
        label(95,y+5,str(100-20*i)+"%",13,"end")
        label(x,354,str(20*i)+"%",13,"middle")
    label(517,382,"Pages sent to a person",14,"middle",True)
    heads = [(36,"System"),(400,"Accepted"),(505,"Wrong"),(624,"Accuracy"),(740,"Review"),(852,"Abstain"),(963,"Coverage")]
    for i,(x,s) in enumerate(heads):
        label(x,417,s,14,"end" if i else "start",True)
    line(36,427,963,427)
    baseline_y = 450
    palette = iter(["#385283", "#954600", "#7542a5", "#ac3051", "#676315", "#176487"])
    for i,(name,s) in enumerate(systems.items()):
        color = "#007464" if name == report["target"] else next(palette, "#535869")
        acc = s["accepted_accuracy"]
        if acc is not None:
            x,y = 107+820*s["review_share"],331-215*acc
            doc.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{color}" stroke="white"><title>{escape(name)}</title></circle>')
        row = [name, f"{s['accepted']}/{s['pages']}", str(s["wrong"]), pct(acc),
               pct(s["review_share"]), pct(s["abstention_share"]), pct(s["coverage"])]
        for j,((xx,_),v) in enumerate(zip(heads,row)):
            label(xx,baseline_y+i*27,v,15,"end" if j else "start",name==report["target"],color)
    label(36,height-20,"Wrong counts automatic errors only. Dots may overlap. Systems with zero accepts have no accuracy estimate.",13)
    return "\n".join(doc+["</g></svg>"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--expected", type=int, required=True)
    ap.add_argument("--system", action="append", required=True, metavar="NAME=FILE")
    ap.add_argument("--target", default="v4")
    ap.add_argument("--out", type=Path, required=True, help="New directory for this set")
    args = ap.parse_args()
    models = {}
    for item in args.system:
        name, sep, path = item.partition("=")
        require(sep and path and name not in models, "Use each NAME=FILE only once")
        models[name] = read(path)
    report = evaluate(read(args.gold), models, args.target, args.expected)
    data = json.dumps(report, indent=2, allow_nan=False, ensure_ascii=False)
    svg = chart(report)
    args.out.mkdir(exist_ok=False, parents=True)
    (args.out/"report.json").write_text(data+"\n", encoding="utf-8")
    (args.out/"tradeoff.svg").write_text(svg, encoding="utf-8")
    print(data)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError) as exc:
        sys.exit(f"Comparison stopped. {exc}")
