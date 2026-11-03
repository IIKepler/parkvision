"""Render synthetic evidence without operational data or database access."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    import django

    django.setup()
    from django.template.loader import render_to_string
    from playwright.sync_api import sync_playwright

    from operations.alert_evidence import scene

    zones = [
        dict(id=i, name=f"Plaza {i}", vertices=[[i, i], [i + 1, i], [i + 1, i + 1]]) for i in range(1, 9)
    ]
    data = scene(zones, [[0, 1, "occupied"], [0, 2, "free"], [0, 4, "occupied"]], 5000, 1, "Video de prueba")
    data["reason"] = "Ejemplo sintético de validación visual."
    body = render_to_string("partials/alert_scene.html", {"scene": data})
    css = "\n".join(
        (ROOT / "static/css" / name).read_text(encoding="utf-8")
        for name in ["app.css", "theme.css", "parking.css"]
    )
    output = ROOT / "runtime/ui"
    output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        for theme in ["light", "dark"]:
            for width in [1440, 390, 320]:
                page.set_viewport_size({"width": width, "height": 1100})
                page.set_content(
                    f'<html lang="es" data-theme="{theme}"><meta charset="utf-8"><style>{css} body{{margin:0;padding:16px}}main{{max-width:900px;margin:auto}}</style><main>{body}</main></html>'
                )
                assert page.locator(".scene-key li").count() == 8
                assert page.locator("svg").get_attribute("role") == "img"
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.screenshot(path=str(output / f"alert-evidence-{theme}-{width}.png"), full_page=True)
        browser.close()
    print("6 synthetic visual checks passed: 1440/390/320, light/dark.")


if __name__ == "__main__":
    main()
