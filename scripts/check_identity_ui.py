"""Visual identity QA against real routes in isolated PostgreSQL; no operational writes."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    import django

    django.setup()
    from django.db import connection, connections
    from django.test.utils import setup_databases, teardown_databases
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import ParkingZone, VideoSource

    output = ROOT / "runtime/ui/identity"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"pages": [], "errors": []}
    try:
        password = secrets.token_urlsafe(24)
        admin = User.objects.create_user("identity.admin", password=password, role="admin")
        User.objects.create_user("identity.guard", password=password, role="guard")
        source = VideoSource.objects.create(
            name="Cámara QA", video="videos/identity-not-a-real-video.mp4", size=1, created_by=admin
        )
        zone = ParkingZone.objects.create(source=source, name="Visita QA", is_parking=True, is_visitor=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        environment = dict(os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LOCAL_HTTP="true")
        with (output / "server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "config.asgi:application", "--host", "127.0.0.1",
                 "--port", str(port), "--no-access-log"], cwd=ROOT, env=environment,
                stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for _ in range(60):
                try:
                    if urlopen(base + "/acceso/", timeout=1).status == 200:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("QA server did not start")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                for role in ["admin", "guard"]:
                    context = browser.new_context()
                    page = context.new_page()
                    page.on("pageerror", lambda error: report["errors"].append(str(error)))
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill("identity." + role)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    expect(page).to_have_url(base + "/")
                    routes = ["/", "/monitoreo/", "/camaras/", "/zonas/", "/visitas/", "/alertas/",
                              "/alertas/estacionamientos/", "/alertas/procesamiento/", "/reportes/",
                              "/historial/", "/mi-cuenta/clave/", f"/zonas/{zone.pk}/limite-visitas/"]
                    if role == "admin":
                        routes += ["/usuarios/", "/usuarios/nuevo/", "/configuracion/", "/camaras/nueva/",
                                   f"/camaras/{source.pk}/editar/", f"/camaras/{source.pk}/retirar/",
                                   "/zonas/nueva/", f"/zonas/{zone.pk}/eliminar/"]
                    for width in [1440, 768, 390]:
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ["light", "dark"]:
                            page.evaluate("""theme => {
                              const next = new Date(); const hour = next.getHours();
                              next.setHours(hour < 9 ? 9 : hour < 21 ? 21 : 33,0,0,0);
                              localStorage.setItem('parkvision-theme-schedule',JSON.stringify({theme,until:next.getTime()}));
                            }""", theme)
                            for index, route in enumerate(routes):
                                assert page.goto(base + route).status == 200, route
                                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (role, width, theme, route)
                                assert page.locator('link[href*="identity."]').count() == 1
                                # Check rendered text contrast, including primary buttons in both themes.
                                assert page.evaluate("""() => {
                                  const lum = color => {const c=color.match(/[\\d.]+/g).slice(0,3).map(Number).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});return c[0]*.2126+c[1]*.7152+c[2]*.0722};
                                  const ratio=(a,b)=>(Math.max(a,b)+.05)/(Math.min(a,b)+.05);
                                  const root=getComputedStyle(document.documentElement);
                                  const probe=document.createElement('span');document.body.append(probe);
                                  const value=token=>{probe.style.color=root.getPropertyValue(token);return lum(getComputedStyle(probe).color)};
                                  const ok=[['--text','--bg'],['--text','--panel'],['--muted','--bg'],['--muted','--panel'],['--on-primary','--primary']].every(([a,b])=>ratio(value(a),value(b))>=4.5);
                                  probe.remove();return ok;
                                }"""), (theme, route, "contrast")
                                page.screenshot(path=output / f"{role}-{theme}-{width}-{index}.png", full_page=True)
                                report["pages"].append([role, theme, width, route])
                            page.locator("[data-account-toggle]").click()
                            expect(page.locator("[data-account-panel]")).to_be_visible()
                            page.keyboard.press("Escape")
                            expect(page.locator("[data-account-toggle]")).to_be_focused()
                    context.close()
                browser.close()
        assert not report["errors"], report["errors"]
        (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Identity QA: {len(report['pages'])} route/theme/viewport/role checks passed; no JS errors")
    finally:
        if server is not None:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)


if __name__ == "__main__":
    main()
