"""Isolated PostgreSQL/browser check for parking playback. Uses a local MP4 read-only."""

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
    from operations.models import DetectionFrame, ParkingZone, VideoAnalysis, VideoSource

    output = ROOT / "runtime/ui"
    output.mkdir(exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    try:
        password = secrets.token_urlsafe(24)
        admin = User.objects.create_user("parking.qa", password=password, role="admin")
        User.objects.create_user("parking.guard.qa", password=password, role="guard")
        source = VideoSource.objects.create(
            name="Cámara de prueba",
            video="videos/0920f296b9064dfda384b56b619bbf29.mp4",
            size=1,
            created_by=admin,
        )
        ParkingZone.objects.create(
            source=source,
            name="Visita A1",
            is_parking=True,
            is_visitor=True,
            visitor_limit_seconds=60,
            vertices=[[25, 25], [50, 25], [50, 70], [25, 70]],
        )
        bulk_one = ParkingZone.objects.create(source=source, name="QA borrar uno")
        bulk_two = ParkingZone.objects.create(source=source, name="QA borrar dos")
        analysis = VideoAnalysis.objects.create(source=source, status="completed", duration_ms=26000)
        DetectionFrame.objects.bulk_create(
            [
                DetectionFrame(
                    analysis=analysis,
                    timestamp_ms=ms,
                    boxes=[{"kind": "car", "label": "Auto", "confidence": 0.9, "xyxy": [0.3, 0.3, 0.4, 0.4]}]
                    if ms < 6000
                    else [],
                )
                for ms in range(0, 26000, 200)
            ]
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        environment = dict(
            os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LOCAL_HTTP="true"
        )
        with (output / "parking-server.log").open("w") as log:
            server = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "config.asgi:application",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--no-access-log",
                ],
                cwd=ROOT,
                env=environment,
                stdout=log,
                stderr=log,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for _ in range(60):
                try:
                    if urlopen(base + "/acceso/", timeout=1).status == 200:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("Server did not start")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 1100})
                page.add_init_script("""
                  window.parkingStrokes = [];
                  const originalStroke = CanvasRenderingContext2D.prototype.stroke;
                  CanvasRenderingContext2D.prototype.stroke = function(...args) {
                    if (this.canvas.matches('.parking-overlay')) window.parkingStrokes.push(this.strokeStyle);
                    return originalStroke.apply(this, args);
                  };
                """)
                errors = []
                documents = []
                page.on(
                    "request",
                    lambda request: (
                        documents.append(request.url) if request.resource_type == "document" else None
                    ),
                )
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base + "/acceso/")
                page.locator("#id_username").fill("parking.qa")
                page.locator("#id_password").fill(password)
                page.get_by_role("button", name="Ingresar al panel").click()
                page.goto(base + "/monitoreo/")
                page.locator("video").wait_for()
                page.wait_for_function("() => document.querySelector('video').readyState >= 2")
                expect(page.locator("main .section-tabs")).to_have_count(0)
                expect(page.locator('main a[href="/zonas/"]')).to_have_count(0)
                expect(page.locator('.sidebar a[href="/zonas/"]')).to_have_count(1)
                expect(page.locator('.sidebar a[href="/camaras/"]')).to_have_count(1)
                expect(page.locator('.sidebar a[href="/visitas/"]')).to_have_count(1)
                expect(page.locator("[data-detections-toggle]")).not_to_be_checked()
                expect(page.locator("[data-parking-observation]")).to_contain_text("sin evaluar")
                assert page.evaluate(
                    "!document.querySelector('.parking-overlay').getContext('2d').getImageData(0,0,document.querySelector('.parking-overlay').width,document.querySelector('.parking-overlay').height).data.some((v,i)=>i%4===3 && v)"
                ), "Unknown spaces drew a contour"
                page.evaluate("""() => {
                  window.originalVideo = document.querySelector('video');
                  window.originalCanvas = document.querySelector('.parking-overlay');
                  window.originalResume = document.querySelector('[data-parking-resume]');
                }""")
                document_count = len(documents)
                # Playback must work before creating any session, including the native play control.
                expect(page.locator(".parking-options")).not_to_have_attribute("open", "")
                page.locator("[data-parking-play]").click()
                page.wait_for_function(
                    "() => !document.querySelector('video').paused && document.querySelector('video').currentTime > .3"
                )
                expect(page.locator("[data-parking-clock]")).to_have_text("00:00:00")
                page.locator("[data-parking-play]").click()
                page.locator("video").evaluate("v => v.currentTime = 2")
                page.wait_for_function("() => !document.querySelector('video').seeking")
                page.locator("video").evaluate("v => v.play()")
                page.wait_for_function(
                    "() => !document.querySelector('video').paused && document.querySelector('video').currentTime > 2.3"
                )
                page.locator("video").evaluate("v => v.pause()")
                assert page.request.get(base + f"/monitoreo/{source.pk}/estado/").json()["run"] is None, (
                    "Viewing video created a monitoring session"
                )
                page.locator("[data-parking-resume]").click()
                expect(page.locator("[data-parking-origin]")).to_contain_text("Detección MP4")
                page.wait_for_function("() => !document.querySelector('video').paused")
                page.locator("video").evaluate("v => v.pause()")
                page.locator(".parking-options summary").click()
                page.locator("#parking-mode").select_option("manual")
                page.locator("[data-parking-create]").click()
                expect(page.locator("[data-parking-origin]")).to_contain_text("PRUEBA MANUAL")
                assert len(documents) == document_count, "Creating session navigated the document"
                assert page.evaluate(
                    "originalVideo === document.querySelector('video') && originalCanvas === document.querySelector('.parking-overlay') && originalResume === document.querySelector('[data-parking-resume]')"
                ), "Creating session replaced stable elements"
                page.get_by_role("button", name="Simular entrada", exact=True).click()
                expect(page.locator(".space-state")).to_contain_text("Ocupado")
                page.locator("[data-parking-resume]").click()
                expect(page.locator("[data-parking-alerts]")).to_contain_text(
                    "plazo de visita alcanzado", timeout=15000
                )
                page.evaluate("""() => {
                  window.canvasResizes = 0; window.controlChanges = 0;
                  window.originalAlert = document.querySelector('[data-parking-alerts] a');
                  window.sizeObserver = new MutationObserver(items => window.canvasResizes += items.length);
                  window.sizeObserver.observe(originalCanvas, {attributes:true, attributeFilter:['width','height']});
                  window.controlObserver = new MutationObserver(items => window.controlChanges += items.length);
                  window.controlObserver.observe(originalResume, {attributes:true, attributeFilter:['disabled']});
                  originalResume.focus({preventScroll:true});
                }""")
                page.wait_for_timeout(1700)
                assert page.evaluate("canvasResizes === 0 && controlChanges === 0"), (
                    "Background sync resized canvas or toggled controls"
                )
                assert page.evaluate(
                    "document.activeElement === originalResume && originalAlert === document.querySelector('[data-parking-alerts] a')"
                ), "Background sync lost focus or replaced alert"
                assert len(documents) == document_count, "Background sync navigated the document"
                stability = {
                    "automatic_document_navigations": len(documents) - document_count,
                    "canvas_resizes_during_sync": page.evaluate("canvasResizes"),
                    "control_disables_during_sync": page.evaluate("controlChanges"),
                    "focus_and_alert_node_preserved": True,
                }
                page.locator("video").evaluate("(v) => v.pause()")
                page.wait_for_timeout(900)
                clock = page.locator("[data-parking-clock]").inner_text()
                page.wait_for_timeout(1200)
                assert page.locator("[data-parking-clock]").inner_text() == clock, "Pause advanced clock"
                page.locator("video").evaluate("(v) => { v.currentTime = 12; }")
                expect(page.locator("[data-parking-notice]")).to_contain_text("Estás revisando la grabación")
                page.wait_for_timeout(700)
                assert page.locator("[data-parking-clock]").inner_text() == clock, "Seek advanced clock"
                contour_colors = page.evaluate("parkingStrokes")
                page.reload()
                expect(page.locator("[data-parking-clock]")).to_have_text(clock)
                expect(page.locator(".space-state")).to_contain_text("Ocupado")
                page.get_by_role("button", name="Simular salida", exact=True).click()
                expect(page.locator(".space-state")).to_contain_text("Libre")
                page.locator("[data-parking-resume]").click()
                page.locator("video").evaluate("(v)=>v.pause()")
                contour_colors += page.evaluate("parkingStrokes")
                assert set(contour_colors) == {"#37ef9b", "#ff6669"}, "Mixed parking contour colors"
                page.locator(".parking-options summary").click()
                page.locator("#parking-mode").select_option("detection")
                page.locator("[data-parking-create]").click()
                expect(page.locator("[data-parking-origin]")).to_contain_text("Detección MP4")
                page.locator("[data-parking-resume]").click()
                expect(page.locator(".space-state")).to_contain_text("Ocupado", timeout=10000)
                expect(page.get_by_role("button", name="Simular entrada", exact=True)).to_have_count(0)
                page.locator("video").evaluate("(v)=>v.pause()")
                expect(page.locator(".detection-overlay")).to_have_attribute("data-box-count", "0")
                page.locator(".analysis-disclosure summary").click()
                page.locator("[data-detections-toggle]").check()
                expect(page.locator(".detection-overlay")).to_have_attribute("data-box-count", "1")
                page.locator(".analysis-disclosure summary").click()
                expect(page.locator(".detection-overlay")).to_have_attribute("data-box-count", "0")
                for width in (1440, 390, 320):
                    page.set_viewport_size({"width": width, "height": 1100})
                    for theme in ("light", "dark"):
                        page.locator(".parking-options").evaluate("el => el.open = false")
                        page.evaluate("(theme)=>document.documentElement.dataset.theme=theme", theme)
                        page.wait_for_timeout(200)
                        page.evaluate("window.scrollTo(0,0); document.activeElement?.blur()")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                            f"Overflow {width} {theme}"
                        )
                        page.screenshot(path=str(output / f"parking-{width}-{theme}.png"), full_page=True)
                page.goto(base + "/alertas/estacionamientos/")
                expect(page.get_by_role("button", name="Reconocer alerta")).to_have_count(1)
                page.get_by_role("button", name="Reconocer alerta").click()
                expect(page.get_by_text("Reconocida por", exact=False)).to_be_visible()
                page.goto(base + "/zonas/")
                expect(page.locator("[data-zone-selection-submit]")).to_be_disabled()
                page.locator("[data-zone-select-all]").check()
                expect(page.locator("[data-zone-selection-count]")).to_have_text("3 zonas seleccionadas")
                page.locator("[data-zone-selection-clear]").click()
                expect(page.locator("[data-zone-selection-submit]")).to_be_disabled()
                for pk in [bulk_one.pk, bulk_two.pk]:
                    page.locator(f'[data-zone-select][value="{pk}"]').check()
                expect(page.locator("[data-zone-selection-count]")).to_have_text("2 zonas seleccionadas")
                for width in (1440, 390, 320):
                    page.set_viewport_size({"width": width, "height": 1100})
                    for theme in ("light", "dark"):
                        page.evaluate("(theme)=>document.documentElement.dataset.theme=theme", theme)
                        page.wait_for_timeout(350)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        page.screenshot(
                            path=str(output / f"zone-selection-{width}-{theme}.png"), full_page=True
                        )
                page.locator("[data-zone-selection-submit]").click()
                expect(page.get_by_role("heading", name="Eliminar 2 zonas seleccionadas")).to_be_visible()
                expect(page.locator(".zone-delete-names li")).to_have_count(2)
                expect(page.locator('[name="confirm_delete"]')).not_to_be_checked()
                page.get_by_role("link", name="Cancelar y conservar las zonas").click()
                expect(page.locator("[data-zone-row]")).to_have_count(3)
                for pk in [bulk_one.pk, bulk_two.pk]:
                    page.locator(f'[data-zone-select][value="{pk}"]').check()
                page.locator("[data-zone-selection-submit]").click()
                for width in (1440, 390, 320):
                    page.set_viewport_size({"width": width, "height": 1100})
                    for theme in ("light", "dark"):
                        page.evaluate("(theme)=>document.documentElement.dataset.theme=theme", theme)
                        page.wait_for_timeout(350)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        page.screenshot(
                            path=str(output / f"zone-bulk-confirm-{width}-{theme}.png"), full_page=True
                        )
                page.locator('[name="confirm_delete"]').check()
                page.get_by_role("button", name="Sí, eliminar 2 zonas y su historial").click()
                expect(page.locator("[data-zone-row]")).to_have_count(1)
                expect(page.locator("[data-zone-row]")).to_contain_text("Visita A1")
                page.context.clear_cookies()
                page.goto(base + "/acceso/")
                page.locator("#id_username").fill("parking.guard.qa")
                page.locator("#id_password").fill(password)
                page.get_by_role("button", name="Ingresar al panel").click()
                page.goto(base + "/zonas/")
                page.get_by_role("link", name="Cambiar límite de visitas").click()
                expect(page.locator("#id_visitor_duration")).to_have_value("1")
                expect(page.locator("#id_visitor_unit")).to_have_value("minutes")
                page.locator("#id_visitor_duration").fill("2")
                page.locator("#id_visitor_unit").select_option("hours")
                page.get_by_role("button", name="Guardar límite").click()
                expect(page.get_by_text("Límite guardado.", exact=False)).to_be_visible()
                page.get_by_role("link", name="Cambiar límite de visitas").click()
                expect(page.locator("#id_visitor_duration")).to_have_value("2")
                expect(page.locator("#id_visitor_unit")).to_have_value("hours")
                for width in (1440, 390, 320):
                    page.set_viewport_size({"width": width, "height": 1100})
                    for theme in ("light", "dark"):
                        page.evaluate("(theme)=>document.documentElement.dataset.theme=theme", theme)
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                        page.wait_for_timeout(350)
                        page.screenshot(
                            path=str(output / f"visitor-limit-{width}-{theme}.png"), full_page=True
                        )
                assert not errors, errors
                (output / "parking-results.json").write_text(
                    json.dumps(
                        {
                            "browser": browser.version,
                            "checks": [
                                "playback without session and after seeking",
                                "one action automatic monitoring",
                                "guard changes visit limit in minutes/hours",
                                "bulk zone selection, cancel, confirmed deletion preserves unselected zone",
                                "manual entry/exit",
                                "accelerated expiry",
                                "pause",
                                "seek",
                                "reload",
                                "detection debounce",
                                "global persistent alert",
                                "acknowledgement",
                                "1440/390/320 light/dark",
                            ],
                            "javascript_errors": errors,
                            "stability": stability,
                            "contours": "only green/red; unknown has no outline; YOLO diagnostic hidden normally",
                        },
                        indent=2,
                    ),
                    encoding="utf8",
                )
                browser.close()
    finally:
        if server:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)


if __name__ == "__main__":
    main()
