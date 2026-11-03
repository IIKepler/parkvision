"""Export the verified artifact through its own viewer controls."""
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

folder = Path(__file__).resolve().parent
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1600, "height": 1100}, color_scheme="light")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((folder / "parkvision-arquitectura.html").as_uri())
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    for format_name, suffix in [("png", "png"), ("svg-light", "svg")]:
        page.locator("#btn-export").click()
        with page.expect_download() as pending:
            page.locator(f'button[data-format="{format_name}"]').click()
        download = pending.value
        assert download.failure() is None
        download.save_as(folder / f"parkvision-arquitectura.{suffix}")
    page.screenshot(path=folder / "vista-completa.png", full_page=True)
    browser.close()
    assert not errors, errors
print(json.dumps({"exports": ["png", "svg"], "javascript_errors": errors}))
