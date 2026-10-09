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
                            page.evaluate("""theme => {
                                const next = new Date();
                                const hour = next.getHours();
                                next.setHours(hour < 9 ? 9 : hour < 21 ? 21 : 33, 0, 0, 0);
                                localStorage.setItem('parkvision-theme-schedule',
                                    JSON.stringify({theme, until: next.getTime()}));
                            }""", theme)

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
                                report["viewports"].append({"width": width, "theme": theme, "result": "ok"})
                        page.goto(base + "/monitoreo/")
                        panel = page.locator("[data-analysis-panel]").first
                        expect(panel.locator("[data-analysis-label]")).to_have_text("Completado")
                        panel.get_by_role("button", name="Volver a analizar", exact=True).click()
                        expect(page.locator("[data-analysis-label]").first).to_have_text("En cola")
                        expect(page.locator("[data-analysis-meta]").first).to_contain_text(
                            "Análisis en espera"
                        )
                        expect(page.locator(".detection-overlay").first).to_have_attribute(
                            "data-box-count", "0"
                        )
                        page.get_by_role("button", name="Cancelar análisis", exact=True).first.click()
                        expect(page.locator("[data-analysis-label]").first).to_have_text("Cancelado")
                        page.goto(base + "/camaras/")
                        page.get_by_role("link", name="Editar", exact=True).first.click()
                        page.locator("#id_name").fill("Camara editada QA")
                        page.locator("#id_is_enabled").uncheck()
                        page.get_by_role("button", name="Guardar cambios").click()
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        page.get_by_role("button", name="Salir").click()
                        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                        capture("login-dark-mobile")
                        page.get_by_role("button", name="Activar modo claro").click()
                        page.reload()
                        expect(page.locator("html")).to_have_attribute("data-theme", "light")
                        login("video.guard")
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        expect(page.get_by_role("link", name="Agregar video")).to_have_count(0)
                        assert page.goto(base + "/camaras/nueva/").status == 403
                        page.get_by_role("button", name="Salir").click()
                        login("video.admin")
                        page.goto(base + "/camaras/")
                        page.get_by_role("link", name="Retirar", exact=True).first.click()
                        page.get_by_role("button", name="Retirar video", exact=True).click()
                        expect(page.locator(".source-row")).to_have_count(1)
                        context.close()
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
                            page.clock.set_fixed_time(datetime.fromisoformat(f"2026-10-08T{hour:02}:00:00-03:00"))
                            page.goto(base + "/acceso/")
                            expect(page.locator("html")).to_have_attribute("data-theme", theme)
                            for width in [1440, 320]:
                                page.set_viewport_size({"width": width, "height": 900})
                                capture(f"automatic-login-{theme}-{width}")
                            login("video.admin")
                            expect(page.locator("html")).to_have_attribute("data-theme", theme)
                            capture(f"automatic-dashboard-{theme}-320")
                            page.get_by_role("button", name="Salir").click()
                        automatic.close()
                        report["automatic_theme"] = "09:00 claro y 21:00 oscuro en acceso y panel; reloj America/Santiago"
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
