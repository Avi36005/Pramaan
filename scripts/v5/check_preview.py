"""Check offline candidate-to-frozen evidence navigation."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path(sys.argv[1]).resolve()
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--single-process", "--in-process-gpu", "--no-zygote", "--disable-gpu"])
    p = browser.new_page(offline=True, reduced_motion="reduce")
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.goto((folder / "Pramaan.html").as_uri())
    p.set_default_timeout(7000)
    p.wait_for_selector(".candidate")
    for width in (1440, 390):
        p.set_viewport_size({"width": width, "height": 920})
        for idx, count in enumerate((8, 21)):
            p.locator(".switchSet button").nth(idx).click()
            assert p.locator(".candidate option").count() == count
            if idx:
                p.locator(".candidate select").select_option(label="id39f9340d35 · Wrong → Review")
                assert "paid in full" in p.locator(".candidate article").inner_text()
            p.locator(".candidate").screenshot(path=folder / f"candidate-{width}-{idx}.png")
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    for idx, count in enumerate((8, 21)):
        for k in range(count):
            p.locator(".switchSet button").nth(idx).click()
            p.locator(".candidate select").select_option(index=k)
            link = p.locator(".candidate article a")
            pid = link.get_attribute("href").split("/")[-1]
            link.click()
            p.locator(f'.case img[alt="Synthetic invoice page {pid}"]').first.wait_for(state="attached")
            p.evaluate("location.hash='home'")
    browser.close()
assert not errors, errors
print("All 29 decision links and both layouts passed")
