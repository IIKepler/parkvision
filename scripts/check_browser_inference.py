"""Django test runner + Edge, isolated PostgreSQL, real YOLO26s and a public test image."""

import tempfile
import time
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import override_settings
from playwright.sync_api import sync_playwright

from accounts.models import User
from operations.live_state import payload
from operations.live_worker import SharedInference
from operations.models import Installation, LiveCamera, LiveSession, MonitorCamera
from operations.monitor_channels import read_frame


@override_settings(
    LIVE_INFERENCE="browser",
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class BrowserDetectorTest(StaticLiveServerTestCase):
    def test_wasm(self):
        self.check_engine(True)

    def test_browser(self):
        self.check_engine(False)

    def check_engine(self, cpu):
        import traceback

        from django.core.signals import got_request_exception

        errors = []

        def record(**kwargs):
            errors.append(traceback.format_exc())
            print(errors[-1][-1300:], flush=True)

        got_request_exception.connect(record)
        self.addCleanup(got_request_exception.disconnect, record)
        with tempfile.TemporaryDirectory() as d, override_settings(LIVE_CACHE_ROOT=Path(d)):
            Installation.objects.get_or_create(pk=1)
            user = User.objects.create_user("qa.browser", role="admin")
            self.client.force_login(user)
            camera = LiveCamera.objects.create(name="Principal", desired="running", generation=1)
            LiveSession.objects.create(camera=camera, generation=1, created_by=user, zones=[])
            others = [MonitorCamera.objects.create(slot=i, active=True, revision=1) for i in (2, 3)]
            jpeg = (settings.BASE_DIR / ".venv/Lib/site-packages/ultralytics/assets/bus.jpg").read_bytes()
            queue = SharedInference(None)
            from concurrent.futures import ThreadPoolExecutor

            from django.db import connections

            with ThreadPoolExecutor(max_workers=1) as db, sync_playwright() as pw:
                from contextlib import ExitStack

                with ExitStack() as cleanup:
                    cleanup.callback(lambda: db.submit(connections.close_all).result())
                    browser = pw.chromium.launch(
                        channel="msedge", headless=True, args=["--disable-webgpu"] if cpu else []
                    )
                    ctx = browser.new_context()
                    ctx.add_cookies(
                        [
                            dict(
                                name=settings.SESSION_COOKIE_NAME,
                                value=self.client.cookies[settings.SESSION_COOKIE_NAME].value,
                                url=self.live_server_url,
                            )
                        ]
                    )
                    if cpu:
                        # Exercise the browser CPU branch even if Edge offers a software GPU.
                        ctx.add_init_script("""const NativeWorker = window.Worker;
                            window.Worker = class extends NativeWorker {
                                constructor(url, options) {
                                    super(url.endsWith('/detector.mjs') ? url+'?cpu=1' : url, options);
                                }
                            };""")
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: print("JS", str(e)[:240]))
                    page.on("console", lambda m: print(m.type, m.text[:240]) if m.type == "error" else None)
                    page.on("response", lambda r: print(r.status, r.url) if r.status >= 400 else None)
                    page.goto(self.live_server_url)
                    start = time.monotonic()
                    n = 0
                    successful_frames = set()
                    last = ""
                    success = False
                    while time.monotonic() - start < 65:
                        n += 1
                        for slot, c in enumerate([camera, *others], 1):
                            queue.offer(slot, c, (n, time.time(), jpeg))
                        db.submit(queue.tick, True).result()
                        page.wait_for_timeout(45)
                        label = page.locator("[data-browser-engine]").inner_text()
                        if label != last:
                            print(label, flush=True)
                            last = label
                        if "no disponible" in label:
                            break
                        db.submit(camera.refresh_from_db).result()
                        boxes = db.submit(payload, camera).result()["boxes"] or []
                        if any(b["kind"] == "bus" for b in boxes) and all(
                            read_frame(c, True, metadata_only=True) for c in others
                        ):
                            if (
                                page.locator(".vehicles strong").count()
                                and page.locator(".vehicles strong").inner_text() == "1"
                            ):
                                successful_frames.add(camera.result_seq)
                                if len(successful_frames) < 3:
                                    continue
                                print(
                                    "Three views, one vehicle",
                                    [(b["kind"], b["confidence"]) for b in boxes],
                                    flush=True,
                                )
                                success = True
                                break
                    self.assertIsNone(queue.process)
                    self.assertTrue(success, last)
                    self.assertFalse(errors)
                    if cpu:
                        self.assertIn("WebAssembly", last)
                    browser.close()
            queue.stop()
            time.sleep(3.1)
            self.assertFalse(payload(camera)["observed"])
