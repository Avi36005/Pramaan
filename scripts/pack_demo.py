"""Embed the built recorded dashboard in a standalone local HTML file."""

import argparse
import base64
import html
import json
import mimetypes
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "dashboard"
DIST = APP / "dist"


def uri(path):
    path = path.resolve()
    if not path.is_relative_to(DIST):
        raise ValueError("unexpected asset outside the dashboard")
    kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def standalone():
    bundle = json.loads((DIST / "data/bundle.json").read_text())
    for case in bundle["cases"]:
        for field in ("image", "original"):
            if case.get(field):
                case[field] = uri(DIST / case[field])
    bundle["charts"] = {p.stem: uri(p) for p in (DIST / "data").glob("*.svg")}
    bundle["charts"].update({p.stem: uri(p) for p in (DIST / "figures").glob("*") if p.suffix == ".svg"})
    bundle["charts"]["risk"] = (DIST / "figures/risk.html").read_text()
    markup = (DIST / "index.html").read_text()
    js = re.search(r'<script type="module"[^>]*src="([^"]+)"></script>', markup)
    css = re.search(r'<link rel="stylesheet"[^>]*href="([^"]+)">', markup)
    styles = re.sub(
        r"url\((?!data:)([^)]+)\)",
        lambda m: "url(" + uri((DIST / css[1]).parent / m[1]) + ")",
        (DIST / css[1]).read_text(),
    )
    markup = markup.replace(js[0], "").replace(css[0], "<style>" + styles + "</style>")
    notices = []
    for dep in ("react", "react-dom", "scheduler", "@fontsource/hanken-grotesk", "@fontsource/jetbrains-mono"):
        notices.append(dep + "\n" + (APP / "node_modules" / dep / "LICENSE").read_text())
    data = json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return markup.replace(
        "</body>",
        "<div hidden>"
        + html.escape("\n".join(notices))
        + "</div>"
        + '<script type="application/json" id="recorded-data">'
        + data
        + "</script>"
        + '<script type="module" src="'
        + uri(DIST / js[1])
        + '"></script></body>',
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    target = parser.parse_args().out
    result = standalone()
    target.write_text(result, encoding="utf-8")
    print(target, target.stat().st_size, "bytes")
