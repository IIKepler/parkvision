"""Run with manage.py test scripts.check_three_camera_ui on the local Edge/PostgreSQL setup."""

import io
import os
import re
import secrets
import socket
import subprocess
import sys
import sysconfig
import tempfile
import threading
import time
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.db import connection
from django.test import override_settings
from PIL import Image
from playwright.sync_api import expect, sync_playwright

from accounts.models import User
from operations.live_worker import LOCK_ID
from operations.management.commands.runlocal import processor_running, stop_child
from operations.models import Installation


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class ThreeCameraBrowserTest(StaticLiveServerTestCase):
    def test_live_channels_and_responsive_layout(self):
        colors = ("red", "lime", "blue", "white")
        pictures = {}
        for color in colors:
            buffer = io.BytesIO()
            Image.new("RGB", (240, 135), color).save(buffer, "JPEG")
            pictures["/" + color] = buffer.getvalue()

        class CameraHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.end_headers()
                try:
                    while True:
                        jpeg = pictures[self.path]
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
                        self.wfile.flush()
                        time.sleep(0.08)
                except OSError:
                    pass

            def log_message(self, *args):
                pass

        Installation.objects.get_or_create(pk=1)
        user = User.objects.create_user("mosaic.qa", role="admin")
        self.client.force_login(user)
        host = socket.gethostbyname(socket.gethostname())
        with (
            tempfile.TemporaryDirectory() as tmp,
            override_settings(LIVE_CACHE_ROOT=Path(tmp)),
            ThreadingHTTPServer((host, 0), CameraHandler) as server,
            ExitStack() as stack,
        ):
            threading.Thread(target=server.serve_forever, daemon=True).start()
            # Optional integration with the real standalone model, on this test machine only.
            model = os.getenv("PARKVISION_QA_ONNX_MODEL")
            worker_env = dict(
                os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LIVE_CACHE_ROOT=tmp
            )
            if model:
                with socket.socket() as probe:
                    probe.bind(("127.0.0.1", 0))
                    port = probe.getsockname()[1]
                origin = f"http://127.0.0.1:{port}"
                token = secrets.token_urlsafe(32)
                worker_env.update(
                    PARKVISION_LIVE_INFERENCE="remote",
                    PARKVISION_ONNX_URL=origin,
                    PARKVISION_ONNX_TOKEN=token,
                    PARKVISION_MODEL_PATH=str(Path(tmp) / "absent.pt"),
                )

                def start_api():
                    child = subprocess.Popen(
                        [
                            sys.executable,
                            "-m",
                            "uvicorn",
                            "inference_service.api:app",
                            "--port",
                            str(port),
                            "--no-access-log",
                            "--log-level",
                            "warning",
                        ],
                        cwd=settings.BASE_DIR,
                        env=dict(os.environ, PARKVISION_ONNX_TOKEN=token, PARKVISION_ONNX_MODEL=model),
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    )
                    stack.callback(stop_child, child)
                    for _ in range(100):
                        if child.poll() is not None:
                            self.fail("El servicio ONNX terminó antes de estar listo.")
                        try:
                            with urlopen(origin + "/health", timeout=1) as response:
                                self.assertEqual(response.status, 200)
                            return child
                        except OSError:
                            time.sleep(0.1)
                    self.fail("El servicio ONNX no estuvo disponible.")

                api = start_api()
            worker = subprocess.Popen(
                [sys.executable, "manage.py", "monitor_live_camera"],
                cwd=settings.BASE_DIR,
                env=worker_env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            try:
                for _ in range(100):
                    if processor_running(LOCK_ID):
                        break
                    time.sleep(0.1)
                else:
                    self.fail("El worker no tomó el bloqueo de la base aislada.")
                pw = stack.enter_context(sync_playwright())
                browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width": 1440, "height": 900})
                errors = []
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.context.add_cookies(
                    [
                        {
                            "name": settings.SESSION_COOKIE_NAME,
                            "value": self.client.cookies[settings.SESSION_COOKIE_NAME].value,
                            "url": self.live_server_url,
                        }
                    ]
                )
                page.goto(self.live_server_url + "/monitoreo/vivo/")
                expect(page.get_by_role("heading", name="Monitoreo", exact=True)).to_be_visible()
                cards = page.locator(".live-camera-card")
                expect(cards).to_have_count(0)
                for index, color in enumerate(colors):
                    add_camera = page.get_by_text("Añadir cámara", exact=True)
                    expect(add_camera).to_be_visible()
                    add_camera.click()
                    page.locator(".live-camera-add input[name=endpoint]").fill(
                        f"{host}:{server.server_port}/{color}"
                    )
                    page.get_by_text("Guardar cámara", exact=True).click()
                    expect(cards).to_have_count(index + 1)
                    cards.nth(index).get_by_text("Conectar cámara", exact=True).click()
                    expect(cards.nth(index).locator("[data-live-image], [data-channel-image]")).to_be_visible(
                        timeout=20000
                    )
                expect(page.get_by_text("Añadir cámara", exact=True)).to_have_count(0)
                expect(page.locator("[data-live-image]")).to_be_visible(timeout=20000)
                for canvas in page.locator("[data-channel-image]").all():
                    expect(canvas).to_be_visible(timeout=20000)
                cards.first.get_by_role("button", name="Activar análisis").click()
                for card in cards.all():
                    expect(card.locator("[data-live-counts], [data-channel-counts]")).to_have_text(
                        "Personas: 0 · Vehículos: 0", timeout=90000
                    )
                if os.getenv("PARKVISION_QA_TRAFFIC"):
                    requests = []

                    def record(request):
                        if "/monitoreo/vivo/" in request.url:
                            requests.append(request.url)

                    page.on("request", record)
                    page.evaluate("""() => {
                      window.framesSeen = new Set();
                      window.draws = [0,0,0];
                      const labels = [...document.querySelectorAll('[data-channel-image]')];
                      const draw = CanvasRenderingContext2D.prototype.drawImage;
                      CanvasRenderingContext2D.prototype.drawImage = function(...args) {
                        const i = labels.indexOf(this.canvas);
                        if (i >= 0) window.draws[i]++;
                        return draw.apply(this,args);
                      };
                      window.samples = setInterval(() => {
                        const img = document.querySelector('[data-live-image]');
                        if (img && !img.hidden) window.framesSeen.add(img.dataset.frameKey);
                      }, 16);
                    }""")
                    page.wait_for_timeout(15000)
                    stats = page.evaluate("() => {clearInterval(samples);return [framesSeen.size,...draws]}")
                    page.remove_listener("request", record)
                    print("15s GETs", len(requests), "primary unique / secondary paints", stats, flush=True)
                    self.assertTrue(all(stats))
                # A cached viewer reads the card URL directly and only decodes JPEG.
                for card in cards.all()[1:]:
                    mime = card.evaluate("""async card => {
                        const response = await fetch(card.dataset.frameUrl, {cache: 'no-store'});
                        const blob = await response.blob();
                        if (blob.type === 'image/jpeg') (await createImageBitmap(blob)).close();
                        return blob.type;
                    }""")
                    self.assertEqual(mime, "image/jpeg")
                for index, canvas in enumerate(page.locator("[data-channel-image]").all(), 1):
                    rgb = canvas.evaluate("(c) => [...c.getContext('2d').getImageData(0,0,1,1).data]")
                    if index == 3:
                        self.assertTrue(all(value > 245 for value in rgb[:3]))
                    else:
                        self.assertGreater(rgb[index], 245)
                for width, columns in ((1440, 2), (390, 1)):
                    page.set_viewport_size({"width": width, "height": 900})
                    positions = cards.evaluate_all(
                        "(cards) => cards.map(c => Math.round(c.getBoundingClientRect().x))"
                    )
                    self.assertEqual(len(set(positions)), columns)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                # Switch just one MJPEG feed to the reference image bundled with the detector.
                bus = Path(sysconfig.get_path("purelib")) / "ultralytics" / "assets" / "bus.jpg"
                pictures["/lime"] = bus.read_bytes()
                positive = re.compile(r"Personas: [1-9]\d* · Vehículos: [1-9]\d*")
                expect(cards.nth(1).locator("[data-channel-counts]")).to_have_text(positive, timeout=30000)
                has_vehicle_box = (
                    cards.nth(1)
                    .locator("canvas")
                    .evaluate("""canvas => {
                    const {width, height} = canvas;
                    const pixels = canvas.getContext('2d').getImageData(0, 0, width, height).data;
                    for (let y = 0; y < height; y++) {
                        let run = 0;
                        for (let x = 0; x < width; x++) {
                            const i = (y * width + x) * 4;
                            const amber = pixels[i] === 255 && pixels[i + 1] === 206 && pixels[i + 2] === 98;
                            run = amber ? run + 1 : 0;
                            if (run >= 20) return true;
                        }
                    }
                    return false;
                }""")
                )
                self.assertTrue(has_vehicle_box, "Falta el borde de vehículo en el fotograma analizado.")
                expect(cards.nth(2).locator("[data-channel-counts]")).to_have_text(
                    "Personas: 0 · Vehículos: 0"
                )
                # All four feeds now contain the same known people and vehicle.
                for color in colors:
                    pictures["/" + color] = pictures["/lime"]
                for card in cards.all():
                    expect(card.locator("[data-live-counts], [data-channel-counts]")).to_have_text(
                        positive, timeout=30000
                    )
                if model:
                    stop_child(api)
                    for card in cards.all():
                        counts = card.locator("[data-live-counts], [data-channel-counts]")
                        expect(counts).to_have_text(
                            re.compile("Sin observación|Esperando análisis"), timeout=20000
                        )
                        expect(card.locator("[data-live-image], [data-channel-image]")).to_be_visible()
                    start_api()
                    for card in cards.all():
                        expect(card.locator("[data-live-counts], [data-channel-counts]")).to_have_text(
                            positive, timeout=30000
                        )
                cards.nth(1).get_by_text("Desconectar", exact=True).click()
                expect(cards.nth(1).locator("[data-channel-image]")).to_be_hidden()
                expect(cards.nth(2).locator("[data-channel-status]")).to_have_text("En vivo")
                expect(cards.nth(2).locator("[data-channel-counts]")).to_have_text(positive)
                cards.first.get_by_role("button", name="Desconectar").click()
                expect(cards.first.locator("[data-live-image]")).to_be_hidden()
                cards.nth(1).get_by_role("button", name="Conectar cámara").click()
                expect(cards.nth(1).locator("[data-channel-counts]")).to_have_text(positive, timeout=20000)
                page.reload()
                expect(cards.nth(1).locator("input[name=endpoint]")).to_have_value(
                    f"http://{host}:{server.server_port}/lime"
                )
                expect(cards.nth(2).locator("[data-channel-image]")).to_be_visible()
                self.assertEqual(errors, [])
                browser.close()
            finally:
                stop_child(worker)
                server.shutdown()
