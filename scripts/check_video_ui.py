"""QA con PostgreSQL separado, video sintetico y servidor ASGI temporal."""

import base64
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
OUTPUT = ROOT / "runtime" / "ui"


def main():
    import django
    from playwright.sync_api import expect, sync_playwright

    django.setup()
    from django.db import connection, connections, transaction
    from django.test.utils import setup_databases, teardown_databases

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import DetectionFrame, PresenceAlert, ProcessingAlert, VideoAnalysis, VideoSource
    from operations.zones_engine import claim_evaluation, evaluate

    OUTPUT.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"dataset": "MP4 sintetico; base PostgreSQL de prueba", "viewports": []}
    try:
        password = secrets.token_urlsafe(24)
        for name, role in [("video.admin", "admin"), ("video.guard", "guard")]:
            User.objects.create_user(name, password=password, role=role)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with tempfile.TemporaryDirectory(prefix="parkvision-video-qa-") as temporary:
            environment = dict(
                os.environ,
                POSTGRES_DB=connection.settings_dict["NAME"],
                PARKVISION_MEDIA_ROOT=temporary,
                PARKVISION_LOCAL_HTTP="true",
            )
            with (OUTPUT / "video-server.log").open("w", encoding="utf-8") as log:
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
                        "--no-proxy-headers",
                    ],
                    cwd=ROOT,
                    env=environment,
                    stdout=log,
                    stderr=log,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                for _ in range(60):
                    try:
                        with urlopen(base + "/acceso/", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("El servidor de QA no inicio; revisar runtime/ui/video-server.log")
                try:
                    with sync_playwright() as playwright:
                        browser = playwright.chromium.launch(channel="msedge", headless=True)
                        report["browser"] = browser.version
                        context = browser.new_context(viewport={"width": 1440, "height": 1000})
                        page = context.new_page()
                        page.set_default_timeout(15000)
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(base + "/acceso/")
                        recorded = page.evaluate("""async () => {
                            const mime = ['video/mp4;codecs=avc1.42001E', 'video/mp4'].find(
                                value => MediaRecorder.isTypeSupported(value));
                            if (!mime) throw new Error('El navegador no puede generar MP4 de prueba');
                            const canvas = document.createElement('canvas');
                            canvas.width = 640; canvas.height = 360;
                            const ctx = canvas.getContext('2d');
                            const stream = canvas.captureStream(24);
                            const recorder = new MediaRecorder(stream, {mimeType: mime});
                            const chunks = [];
                            recorder.ondataavailable = event => chunks.push(event.data);
                            const stopped = new Promise(resolve => recorder.onstop = resolve);
                            let frame = 0;
                            const draw = () => {
                                ctx.fillStyle = '#45634f'; ctx.fillRect(0, 0, 640, 360);
                                ctx.fillStyle = '#343a3e'; ctx.fillRect(20, 65, 600, 235);
                                ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3;
                                for (let x = 30; x < 620; x += 90) ctx.strokeRect(x, 80, 78, 80);
                                ctx.fillStyle = '#eab952'; ctx.fillRect(25 + frame % 500, 200, 80, 40);
                                ctx.fillStyle = '#ffffff'; ctx.font = '20px sans-serif';
                                ctx.fillText('VIDEO SINTETICO QA - SIN DATOS REALES', 24, 38);
                                frame += 5;
                            };
                            draw(); recorder.start();
                            const timer = setInterval(draw, 1000 / 24);
                            await new Promise(resolve => setTimeout(resolve, 2500));
                            recorder.stop(); await stopped; clearInterval(timer);
                            stream.getTracks().forEach(track => track.stop());
                            return await new Promise(resolve => {
                                const reader = new FileReader();
                                reader.onload = () => resolve(reader.result.split(',')[1]);
                                reader.readAsDataURL(new Blob(chunks, {type: 'video/mp4'}));
                            });
                        }""")
                        fixture = Path(temporary) / "synthetic.mp4"
                        fixture.write_bytes(base64.b64decode(recorded))

                        def login(username):
                            page.locator("#id_username").fill(username)
                            page.locator("#id_password").fill(password)
                            page.get_by_role("button", name="Ingresar al panel").click()
                            expect(page).to_have_url(base + "/")

                        def logout():
                            if not page.locator("[data-account-panel]").is_visible():
                                page.locator("[data-account-toggle]").click()
                            page.get_by_role("button", name="Cerrar sesión", exact=True).click()
                            expect(page).to_have_url(base + "/acceso/")

                        def capture(name):
                            page.evaluate(
                                "() => Promise.all(document.getAnimations().map(a => a.finished.catch(() => {})))"
                            )
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
                            page.screenshot(path=OUTPUT / f"video-{name}.png", full_page=True)

                        def wait_for_video(expression):
                            deadline = time.monotonic() + 15
                            while time.monotonic() < deadline:
                                if page.evaluate(expression):
                                    return
                                time.sleep(0.1)
                            raise AssertionError(expression)

                        def set_theme(theme):
                            page.evaluate(
                                """theme => {
                                const next = new Date();
                                const hour = next.getHours();
                                next.setHours(hour < 9 ? 9 : hour < 21 ? 21 : 33, 0, 0, 0);
                                localStorage.setItem('parkvision-theme-schedule',
                                    JSON.stringify({theme, until: next.getTime()}));
                            }""",
                                theme,
                            )

                        for width in [1440, 1024, 768, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                set_theme(theme)
                                page.goto(base + "/acceso/")
                                expect(page.get_by_role("heading", name="Iniciar sesión")).to_be_visible()
                                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                for selector in [
                                    "#id_username",
                                    "#id_password",
                                    ".access-submit",
                                    ".password-toggle",
                                    ".access-theme",
                                ]:
                                    target = page.locator(selector)
                                    assert target.bounding_box()["height"] >= 44
                                    assert (
                                        target.evaluate("e => parseFloat(getComputedStyle(e).fontSize)") >= 16
                                    )
                                page.get_by_role("button", name="Mostrar", exact=True).focus()
                                page.keyboard.press("Space")
                                expect(page.locator("#id_password")).to_have_attribute("type", "text")
                                page.get_by_role("button", name="Ocultar", exact=True).click()
                                expect(page.locator("#id_password")).to_have_attribute("type", "password")
                                assert page.locator(".access-brand img").evaluate(
                                    "e => e.complete && e.naturalWidth > 0"
                                )
                                capture(f"login-{theme}-{width}")
                        page.locator("#id_username").fill("qa.invalid")
                        page.locator("#id_password").fill("incorrect-password")
                        page.get_by_role("button", name="Ingresar al panel").click()
                        expect(page.locator("[data-login-errors]")).to_be_focused()
                        capture("login-error-mobile")
                        page.set_viewport_size({"width": 1440, "height": 1000})
                        login("video.admin")
                        account = page.locator("[data-account-panel]")
                        account_toggle = page.locator("[data-account-toggle]")
                        expect(account).to_be_hidden()
                        expect(page.get_by_role("button", name="Perfil", exact=True)).to_be_visible()
                        bounds = page.locator(".main-content").bounding_box()
                        account_toggle.focus()
                        page.keyboard.press("Enter")
                        expect(account).to_be_visible()
                        expect(account.get_by_role("heading", name="Perfil", exact=True)).to_be_visible()
                        expect(
                            account.get_by_role("button", name="Cerrar perfil", exact=True)
                        ).to_be_visible()
                        expect(account_toggle).to_have_attribute("aria-expanded", "true")
                        assert page.locator(".main-content").bounding_box() == bounds
                        page.keyboard.press("Escape")
                        expect(account).to_be_hidden()
                        expect(account_toggle).to_be_focused()
                        account_toggle.click()
                        page.locator("[data-account-close]").click()
                        expect(account).to_be_hidden()
                        expect(account_toggle).to_be_focused()
                        account_toggle.click()
                        page.locator(".page-heading h1").click()
                        expect(account).to_be_hidden()
                        account_toggle.click()
                        page.locator("[data-account-manage]").click()
                        expect(page).to_have_url(base + "/usuarios/")
                        account_toggle.click()
                        page.locator("[data-account-settings]").click()
                        expect(page).to_have_url(base + "/configuracion/")
                        initial = page.locator("html").get_attribute("data-theme")
                        theme_toggle = page.locator(".topbar-place [data-theme-toggle]")
                        expect(account).to_be_hidden()
                        expect(account.locator("[data-theme-toggle]")).to_have_count(0)
                        expect(theme_toggle).to_be_visible()
                        theme_toggle.focus()
                        page.keyboard.press("Space")
                        changed = "dark" if initial == "light" else "light"
                        expect(page.locator("html")).to_have_attribute("data-theme", changed)
                        expect(theme_toggle).to_be_focused()
                        expect(theme_toggle).to_have_attribute("aria-pressed", str(changed == "dark").lower())
                        expect(account).to_be_hidden()
                        account_toggle.click()
                        expect(account).to_be_visible()
                        page.locator("[data-notification-toggle]").click()
                        expect(account).to_be_hidden()
                        expect(page.locator("[data-notifications]")).to_be_visible()
                        account_toggle.click()
                        expect(page.locator("[data-notifications]")).to_be_hidden()
                        expect(account).to_be_visible()
                        page.reload()
                        expect(account).to_be_hidden()
                        expect(page.locator("html")).to_have_attribute("data-theme", changed)
                        for name in ["Acceso norte", "Estacionamiento sur"]:
                            page.goto(base + "/camaras/nueva/")
                            page.locator("#id_name").fill(name)
                            page.locator("#id_location").fill("Sector de prueba")
                            page.locator("#id_video").set_input_files(fixture)
                            page.get_by_role("button", name="Guardar video", exact=True).click()
                            expect(page).to_have_url(base + "/camaras/")

                        # Resultados sinteticos conocidos para verificar geometria y sincronizacion.
                        def seed_detections():
                            try:
                                for source in VideoSource.objects.all():
                                    job = VideoAnalysis.objects.create(
                                        source=source,
                                        status="completed",
                                        progress=100,
                                        duration_ms=2500,
                                        samples=13,
                                        model_name="fixture-UI",
                                        width=640,
                                        height=360,
                                    )
                                    DetectionFrame.objects.bulk_create(
                                        [
                                            DetectionFrame(
                                                analysis=job,
                                                timestamp_ms=ms,
                                                boxes=[]
                                                if ms == 600
                                                else [
                                                    {
                                                        "xyxy": [
                                                            0.1 + ms / 10000,
                                                            0.2,
                                                            0.35 + ms / 10000,
                                                            0.5,
                                                        ],
                                                        "label": "Auto QA",
                                                        "confidence": 0.91,
                                                        "class_id": 2,
                                                    }
                                                ],
                                            )
                                            for ms in range(0, 2500, 200)
                                        ]
                                    )
                            finally:
                                connections.close_all()

                        # Playwright ejecuta un event loop: el ORM usa un hilo independiente.
                        with ThreadPoolExecutor(max_workers=1) as executor:
                            executor.submit(seed_detections).result()
                        page.goto(base + "/zonas/nueva/")
                        page.locator("#id_source").select_option(label="Acceso norte")
                        page.locator("#id_name").fill("Zona QA sin sitio piloto")
                        page.locator("#id_threshold_seconds").fill("1")
                        page.locator("#id_rule").select_option("restricted_person")
                        expect(page.locator("#id_threshold_seconds")).to_have_value("5")
                        expect(page.locator("#id_threshold_seconds")).to_have_attribute("readonly", "")
                        page.locator("#id_rule").select_option("restricted_vehicle")
                        expect(page.locator("#id_threshold_seconds")).to_have_value("30")
                        page.locator("#id_rule").select_option("presence")
                        expect(page.locator("#id_threshold_seconds")).to_have_value("1")
                        expect(page.locator("#id_threshold_seconds")).to_be_editable()
                        wait_for_video("document.querySelector('video').readyState >= 2")
                        area = page.locator(".zone-stage canvas").bounding_box()
                        page.mouse.move(area["x"] + area["width"] * 0.05, area["y"] + area["height"] * 0.05)
                        page.mouse.down()
                        page.mouse.move(
                            area["x"] + area["width"] * 0.95, area["y"] + area["height"] * 0.95, steps=5
                        )
                        page.mouse.up()
                        assert float(page.locator("#id_width").input_value()) > 85
                        capture("zone-editor-desktop")
                        page.get_by_role("button", name="Guardar zona", exact=True).click()
                        expect(page).to_have_url(base + "/zonas/")

                        def process_zone_fixture():
                            try:
                                evaluation = claim_evaluation()
                                assert evaluation is not None
                                evaluate(evaluation)
                                return PresenceAlert.objects.get(evaluation=evaluation).pk
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            alert_id = executor.submit(process_zone_fixture).result()
                        page.goto(base + f"/alertas/{alert_id}/")
                        page.locator("#id_state").select_option("confirmed")
                        page.locator("#id_note").fill("Fixture QA: revisión de presencia en video sintético.")
                        page.get_by_role("button", name="Registrar revisión").click()
                        expect(page.locator(".zone-layout .badge")).to_have_text("Confirmada")
                        page.goto(base + "/reportes/")
                        report_row = page.locator(".source-row").filter(has_text="Acceso norte")
                        with page.expect_download() as download_info:
                            report_row.get_by_role("button", name="Exportar PDF").click()
                        download_info.value.save_as(OUTPUT / "zones-report.pdf")
                        from pypdf import PdfReader

                        pdf_text = "\n".join(
                            p.extract_text() for p in PdfReader(OUTPUT / "zones-report.pdf").pages
                        )
                        assert "Sin sitio piloto" in pdf_text and "Confirmada" in pdf_text
                        report["zones_alerts_pdf"] = (
                            "Zona dibujada, evaluación de fixture, revisión humana y PDF verificados"
                        )
                        # Polygon editing and historical alert geometry use synthetic detections only.
                        page.goto(base + "/zonas/nueva/")
                        page.locator("#id_source").select_option(label="Acceso norte")
                        page.locator("#id_name").fill("Polígono QA de perspectiva")
                        page.locator("#id_threshold_seconds").fill("1")
                        page.get_by_role("radio", name="Polígono", exact=True).check()
                        wait_for_video("document.querySelector('video').readyState >= 2")
                        canvas = page.locator(".zone-stage canvas")

                        def mark_point(x, y):
                            area = canvas.bounding_box()
                            page.mouse.click(
                                area["x"] + area["width"] * x / 100, area["y"] + area["height"] * y / 100
                            )

                        def polygon_points():
                            return json.loads(page.locator("#id_vertices").input_value())

                        # Open paths cannot be saved, even if they already have three vertices.
                        for x, y in [(5, 5), (95, 5), (90, 90)]:
                            mark_point(x, y)
                        page.get_by_role("button", name="Guardar zona", exact=True).click()
                        expect(page.locator("[data-polygon-error]")).to_be_visible()
                        expect(page).to_have_url(base + "/zonas/nueva/")
                        page.get_by_role("button", name="Deshacer último punto").click()
                        assert len(polygon_points()) == 2
                        for x, y in [(95, 60), (65, 90), (5, 90)]:
                            mark_point(x, y)
                        page.get_by_role("button", name="Cerrar figura", exact=True).click()
                        expect(page.locator("[data-polygon-status]")).to_contain_text("Contorno cerrado")
                        assert len(polygon_points()) == 5
                        area = canvas.bounding_box()
                        page.mouse.move(area["x"] + area["width"] * 0.95, area["y"] + area["height"] * 0.6)
                        page.mouse.down()
                        page.mouse.move(
                            area["x"] + area["width"] * 0.9, area["y"] + area["height"] * 0.6, steps=4
                        )
                        page.mouse.up()
                        assert abs(polygon_points()[2][0] - 90) < 0.5
                        page.get_by_text("Coordenadas de los puntos", exact=True).click()
                        page.get_by_role("spinbutton", name="Punto 3, X (%)", exact=True).fill("88")
                        assert polygon_points()[2][0] == 88
                        saved_points = polygon_points()
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            assert polygon_points() == saved_points
                            capture(f"polygon-editor-{width}")
                        page.get_by_role("button", name="Guardar zona", exact=True).click()
                        expect(page).to_have_url(base + "/zonas/")
                        row = page.locator(".source-row").filter(has_text="Polígono QA de perspectiva")
                        row.get_by_role("link", name="Editar", exact=True).click()
                        polygon_edit_url = page.url
                        expect(page.get_by_role("radio", name="Polígono", exact=True)).to_be_checked()
                        assert polygon_points() == saved_points
                        # Numeric-only creation, removal, reset and source changes remain usable.
                        page.get_by_role("button", name="Reiniciar trazado").click()
                        assert polygon_points() == []
                        page.get_by_text("Coordenadas de los puntos", exact=True).click()
                        for x, y in [(10, 10), (90, 10), (50, 90)]:
                            page.locator("#new-point-x").fill(str(x))
                            page.locator("#new-point-y").fill(str(y))
                            page.get_by_role("button", name="Añadir punto", exact=True).click()
                        page.get_by_role("button", name="Cerrar figura", exact=True).click()
                        page.get_by_role("button", name="Eliminar punto 2", exact=True).click()
                        expect(page.locator("[data-polygon-status]")).to_contain_text("Trazado abierto")
                        # Leaving without saving preserves the stored contour.
                        page.get_by_role("link", name="Volver a zonas").click()
                        page.goto(polygon_edit_url)
                        assert polygon_points() == saved_points
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                set_theme(theme)
                                page.reload()
                                wait_for_video("document.querySelector('video').readyState >= 2")
                                expect(canvas).to_have_attribute("data-shape", "polygon")
                                expect(canvas).to_have_attribute("data-point-count", "5")
                                assert canvas.evaluate(
                                    "c => c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i) => i%4===3 && v>0)"
                                )
                                capture(f"polygon-saved-{theme}-{width}")

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            polygon_alert_id = executor.submit(process_zone_fixture).result()
                        page.goto(base + f"/alertas/{polygon_alert_id}/")
                        expect(canvas).to_have_attribute("data-shape", "polygon")
                        assert (
                            page.locator("#zone-vertices").evaluate("e => JSON.parse(e.textContent)")
                            == saved_points
                        )
                        page.locator("#id_state").select_option("confirmed")
                        page.locator("#id_note").fill("Polígono sintético revisado.")
                        page.get_by_role("button", name="Registrar revisión").click()
                        page.goto(polygon_edit_url)
                        page.get_by_role("radio", name="Rectángulo", exact=True).check()
                        page.get_by_role("button", name="Guardar zona", exact=True).click()
                        expect(page).to_have_url(base + "/zonas/")
                        page.goto(base + f"/alertas/{polygon_alert_id}/")
                        expect(canvas).to_have_attribute("data-shape", "polygon")
                        assert (
                            page.locator("#zone-vertices").evaluate("e => JSON.parse(e.textContent)")
                            == saved_points
                        )
                        capture("polygon-historical-alert")
                        page.goto(base + "/reportes/")
                        report_row = page.locator(".source-row").filter(has_text="Acceso norte")
                        with page.expect_download() as polygon_pdf:
                            report_row.get_by_role("button", name="Exportar PDF").click()
                        polygon_pdf.value.save_as(OUTPUT / "polygon-zones-report.pdf")
                        polygon_text = "\n".join(
                            p.extract_text() for p in PdfReader(OUTPUT / "polygon-zones-report.pdf").pages
                        )
                        assert "Polígono (5 puntos)" in polygon_text and "Rectángulo" in polygon_text
                        page.goto(base + "/zonas/nueva/")
                        page.get_by_role("radio", name="Polígono", exact=True).check()
                        wait_for_video("document.querySelector('video').readyState >= 2")
                        mark_point(20, 20)
                        page.locator("#id_source").select_option(label="Estacionamiento sur")
                        assert polygon_points() == []
                        report["polygon_zones"] = (
                            "Trazado 5 puntos, cierre obligatorio, arrastre/coordenadas, deshacer/reiniciar, cancelación, cambio de fuente, persistencia, rectángulos, snapshots de alertas y PDF; 1440/390/320 claro/oscuro"
                        )
                        page.goto(base + "/zonas/")
                        deleted_zone = page.locator(".source-row").filter(
                            has_text="Polígono QA de perspectiva"
                        )
                        delete_link = deleted_zone.get_by_role("link", name="Eliminar zona", exact=True)
                        zone_delete_url = base + delete_link.get_attribute("href")
                        delete_link.focus()
                        page.keyboard.press("Enter")
                        expect(page).to_have_url(zone_delete_url)
                        zone_confirmation = page.get_by_role("checkbox", name="Entiendo que se perderá")
                        expect(zone_confirmation).not_to_be_checked()
                        expect(zone_confirmation).to_have_attribute("required", "")
                        expect(page.locator("form.stack-form")).to_contain_text("Esta acción es permanente")
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                set_theme(theme)
                                page.goto(base + "/zonas/")
                                capture(f"zone-delete-list-{theme}-{width}")
                                delete_link.click()
                                capture(f"zone-delete-confirm-{theme}-{width}")
                        page.get_by_role("link", name="Cancelar", exact=True).click()
                        expect(deleted_zone).to_be_visible()
                        assert page.request.get(base + f"/alertas/{polygon_alert_id}/").status == 200
                        delete_link.click()
                        zone_delete_button = page.get_by_role(
                            "button", name="Sí, eliminar zona y su historial"
                        )
                        zone_delete_button.click()
                        expect(page).to_have_url(zone_delete_url)
                        assert zone_confirmation.evaluate("e => e.validity.valueMissing")
                        expect(zone_delete_button).to_be_enabled()
                        response = page.request.post(
                            zone_delete_url,
                            form={
                                "csrfmiddlewaretoken": page.locator(
                                    'form.stack-form input[name="csrfmiddlewaretoken"]'
                                ).input_value()
                            },
                        )
                        assert response.status == 200 and "Debes confirmar" in response.text()
                        assert page.request.get(base + f"/alertas/{polygon_alert_id}/").status == 200
                        zone_confirmation.focus()
                        page.keyboard.press("Space")
                        expect(zone_confirmation).to_be_checked()
                        zone_delete_button.click()
                        expect(page).to_have_url(base + "/zonas/")
                        expect(deleted_zone).to_have_count(0)
                        expect(page.locator(".source-row")).to_have_count(1)
                        assert page.request.get(zone_delete_url).status == 404
                        assert page.request.get(base + f"/alertas/{polygon_alert_id}/").status == 404
                        assert page.request.get(base + f"/alertas/{alert_id}/").status == 200
                        page.goto(base + "/reportes/")
                        with page.expect_download() as after_delete_pdf:
                            report_row.get_by_role("button", name="Exportar PDF").click()
                        after_delete_pdf.value.save_as(OUTPUT / "zone-deleted-report.pdf")
                        after_text = "\n".join(
                            p.extract_text() for p in PdfReader(OUTPUT / "zone-deleted-report.pdf").pages
                        )
                        assert "Polígono QA de perspectiva" not in after_text
                        assert "Zona QA sin sitio piloto" in after_text
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(2)
                        wait_for_video(
                            "[...document.querySelectorAll('video')].every(v => v.readyState >= 2)"
                        )
                        report["confirmed_zone_deletion"] = (
                            "Confirmación por teclado, cancelar/POST sin confirmar conservan historial; "
                            "borrado aislado, PDF actualizado, cámara reproducible; "
                            "lista y confirmación 1440/390/320 claro/oscuro"
                        )
                        page.set_viewport_size({"width": 1440, "height": 1000})
                        # Operational notifications arrive away from the camera panel.
                        page.goto(base + "/configuracion/")
                        expect(page.locator("[data-alert-status]")).to_have_text("Sin alertas pendientes")
                        popup = page.locator("[data-notifications]")
                        toggle = page.locator("[data-notification-toggle]")
                        expect(popup).to_be_hidden()
                        expect(toggle).to_have_attribute("aria-expanded", "false")
                        assert (
                            page.locator(".main-shell").evaluate("e => getComputedStyle(e).paddingRight")
                            == "0px"
                        )
                        original_bounds = page.locator(".main-content").bounding_box()
                        toggle.focus()
                        page.keyboard.press("Enter")
                        expect(popup).to_be_visible()
                        expect(toggle).to_have_attribute("aria-expanded", "true")
                        assert page.locator(".main-content").bounding_box() == original_bounds
                        page.keyboard.press("Escape")
                        expect(popup).to_be_hidden()
                        expect(toggle).to_be_focused()
                        toggle.click()
                        page.get_by_role("heading", name="Configuración del recinto", exact=True).click()
                        expect(popup).to_be_hidden()
                        toggle.click()
                        page.evaluate("""() => {
                            window.qaTones = 0;
                            const original = AudioContext.prototype.createOscillator;
                            AudioContext.prototype.createOscillator = function(...args) {
                                window.qaTones += 1; return original.apply(this, args);
                            };
                        }""")
                        page.locator("[data-alert-sound]").check()
                        expect(page.locator("[data-sound-status]")).to_have_text("Sonido activo")
                        assert page.evaluate("window.qaTones") == 1
                        page.get_by_role("button", name="Cerrar avisos", exact=True).click()
                        expect(popup).to_be_hidden()
                        expect(toggle).to_be_focused()
                        page.locator("#id_name").focus()

                        def seed_failure():
                            try:
                                source = VideoSource.objects.first()
                                return VideoAnalysis.objects.create(
                                    source=source, status="failed", error="Error QA de decodificación"
                                ).pk
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            failure_id = executor.submit(seed_failure).result()
                        expect(page.locator("[data-alert-items]")).to_contain_text(
                            "Error QA de decodificación", timeout=15000
                        )
                        expect(page.locator("[data-alert-items] time")).to_be_visible()
                        expect(popup).to_be_visible()
                        expect(page.locator("#id_name")).to_be_focused()
                        expect(page.locator("[data-alert-badge]")).to_have_text("1")
                        assert page.evaluate("window.qaTones") == 1, "Los errores no deben sonar"
                        capture("notification-desktop")
                        page.get_by_role("button", name="Cerrar avisos", exact=True).click()
                        with page.expect_response(
                            lambda response: response.url.endswith("/alertas/novedades/")
                        ):
                            expect(popup).to_be_hidden()
                        expect(popup).to_be_hidden()
                        account_toggle.click()
                        expect(account).to_be_visible()

                        def seed_stall():
                            from datetime import timedelta

                            from django.utils import timezone

                            try:
                                job = VideoAnalysis.objects.create(
                                    source=VideoSource.objects.first(), status="queued"
                                )
                                VideoAnalysis.objects.filter(pk=job.pk).update(
                                    created_at=timezone.now() - timedelta(seconds=35)
                                )
                                return job.pk
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            stall_id = executor.submit(seed_stall).result()
                        expect(page.locator("[data-alert-items]")).to_contain_text(
                            "Procesamiento sin resultados", timeout=15000
                        )
                        expect(popup).to_be_visible()
                        expect(account).to_be_hidden()
                        expect(account_toggle).to_have_attribute("aria-expanded", "false")
                        assert page.evaluate("window.qaTones") == 2, (
                            "La alerta de procesamiento debe sonar una vez"
                        )
                        page.set_viewport_size({"width": 320, "height": 900})
                        capture("notification-mobile")
                        page.get_by_role("button", name="Cerrar avisos", exact=True).click()
                        expect(popup).to_be_hidden()
                        toggle.click()
                        expect(popup).to_be_visible()
                        page.set_viewport_size({"width": 1440, "height": 1000})

                        def remove_stall_fixture():
                            try:
                                with transaction.atomic():
                                    VideoAnalysis.objects.filter(pk=stall_id).update(status="cancelled")
                                    ProcessingAlert.objects.filter(analysis_id=stall_id).delete()
                                    VideoAnalysis.objects.filter(pk=stall_id).delete()
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            executor.submit(remove_stall_fixture).result()
                        expect(page.locator("[data-alert-items] article")).to_have_count(1, timeout=15000)
                        page.locator("[data-alert-items]").get_by_role("link", name="Revisar alerta").click()
                        page.get_by_role("button", name="Marcar como revisada").click()
                        expect(page.locator("[data-alert-items]")).to_be_empty()

                        def remove_failure_fixture():
                            try:
                                with transaction.atomic():
                                    VideoAnalysis.objects.filter(pk=failure_id).update(status="cancelled")
                                    ProcessingAlert.objects.filter(analysis_id=failure_id).delete()
                                    VideoAnalysis.objects.filter(pk=failure_id).delete()
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as executor:
                            executor.submit(remove_failure_fixture).result()
                        report["accessible_login_notifications"] = (
                            "Acceso por teclado, errores, temas, tamaños, avisos fuera de Monitoreo y audio selectivo verificados"
                        )
                        report["notification_overlay"] = (
                            "Sin columna reservada; abrir, cerrar, Escape, clic fuera, contador, apertura automática sin robar foco y sonido verificados"
                        )
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                set_theme(theme)
                                page.goto(base + "/monitoreo/")
                                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                expect(page.locator("video")).to_have_count(2)
                                wait_for_video(
                                    "[...document.querySelectorAll('video')].every(v => v.readyState >= 2 && v.videoWidth > 0 && !v.error)"
                                )
                                player = page.locator("video").first
                                player.evaluate("v => v.play()")
                                wait_for_video("document.querySelector('video').currentTime > 0.2")
                                player.evaluate("v => { v.pause(); v.currentTime = 1; }")
                                wait_for_video(
                                    "Math.abs(document.querySelector('video').currentTime - 1) < 0.25"
                                )
                                page.locator("[data-video-loop]").first.uncheck()
                                assert player.evaluate("v => !v.loop")
                                page.locator("[data-video-loop]").first.check()
                                assert player.evaluate("v => v.loop")
                                overlay = page.locator(".detection-overlay").first
                                expect(overlay).to_have_attribute("data-timestamp-ms", "1000")
                                expect(overlay).to_have_attribute("data-box-count", "1")
                                assert overlay.evaluate(
                                    "c => c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i) => i%4===3 && v>0)"
                                )
                                page.locator("[data-detections-toggle]").first.uncheck()
                                expect(overlay).to_have_attribute("data-box-count", "0")
                                page.locator("[data-detections-toggle]").first.check()
                                expect(overlay).to_have_attribute("data-box-count", "1")
                                player.evaluate("v => { v.currentTime = 0.65; }")
                                expect(overlay).to_have_attribute("data-box-count", "0")
                                player.evaluate("v => { v.currentTime = 1; }")
                                expect(overlay).to_have_attribute("data-timestamp-ms", "1000")
                                expect(overlay).to_have_attribute("data-box-count", "1")
                                capture(f"monitor-{theme}-{width}")
                                for route, name in [
                                    ("/", "dashboard"),
                                    ("/camaras/", "cameras"),
                                    ("/camaras/nueva/", "upload"),
                                    ("/usuarios/", "users"),
                                    ("/configuracion/", "settings"),
                                    ("/historial/", "history"),
                                    ("/zonas/", "zones"),
                                    ("/zonas/nueva/", "zone-editor"),
                                    ("/alertas/?state=", "alerts"),
                                    (f"/alertas/{alert_id}/", "alert-detail"),
                                    ("/reportes/", "reports"),
                                ]:
                                    assert page.goto(base + route).status == 200
                                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                    if not page.evaluate(
                                        "document.documentElement.scrollWidth <= innerWidth"
                                    ):
                                        page.screenshot(path=OUTPUT / "video-overflow.png", full_page=True)
                                        print(
                                            page.evaluate(
                                                "[...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth).map(e => ({tag: e.tagName, cls: e.className, right: e.getBoundingClientRect().right})).slice(0, 30)"
                                            )
                                        )
                                        raise AssertionError((route, width))
                                    if name in {
                                        "upload",
                                        "zone-editor",
                                        "zones",
                                        "alerts",
                                        "alert-detail",
                                        "reports",
                                        "dashboard",
                                    }:
                                        capture(f"{name}-{theme}-{width}")
                                    if name == "dashboard":
                                        expect(theme_toggle).to_be_visible()
                                        assert theme_toggle.bounding_box()["height"] >= 44
                                        theme_toggle.click()
                                        expect(page.locator("html")).to_have_attribute(
                                            "data-theme", "dark" if theme == "light" else "light"
                                        )
                                        theme_toggle.click()
                                        expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                        account_toggle.click()
                                        expect(account).to_be_visible()
                                        for target in account.locator("a, button").all():
                                            assert target.bounding_box()["height"] >= 44
                                        rect = account.bounding_box()
                                        assert rect["x"] >= 0 and rect["x"] + rect["width"] <= width
                                        capture(f"account-{theme}-{width}")
                                        page.locator("[data-account-close]").click()
                                        if width <= 800:
                                            page.locator(".menu-toggle").click()
                                            expect(page.locator("body")).to_have_class("menu-open")
                                            capture(f"navigation-{theme}-{width}")
                                            page.locator("[data-menu-close]").click()
                                            expect(page.locator(".menu-toggle")).to_have_attribute(
                                                "aria-expanded", "false"
                                            )
                                report["viewports"].append({"width": width, "theme": theme, "result": "ok"})
                        page.goto(base + "/monitoreo/")
                        panel = page.locator("[data-analysis-panel]").first
                        expect(panel.locator("[data-analysis-label]")).to_have_text("Completado")
                        status_url = base + panel.get_attribute("data-status-url")
                        held_status = []
                        page.route(status_url, lambda route: held_status.append(route))
                        with page.expect_request(lambda request: request.url == status_url):
                            panel.get_by_role("button", name="Volver a analizar", exact=True).click()
                        expect(
                            panel.get_by_role("button", name="Cancelar análisis", exact=True)
                        ).to_be_disabled()
                        assert held_status
                        held_status.pop().continue_()
                        page.unroute(status_url)
                        expect(page.locator("[data-analysis-label]").first).to_have_text("En cola")
                        expect(page.locator("[data-analysis-meta]").first).to_contain_text(
                            "Análisis en espera"
                        )
                        expect(page.locator(".detection-overlay").first).to_have_attribute(
                            "data-box-count", "0"
                        )
                        with page.expect_response(
                            lambda response: response.request.method == "POST" and "cancelar" in response.url
                        ) as cancelled:
                            panel.get_by_role("button", name="Cancelar análisis", exact=True).click()
                        assert cancelled.value.ok
                        expect(page.locator("[data-analysis-label]").first).to_have_text("Cancelado")
                        page.goto(base + "/camaras/")
                        page.locator(".source-row").filter(has_text="Acceso norte").get_by_role(
                            "link", name="Editar", exact=True
                        ).click()
                        page.locator("#id_name").fill("Camara editada QA")
                        page.locator("#id_is_enabled").uncheck()
                        page.get_by_role("button", name="Guardar cambios").click()
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        logout()
                        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                        capture("login-dark-mobile")
                        page.get_by_role("button", name="Activar modo claro").click()
                        page.reload()
                        expect(page.locator("html")).to_have_attribute("data-theme", "light")
                        login("video.guard")
                        expect(theme_toggle).to_be_visible()
                        account_toggle.click()
                        expect(account.locator("[data-account-manage]")).to_have_count(0)
                        expect(account.locator("[data-account-settings]")).to_have_count(0)
                        expect(account.get_by_role("link", name="Cambiar contraseña")).to_be_visible()
                        capture("account-guard-mobile")
                        page.locator("[data-account-close]").click()
                        for route in ["/usuarios/", "/configuracion/"]:
                            assert page.request.get(base + route).status == 403
                        assert page.request.get(zone_delete_url).status == 403
                        page.goto(base + "/zonas/")
                        expect(page.get_by_role("link", name="Eliminar zona", exact=True)).to_have_count(0)
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        expect(page.get_by_role("link", name="Agregar video")).to_have_count(0)
                        assert page.goto(base + "/camaras/nueva/").status == 403
                        logout()
                        login("video.admin")
                        page.goto(base + "/camaras/")
                        source_row = page.locator(".source-row").filter(has_text="Camara editada QA")
                        source_row.get_by_role("link", name="Eliminar", exact=True).click()
                        delete_url = page.url
                        expect(
                            page.get_by_role("heading", name="Eliminar cámara", exact=True)
                        ).to_be_visible()
                        expect(page.locator("form.stack-form")).to_contain_text("Esta acción es permanente")
                        confirmation = page.get_by_role("checkbox", name="Entiendo que se perderán")
                        expect(confirmation).not_to_be_checked()
                        expect(confirmation).to_have_attribute("required", "")
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                set_theme(theme)
                                page.reload()
                                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                capture(f"camera-delete-{theme}-{width}")
                        page.get_by_role("link", name="Cancelar", exact=True).click()
                        expect(page).to_have_url(base + "/camaras/")
                        expect(page.locator(".source-row")).to_have_count(2)
                        expect(source_row).to_be_visible()
                        assert page.request.get(base + f"/alertas/{alert_id}/").status == 200

                        source_row.get_by_role("link", name="Eliminar", exact=True).click()
                        delete_button = page.get_by_role(
                            "button", name="Sí, eliminar cámara y sus datos", exact=True
                        )
                        delete_requests = []

                        def track_delete(request):
                            if request.method == "POST" and request.url == delete_url:
                                delete_requests.append(request.url)

                        page.on("request", track_delete)
                        delete_button.click()
                        expect(page).to_have_url(delete_url)
                        assert confirmation.evaluate("e => e.validity.valueMissing")
                        expect(delete_button).to_be_enabled()
                        assert not delete_requests, "El checkbox debe impedir el POST sin confirmar"
                        page.remove_listener("request", track_delete)

                        # Comprobar tambien el servidor, sin depender de la validacion HTML.
                        response = page.request.post(
                            delete_url,
                            form={
                                "csrfmiddlewaretoken": page.locator(
                                    'form.stack-form input[name="csrfmiddlewaretoken"]'
                                ).input_value()
                            },
                        )
                        assert response.status == 200
                        assert "Debes confirmar" in response.text()
                        page.goto(base + "/camaras/")
                        expect(page.locator(".source-row")).to_have_count(2)
                        expect(source_row).to_be_visible()
                        assert page.request.get(base + f"/alertas/{alert_id}/").status == 200

                        source_row.get_by_role("link", name="Eliminar", exact=True).click()
                        confirmation.check()
                        delete_button.click()
                        expect(page).to_have_url(base + "/camaras/")
                        expect(page.locator(".source-row")).to_have_count(1)
                        expect(source_row).to_have_count(0)
                        expect(page.locator(".source-row h2")).to_have_text("Estacionamiento sur")
                        assert page.request.get(delete_url).status == 404
                        assert page.request.get(base + f"/alertas/{alert_id}/").status == 404
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        wait_for_video("document.querySelector('video').readyState >= 2")
                        report["confirmed_camera_deletion"] = (
                            "Cancelar y POST sin confirmar conservan fuentes y alerta revisada; "
                            "checkbox obligatorio; confirmacion elimina solo la fuente elegida; "
                            "otra fuente reproducible; claro/oscuro a 1440, 390 y 320 px"
                        )
                        context.close()
                        touch = browser.new_context(viewport={"width": 390, "height": 900}, has_touch=True)
                        page = touch.new_page()
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(base + "/acceso/")
                        login("video.admin")
                        page.goto(base + "/zonas/nueva/")
                        page.get_by_role("radio", name="Polígono", exact=True).check()
                        wait_for_video("document.querySelector('video').readyState >= 2")
                        page.locator(".zone-stage").evaluate("e => e.style.aspectRatio = '1 / 1'")
                        area = page.locator(".zone-stage canvas").bounding_box()
                        # A tap in the letterbox is not a vertex on the recorded frame.
                        page.touchscreen.tap(area["x"] + area["width"] / 2, area["y"] + 5)
                        assert polygon_points() == []
                        for x, y in [(0.15, 0.32), (0.85, 0.32), (0.5, 0.72), (0.15, 0.32)]:
                            page.touchscreen.tap(
                                area["x"] + area["width"] * x, area["y"] + area["height"] * y
                            )
                        expect(page.locator("[data-polygon-status]")).to_contain_text("Contorno cerrado")
                        assert len(polygon_points()) == 3
                        capture("polygon-touch-letterbox")
                        touch.close()
                        blocked = browser.new_context()
                        blocked.add_init_script(
                            "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('Blocked', 'SecurityError'); }});"
                        )
                        page = blocked.new_page()
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(base + "/acceso/")
                        initial_theme = page.locator("html").get_attribute("data-theme")
                        page.locator("[data-theme-toggle]").click()
                        expect(page.locator("html")).to_have_attribute(
                            "data-theme", "dark" if initial_theme == "light" else "light"
                        )
                        blocked.close()
                        automatic = browser.new_context(timezone_id="America/Santiago")
                        page = automatic.new_page()
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        for hour, theme in [(9, "light"), (21, "dark")]:
                            page.clock.set_fixed_time(
                                datetime.fromisoformat(f"2026-10-08T{hour:02}:00:00-03:00")
                            )
                            page.goto(base + "/acceso/")
                            expect(page.locator("html")).to_have_attribute("data-theme", theme)
                            for width in [1440, 320]:
                                page.set_viewport_size({"width": width, "height": 900})
                                capture(f"automatic-login-{theme}-{width}")
                            login("video.admin")
                            expect(page.locator("html")).to_have_attribute("data-theme", theme)
                            capture(f"automatic-dashboard-{theme}-320")
                            logout()
                        automatic.close()
                        report["automatic_theme"] = (
                            "09:00 claro y 21:00 oscuro en acceso y panel; reloj America/Santiago"
                        )
                        report["account_workspace"] = (
                            "Menú por teclado, Escape, clic fuera, cierre y foco; sin desplazar contenido; "
                            "permisos admin/guardia, rutas reales, logout POST, tema visible en barra superior, "
                            "etiquetas Perfil, teclado y persistencia sin abrir el perfil, "
                            "exclusión con avisos y apertura automática de alertas; claro/oscuro "
                            "a 1440, 390 y 320 px; navegación móvil verificada"
                        )
                        browser.close()
                        assert not errors, errors
                        report["javascript_errors"] = errors
                        report["playback_seek_loop_permissions_theme_storage"] = "ok"
                        report["analysis_overlay"] = (
                            "Fixture UI: geometria, seek, muestra vacia, toggle, cola y cancelacion verificados; no mide precision YOLO"
                        )
                finally:
                    stop_child(server)
                    server = None
    finally:
        if server is not None:
            stop_child(server)
        teardown_databases(database, verbosity=0)
    (OUTPUT / "video-results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
