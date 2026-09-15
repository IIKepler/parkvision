"""Prueba de navegador local con fixtures separadas; no evalúa visión ni usuarios reales."""

import json
import secrets
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://127.0.0.1:8001"
OUTPUT = ROOT / "runtime" / "ui"


def main():
    credentials = json.loads((ROOT / "runtime" / "ui-review.json").read_text(encoding="utf-8"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True)
        version = browser.version
        for width, height in [(1440, 1000), (1024, 768), (768, 1024)]:
            context = browser.new_context(viewport={"width": width, "height": height}, locale="es-CL")
            external = []
            errors = []

            def restrict_network(route):
                if urlparse(route.request.url).hostname != "127.0.0.1":
                    external.append(route.request.url)
                    route.abort()
                else:
                    route.continue_()

            context.route("**/*", restrict_network)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.set_default_timeout(10000)

            def capture(name):
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (
                    f"Desbordamiento horizontal: {name} {width}"
                )
                page.screenshot(path=OUTPUT / f"{name}-{width}.png", full_page=True)

            def login(role):
                page.locator("#id_username").fill(credentials[role])
                page.locator("#id_password").fill(credentials["password"])
                page.get_by_role("button", name="Ingresar al panel").click()
                expect(page).to_have_url(BASE + "/")

            page.goto(BASE + "/acceso/")
            capture("login")
            page.get_by_role("button", name="Mostrar", exact=True).click()
            expect(page.locator("#id_password")).to_have_attribute("type", "text")
            page.get_by_role("button", name="Ocultar", exact=True).click()
            expect(page.locator("#id_password")).to_have_attribute("type", "password")
            login("admin")
            expect(page.get_by_role("heading", name="Resumen general")).to_be_visible()
            capture("administrador")
            if width == 768:
                page.get_by_role("button", name="Abrir menú").click()
                expect(page.get_by_role("link", name="Usuarios", exact=False)).to_be_visible()
                page.keyboard.press("Escape")
            for route, name in [
                ("/usuarios/", "usuarios"),
                ("/usuarios/nuevo/", "crear-usuario"),
                ("/configuracion/", "configuracion"),
                ("/historial/", "historial"),
                ("/monitoreo/", "monitoreo"),
            ]:
                assert page.goto(BASE + route).status == 200
                capture(name)
            if width == 1440:
                page.goto(BASE + "/usuarios/nuevo/")
                username = "ficticio.ui." + secrets.token_hex(4)
                password = secrets.token_urlsafe(24)
                page.locator("#id_username").fill(username)
                page.locator("#id_first_name").fill("Guardia")
                page.locator("#id_last_name").fill("Ficticio UI")
                page.locator("#id_role").select_option("guard")
                page.locator("#id_password1").fill(password)
                page.locator("#id_password2").fill(password)
                page.get_by_role("button", name="Guardar cambios").click()
                expect(page).to_have_url(BASE + "/usuarios/")
                row = page.get_by_role("row").filter(has_text=username)
                row.get_by_role("link", name="Editar").click()
                page.locator("#id_is_active").uncheck()
                page.get_by_role("button", name="Guardar cambios").click()
                expect(page.get_by_role("row").filter(has_text=username)).to_contain_text("Desactivado")
                page.goto(BASE + "/historial/?action=user_updated")
                expect(page.get_by_role("table")).to_contain_text(username)
            page.get_by_role("button", name="Salir").click()
            expect(page).to_have_url(BASE + "/acceso/")
            login("guard")
            expect(page.get_by_role("heading", name="Mi puesto de supervisión")).to_be_visible()
            expect(page.get_by_role("link", name="Usuarios", exact=False)).to_have_count(0)
            capture("guardia")
            assert page.goto(BASE + "/usuarios/").status == 403
            expect(page.get_by_role("heading", name="Acceso restringido")).to_be_visible()
            page.get_by_role("button", name="Salir").click()
            assert not errors, errors
            assert not external, external
            results.append(
                {
                    "viewport": f"{width}x{height}",
                    "result": "ok",
                    "external_page_requests": external,
                    "javascript_errors": errors,
                }
            )
            context.close()
        browser.close()
    report = {
        "browser": "Microsoft Edge",
        "version": version,
        "dataset": "Usuarios ficticios en parkvision_ui_review",
        "results": results,
        "ui_mutations": "crear usuario, desactivar, consultar auditoría",
    }
    (OUTPUT / "results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
