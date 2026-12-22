"""Build offline interactive operating points and paired decision heatmaps."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import seaborn as sns

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dashboard/public/figures"
STATES = ["correct", "wrong", "review", "abstain"]


def matrix(rows, name):
    grid = [[sum(r["v3"] == old and r["v4"] == new for r in rows)
             for new in STATES] for old in STATES]
    assert sum(map(sum, grid)) == len(rows)
    with plt.rc_context({"svg.fonttype": "none", "svg.hashsalt": name}):
        fig, ax = plt.subplots(figsize=(5.4, 3.8), layout="constrained")
        sns.heatmap(grid, annot=True, fmt="d", cmap="Blues", cbar=False, linewidths=3,
                    xticklabels=STATES, yticklabels=STATES, annot_kws={"size": 16}, ax=ax)
        ax.set(xlabel="v4 decision", ylabel="v3 decision")
        ax.tick_params(axis="both", length=0, labelrotation=0)
        fig.savefig(OUT / f"{name}_matrix.svg", metadata={"Date": None})
        plt.close(fig)


def build():
    fig = go.Figure()
    for name, label in [("stress_fresh", "Indian stress"), ("intl_fresh", "International")]:
        folder = ROOT / "docs/track3" / name
        systems = json.loads((folder / "report.json").read_text())["systems"]
        calls = json.loads((folder / "calls.json").read_text())
        rows = [json.loads(line) for line in (folder / "transitions.jsonl").read_text().splitlines()]
        matrix(rows, name)
        for method, stats in systems.items():
            n = len(rows)
            assert stats["pages"] == n
            cost = calls[method]
            fig.add_scatter(
                x=[100 * stats["accepted"] / n], y=[1000 * stats["wrong"] / n],
                name=method, legendgroup=method, showlegend=name=="stress_fresh",
                mode="markers", marker=dict(size=17 if method=="v4" else 13,
                    color=dict(B0="#cb414c", B1="#da8821", V1="#7757bc", v3="#10877e",
                               v4="#214cf3")[method],
                    symbol="circle" if name=="stress_fresh" else "diamond"),
                hovertemplate=(f"<b>{label} · {method}</b><br>%{{x:.1f}}% accepted"
                               "<br>%{y:.1f} errors per 1,000"
                               f"<br>{stats['wrong']} wrong · {stats['review']} reviews"
                               f"<br>{cost['calls_per_page']:.2f} calls/page"
                               f"<br>{cost['seconds_per_page']:.2f} s/page<extra></extra>"))
    fig.update_layout(template="plotly_white", margin=dict(l=51, r=16, t=8, b=50),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0),
                      font=dict(family="Arial", color="#314465"),
                      xaxis=dict(title="Pages accepted (%)", range=[55, 99], fixedrange=True),
                      yaxis=dict(title="Silent errors per 1,000 pages", range=[-12, 180], fixedrange=True))
    fig.write_html(OUT / "risk.html", include_plotlyjs=True, div_id="risk",
                   config=dict(displayModeBar=False, responsive=True))
    page = OUT / "risk.html"
    # Default body margins overflow a frame sized to 100% and add a scrollbar.
    page.write_text(page.read_text().replace("html, body {height: 100%;}", "html, body {height: 100%; margin: 0; overflow: hidden;}"))


if __name__ == "__main__":
    build()
