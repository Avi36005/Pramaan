"""Exercise built UI in Chromium with local ASGI routing and no external connections."""

import argparse
from pathlib import Path
from urllib.parse import urlparse

from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright
from serve_dashboard import dashboard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("var/dashboard-check"))
    parser.add_argument("--single-process", action="store_true")
    opts = parser.parse_args()
    opts.out.mkdir(parents=True, exist_ok=True)
    service = TestClient(dashboard())
    errors = []

    def respond(route):
        url = urlparse(route.request.url)
        if url.hostname != "127.0.0.1" or route.request.method != "GET":
            errors.append(url.path)
            return route.abort()
        r = service.get(url.path)
        route.fulfill(status=r.status_code, body=r.content, content_type=r.headers["content-type"])

    with sync_playwright() as pw:
        args = ["--single-process", "--in-process-gpu", "--no-zygote", "--disable-gpu"] if opts.single_process else []
        browser = pw.chromium.launch(args=args)
        page = browser.new_page(reduced_motion="reduce")
        page.route("**/*", respond)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto("http://127.0.0.1/")
        page.wait_for_selector(".intro")
        for width, height in [(1440, 930), (1024, 850), (768, 960), (390, 844)]:
            page.set_viewport_size({"width": width, "height": height})
            for view, selector in [
                ("home", ".intro"),
                ("challenge", ".blind"),
                ("results", ".summary"),
                ("pages/3e940d4e338e", ".case"),
                ("queue", ".list"),
                ("stories", ".story"),
                ("reproduce", ".prose"),
                ("fresh", ".prose"),
            ]:
                page.evaluate("v=>location.hash=v", view)
                page.wait_for_selector(selector)
                page.wait_for_timeout(160)
                page.evaluate("document.fonts.ready")
                overflow = page.evaluate("document.documentElement.scrollWidth - innerWidth")
                print(width, view, "overflow", overflow, flush=True)
                if overflow > 1:
                    errors.append((width, view, overflow))
                if width in (1440, 390):
                    page.screenshot(path=opts.out / f"{view.split('/')[0]}_{width}.png")
                if view == "home":
                    page.get_by_label("Next stage").click()
                    assert "evidence" in page.locator(".caption h2").inner_text()
                    page.get_by_label("Rotate 3D pipeline").press("ArrowRight")
                    page.locator(".callouts button").last.click()
                    assert "Send for review" in page.locator(".caption h2").inner_text()
                if view == "challenge":
                    assert not page.context.cookies()
                    assert page.locator(".direct").count() == 0
                    page.locator(".blind input[type=radio]").first.check()
                    page.locator(".blind .search").fill("163488.64")
                    page.locator(".reveal").click()
                    assert "Amount matches" in page.locator(".my-choice").inner_text()
                    page.locator(".my-choice button").click()
                    page.locator(".blind input[type=radio]").nth(1).check()
                    assert page.locator(".blind .search").count() == 0
                    for i, expected in [(1, "review"), (2, "review"), (3, "abstain"), (4, "accept"), (5, "review")]:
                        page.locator(".choices button").nth(i).click()
                        assert page.locator(".reveal").is_disabled()
                        page.locator(".blind input[type=radio]").nth(2 if i == 3 else 1).check()
                        page.locator(".reveal").click()
                        page.wait_for_selector(".s-" + expected)
                        if i == 1 and width == 1440:
                            page.evaluate("scrollTo(0,0)")
                            page.wait_for_timeout(150)
                            page.screenshot(path=opts.out / "reveal_1440.png")
                        if i == 4:
                            assert "42,102.00" in page.locator(".big").inner_text()
                        if i == 5:
                            assert page.locator(".reads details").count() == 1
                    page.locator(".choices button").last.click()
                    assert page.locator(".direct").count() == 0
                if view == "fresh" and not service.get("/api/health").json()["reader_available"]:
                    assert page.locator('input[type="file"]').is_disabled()
                if view == "results":
                    page.get_by_label("Risk threshold", exact=True).press("Home")
                    assert "16 accepted" in page.locator(".reading").first.inner_text()
                    page.locator(".analysis button").click()
                    assert "236 accepted" in page.locator(".reading").first.inner_text()
                    page.locator("select").select_option(index=11)
                if view.startswith("pages"):
                    assert page.locator(".list li").count() == 480
                    page.locator(".page-btn").first.click()
                    page.keyboard.press("Escape")
                    page.wait_for_selector(".page.zoom", state="detached")
                    page.locator(".search").fill("I6FE35F8C2E7")
                    assert "adds up" in page.locator(".recon").first.inner_text()
                    page.locator(".search").fill("not-found")
                    assert page.locator(".case").count() == 0
                if view == "queue":
                    assert page.locator(".list li").count() == 91
                    assert page.locator(".s-review").count() == 1
            page.evaluate("location.hash='home'")
            page.wait_for_selector(".intro")
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    main()
