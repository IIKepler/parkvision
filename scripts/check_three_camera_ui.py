"""Run with manage.py test scripts.check_three_camera_ui on the local Edge/PostgreSQL setup."""

import io
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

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
                jpeg = pictures[self.path]
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.end_headers()
                try:
                    while True:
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
            worker = subprocess.Popen(
                [sys.executable, "manage.py", "monitor_live_camera"],
                cwd=settings.BASE_DIR,
                env=dict(
                    os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LIVE_CACHE_ROOT=tmp
                ),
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
                cards.nth(1).get_by_text("Desconectar", exact=True).click()
                expect(cards.nth(1).locator("[data-channel-image]")).to_be_hidden()
                expect(cards.nth(2).locator("[data-channel-status]")).to_have_text("En vivo")
                expect(page.locator("[data-live-image]")).to_be_visible()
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
