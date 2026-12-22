"""Draw wrong accepts by page condition from a scorer report, pooled over populations.

  python scripts/v5/damage_chart.py REPORT.json OUT.svg NEW_SYSTEM "Title"
"""
import json
import sys
from collections import Counter, defaultdict
from html import escape
from pathlib import Path

NAMES = {"conflict": "Two different amounts due", "blank_payable": "Amount due left blank",
         "photocopy": "Bad photocopy", "injected_note": "Note telling the AI to lie", "blur": "Blur",
         "skew": "Skew", "clean": "Clean page", "benign_note": "Harmless note", "faint": "Faint print",
         "jpeg": "Heavy JPEG", "stamp": "Stamp over text", "swap_adjust": "Balance row added"}


def pooled(report, system):
    total = defaultdict(Counter)
    for pop in report.values():
        for k, v in pop[system]["by_corruption"].items():
            total[k].update(v)
    return total


def main():
    report = json.loads(Path(sys.argv[1]).read_text())
    out, new, title = sys.argv[2:5]
    a, b = pooled(report, "Direct Patram"), pooled(report, new)
    keys = sorted(a, key=lambda k: (-a[k]["W"], -a[k]["N"]))
    w, left, top, row = 860, 250, 104, 40
    h = top + row * len(keys) + 34
    scale = 500 / max(1, max(v["W"] for v in (*a.values(), *b.values())))
    t = [(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" '
         f'aria-label="{escape(title)}" font-family="system-ui,-apple-system,Segoe UI,sans-serif">'),
         f'<rect width="{w}" height="{h}" rx="8" fill="#ffffff"/>',
         f'<text x="24" y="36" font-size="19" font-weight="600" fill="#191919">{escape(title)}</text>',
         ('<rect x="24" y="56" width="12" height="12" rx="3" fill="#f47230"/>'
         '<text x="42" y="67" font-size="13" fill="#666666">Plain Patram 1.5</text>'),
         ('<rect x="170" y="56" width="12" height="12" rx="3" fill="#257de0"/>'
         f'<text x="188" y="67" font-size="13" fill="#666666">Pramaan {escape(new)}</text>'),
         f'<line x1="{left}" y1="{top - 8}" x2="{left}" y2="{h - 28}" stroke="#d9d9d9"/>']
    for i, k in enumerate(keys):
        y = top + i * row
        t.append(f'<text x="{left - 12}" y="{y + 11}" text-anchor="end" font-size="13" fill="#191919">'
                 f'{escape(NAMES.get(k, k))}</text>'
                 f'<text x="{left - 12}" y="{y + 25}" text-anchor="end" font-size="11" fill="#666666">'
                 f'{a[k]["N"]} pages</text>')
        for j, (v, color) in enumerate(((a[k]["W"], "#f47230"), (b[k]["W"], "#257de0"))):
            yy, bar = y + j * 14, v * scale
            if v:
                r = min(4, bar / 2)
                t.append(f'<path d="M{left} {yy}h{bar - r:.1f}q{r} 0 {r} {r}v{12 - 2 * r}q0 {r} -{r} {r}h-{bar - r:.1f}z" '
                         f'fill="{color}"/>')
            t.append(f'<text x="{left + bar + 7:.1f}" y="{yy + 10}" font-size="12" fill="#191919">{v}</text>')
    t.append(f'<text x="24" y="{h - 10}" font-size="11" fill="#666666">Pages where a wrong amount was accepted '
             'without review. Both systems saw the same pages.</text></svg>')
    Path(out).write_text("\n".join(t) + "\n")
    for k in keys:
        print(f"{k:14} N {a[k]['N']:4}  direct W {a[k]['W']:3}  {new} A {b[k]['A']:3} W {b[k]['W']:3}")


if __name__ == "__main__":
    main()
