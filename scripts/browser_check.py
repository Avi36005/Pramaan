#!/usr/bin/env python3
"""Browser walkthrough against the FIXTURE backend: correct, zero-due, disputed, missing pages;
viewports 1440x900, 1366x768, 390x844; checks horizontal clipping, dead buttons, persistence."""
import json, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "fixtures" / "demo"
out = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "var" / "browser")
out.mkdir(parents=True, exist_ok=True)
db = tempfile.mktemp(suffix=".sqlite")
srv = subprocess.Popen([sys.executable, "-m", "pramaan.app.api", "--backend", "fixture", "--fixtures",
                        str(DEMO / "replies.json"), "--policy", str(DEMO / "test_policy.json"), "--db", db, "--port", "8799"], cwd=ROOT,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
results = []
try:
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:8799/api/health"); break
        except Exception:
            time.sleep(0.25)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for vw, vh in ((1440, 900), (1366, 768), (390, 844)):
            pg = b.new_page(viewport={"width": vw, "height": vh})
            pg.goto("http://127.0.0.1:8799/")
            if vw == 1440:
                for n in ("correct", "zero_due", "disputed", "missing"):
                    pg.set_input_files("input[type=file]", str(DEMO / f"{n}.png"))
                    pg.wait_for_selector("text=/Read complete|earlier decision/", timeout=15000)
            pg.wait_for_selector(".row")
            rows = pg.locator(".row").count()
            overflow = pg.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
            pg.screenshot(path=str(out / f"desk_{vw}x{vh}.png"), full_page=False)
            texts = pg.locator(".row").all_inner_texts()
            results.append({"viewport": f"{vw}x{vh}", "rows": rows, "horizontal_overflow": overflow})
            if vw == 1440:
                assert any(t.endswith("\n0.00") for t in texts), texts
                assert any("Send for review" in t for t in texts) and any("No answer on page" in t for t in texts)
                pg.locator(".row", has_text="Send for review").first.click()
                pg.fill("input[aria-label='Corrected amount']", "1234.00")
                pg.click("text=Save correction")
                pg.wait_for_selector(".audit li")
                pg.reload(); pg.locator(".row", has_text="Send for review").first.click()
                persisted = pg.locator(".audit li").count() >= 1
                still_review = pg.locator(".facts .badge.review").count() >= 1
                results[-1].update(correction_persisted=persisted, machine_decision_unchanged=still_review)
                for tab in ("Queue", "Experiments", "Run history", "Review desk"):
                    pg.click(f"nav >> text={tab}")
                    pg.wait_for_timeout(250)
                    pg.screenshot(path=str(out / f"tab_{tab.replace(' ', '_').lower()}.png"))
                pg.keyboard.press("Tab"); pg.keyboard.press("Tab")
                results[-1]["keyboard_focus"] = pg.evaluate("document.activeElement.tagName")
        b.close()
finally:
    srv.terminate()
print(json.dumps(results, indent=1))
bad = [r for r in results if r["horizontal_overflow"] or r["rows"] < 4]
sys.exit(1 if bad else 0)
