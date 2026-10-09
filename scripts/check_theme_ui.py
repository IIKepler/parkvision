"""Deterministic browser checks of the real theme script, without operational data."""

import json
from datetime import datetime
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
ORIGIN = "http://parkvision-theme.test/"
HTML = """<!doctype html><html><head><meta name="theme-color" content="">
<script src="/theme.js"></script></head><body>
<button data-theme-toggle><span data-theme-icon></span><span data-theme-text></span></button>
<input aria-label="Usuario"></body></html>"""


def main():
    errors = []
    checked = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)

        def context_for(time_zone="America/Santiago", blocked=False):
            context = browser.new_context(timezone_id=time_zone, color_scheme="dark")
            context.route(ORIGIN, lambda route: route.fulfill(content_type="text/html", body=HTML))
            context.route(ORIGIN + "theme.js", lambda route: route.fulfill(
                content_type="text/javascript", path=ROOT / "static/js/theme.js"
            ))
            if blocked:
                context.add_init_script(
                    "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('Blocked'); }});"
                )
            context.on("page", lambda page: page.on("pageerror", lambda error: errors.append(str(error))))
            return context

        for clock, theme in [
            ("00:00:00", "dark"), ("08:59:59", "dark"), ("09:00:00", "light"),
            ("20:59:59", "light"), ("21:00:00", "dark"), ("23:59:59", "dark"),
        ]:
            with context_for() as context:
                page = context.new_page()
                page.clock.set_fixed_time(datetime.fromisoformat(f"2026-10-08T{clock}-03:00"))
                page.goto(ORIGIN)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                # The old permanent preference must not suppress the new schedule.
                page.evaluate("localStorage.setItem('parkvision-theme', 'dark')")
                page.reload()
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                checked.append(f"Boundary {clock}: {theme}")

        for clock, before, after in [
            ("08:59:59", "dark", "light"), ("20:59:59", "light", "dark"),
        ]:
            with context_for() as context:
                page = context.new_page()
                moment = datetime.fromisoformat(f"2026-10-08T{clock}-03:00")
                page.clock.install(time=moment)
                page.clock.pause_at(moment)
                page.goto(ORIGIN)
                expect(page.locator("html")).to_have_attribute("data-theme", before)
                field = page.get_by_role("textbox", name="Usuario")
                field.fill("guardia")
                field.focus()
                page.clock.run_for(1000)
                expect(page.locator("html")).to_have_attribute("data-theme", after)
                expect(field).to_be_focused()
                expect(field).to_have_value("guardia")
                checked.append(f"Live transition {clock}, preserving focus and input")

        with context_for() as context:
            page = context.new_page()
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-08T10:00:00-03:00"))
            page.goto(ORIGIN)
            page.locator("[data-theme-toggle]").click()
            page.reload()
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            other = context.new_page()
            other.clock.set_fixed_time(datetime.fromisoformat("2026-10-08T10:00:00-03:00"))
            other.goto(ORIGIN)
            expect(other.locator("html")).to_have_attribute("data-theme", "dark")
            other.locator("[data-theme-toggle]").click()
            expect(page.locator("html")).to_have_attribute("data-theme", "light")
            # A light manual override during daytime must expire at 21:00.
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-08T21:00:00-03:00"))
            page.evaluate("window.dispatchEvent(new Event('focus'))")
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-09T08:00:00-03:00"))
            page.locator("[data-theme-toggle]").click()
            expect(page.locator("html")).to_have_attribute("data-theme", "light")
            # After suspension across multiple boundaries, stale choices cannot survive.
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-10T22:00:00-03:00"))
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            for value in ["broken json", '{"theme":"light","until":"forever"}', "null"]:
                page.evaluate("value => localStorage.setItem('parkvision-theme-schedule', value)", value)
                page.reload()
                expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            checked.append("Manual choice, reload, tabs, expiration, suspension, invalid storage")

        with context_for(blocked=True) as context:
            page = context.new_page()
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-08T20:00:00-03:00"))
            page.goto(ORIGIN)
            page.locator("[data-theme-toggle]").click()
            page.evaluate("window.dispatchEvent(new Event('focus'))")
            expect(page.locator("html")).to_have_attribute("data-theme", "dark")
            page.clock.set_fixed_time(datetime.fromisoformat("2026-10-09T10:00:00-03:00"))
            page.evaluate("window.dispatchEvent(new Event('pageshow'))")
            expect(page.locator("html")).to_have_attribute("data-theme", "light")
            checked.append("Blocked storage: manual choice and automatic recovery")

        # Same instant, different local clocks: not a fixed UTC schedule.
        for zone, theme in [("America/Santiago", "light"), ("Asia/Tokyo", "dark")]:
            with context_for(time_zone=zone) as context:
                page = context.new_page()
                page.clock.set_fixed_time(datetime.fromisoformat("2026-10-08T15:00:00+00:00"))
                page.goto(ORIGIN)
                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                checked.append(f"Local time zone: {zone}")

        assert not errors, errors
        report = {"browser": browser.version, "checks": checked, "javascript_errors": errors}
        browser.close()
    output = ROOT / "runtime/ui/theme-results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
