"""Run only against the isolated fixture started by the installer smoke test."""
import os

from playwright.sync_api import expect, sync_playwright


def exercise_browser(url):
    with sync_playwright() as p:
        opts = {"channel": "msedge"} if os.name == "nt" else {}
        if os.getenv("SOL_TEST_CHROMIUM"):
            opts = {"executable_path": os.environ["SOL_TEST_CHROMIUM"]}
        browser = p.chromium.launch(**opts)
        try:
            context = browser.new_context(reduced_motion="reduce")
            errors = []
            context.on("page", lambda page: page.on("pageerror", lambda e: errors.append(str(e))))
            page = context.new_page()
            page.set_default_timeout(12000)
            page.goto(url)
            expect(page.locator("#save")).to_be_enabled(timeout=12000)
            expect(page.locator("#motion")).to_have_text("Play core")
            page.locator("#motion").click()
            expect(page.locator("#motion")).to_have_text("Pause core")
            page.locator("#motion").click()
            page.select_option("#range", "300")
            with page.expect_download() as report:
                page.click("#save")
            assert "CPU usage" in report.value.path().read_text(encoding="utf-8")
            page.click("#open")
            page.fill("#question", "Explain memory")
            page.press("#question", "Enter")
            expect(page.locator("#log")).to_contain_text("Built-in tip", timeout=15000)
            page.fill("#question", "Which usage is highest?")
            page.press("#question", "Enter")
            expect(page.locator("#log")).to_contain_text("Highest usage")
            page.click("#clear")
            expect(page.locator("#log")).to_be_empty()
            page.keyboard.press("Escape")
            with page.expect_popup() as opened:
                page.get_by_role("link", name="Help desk").click()
            desk = opened.value
            # A failed read must not let a later save hide the existing queue.
            expect(desk.locator(".ticket")).to_have_count(1)
            def unavailable(route):
                route.fulfill(status=503, json={"error": "Synthetic outage."})
            for initial in (True, False):
                desk.route("**/tickets", unavailable, times=1)
                if initial:
                    desk.reload()
                else:
                    desk.click("#refresh")
                expect(desk.locator("#notice")).to_contain_text("Synthetic outage")
                desk.fill("#search", "Synthetic")
                expect(desk.locator("#notice")).to_contain_text("Refresh before editing")
                expect(desk.locator("#new")).to_be_disabled()
                assert desk.locator("#list").evaluate("el => el.inert")
                desk.click("#refresh")
                expect(desk.locator("#new")).to_be_enabled()
                expect(desk.locator("#notice")).not_to_contain_text("Synthetic outage")
                expect(desk.locator(".ticket")).to_have_count(1)
                desk.fill("#search", "")
            desk.click("#new")
            desk.fill('[name=title]', "Fixture <b>printer</b>")
            desk.select_option('[name=priority]', "High")
            desk.select_option('[name=status]', "Resolved")
            desk.click("#submit")
            expect(desk.locator("#error")).to_contain_text("resolution notes")
            desk.fill('[name=resolution]', "Synthetic USB check")
            # Hold the response until we have verified the in-flight editor state.
            held = []
            desk.route("**/tickets", lambda route: held.append(route))
            desk.click("#submit")
            expect(desk.locator('[name=title]')).to_be_disabled()
            expect(desk.locator('#cancel')).to_be_disabled()
            for _ in range(100):
                if held:
                    break
                desk.wait_for_timeout(25)
            assert held, "Save request missing"
            held.pop().continue_()
            desk.unroute("**/tickets")
            expect(desk.locator("dialog")).not_to_be_visible()
            desk.reload()
            desk.fill("#search", "USB")
            expect(desk.locator(".ticket")).to_have_count(1)
            expect(desk.locator(".ticket strong")).to_have_text("Fixture <b>printer</b>")
            desk.select_option("#filter", "Open")
            expect(desk.locator(".ticket")).to_have_count(0)
            desk.select_option("#filter", "Resolved")
            expect(desk.locator(".ticket")).to_have_count(1)
            with page.expect_popup() as opened:
                page.get_by_role("link", name="Diagnostics").click()
            diag = opened.value
            expect(diag.locator("#export")).to_be_enabled(timeout=35000)
            for label in ("Event logs", "Startup apps", "Network", "Processes"):
                diag.get_by_role("button", name=label, exact=True).click()
                expect(diag.locator("#heading")).to_have_text(label)
            with diag.expect_download() as report:
                diag.click("#export")
            text = report.value.path().read_text(encoding="utf-8")
            assert "System health" in text and "Synthetic USB check" not in text
            for tab in (page, diag, desk):
                for width in (320, 768, 1280):
                    tab.set_viewport_size({"width": width, "height": 780})
                    assert tab.evaluate("document.documentElement.scrollWidth") <= width
            assert not errors, "Unexpected script errors"
            print("Browser checks passed on", browser.version)
        finally:
            browser.close()
