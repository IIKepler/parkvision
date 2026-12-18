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
from operations.live_worker import SharedInference, publish_preview
from operations.models import Installation, LiveCamera, LiveSession, MonitorCamera
from operations.monitor_channels import publish_frame, read_frame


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

    def test_mosaic(self):
        self.check_engine(False, mosaic=True)

    def test_latest_three_cameras(self):
        self.check_engine(False, latest=3)

    def test_latest_two_cameras(self):
        self.check_engine(False, latest=2)

    def check_engine(self, cpu, mosaic=False, latest=0):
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
            others = [
                MonitorCamera.objects.create(slot=i, active=True, revision=1)
                for i in range(2, (latest or 3) + 1)
            ]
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
                                    this.addEventListener('message', ({data}) => {
                                        if (data.boxes) window.timings.push([Math.round(performance.now()),data.boxes.length]);
                                    });
                                }
                            };
                            window.timings = [];""")
                    page = ctx.new_page()
                    page.on("pageerror", lambda e: print("JS", str(e)[:240]))
                    page.on("console", lambda m: print(m.type, m.text[:240]) if m.type == "error" else None)
                    page.on("response", lambda r: print(r.status, r.url) if r.status >= 400 else None)
                    page.goto(self.live_server_url + ("/monitoreo/vivo/" if mosaic or latest else ""))
                    if latest:
                        self.check_independent_video(page, db, queue, [camera, *others], jpeg)
                        browser.close()
                        return
                    if mosaic:
                        self.assertEqual(page.locator("input[name=vertical]").count(), 3)
                        page.evaluate("""() => {
                            window.hits = 0;
                            window.shown = {ref:[], full:[]};
                            const get = mosaicFrames.get.bind(mosaicFrames);
                            mosaicFrames.get = key => {const blob = get(key); hits++; return blob;};
                            new MutationObserver(() => {
                                const img = document.querySelector('[data-live-image]');
                                if (!img?.src || img.hidden) return;
                                shown[img.src.startsWith('blob:') ? 'ref' : 'full'].push(performance.now());
                            }).observe(document.querySelector('[data-live-image]').parentElement,{childList:true});
                        }""")
                    start = time.monotonic()
                    n = 0
                    successful_frames = set()
                    last = ""
                    success = False
                    recovering = False
                    while time.monotonic() - start < 65:
                        n += 1
                        for slot, c in enumerate([camera, *others], 1):
                            # Distinct JPEG comments exercise the cache even on a static scene.
                            frame = jpeg
                            if mosaic:
                                marker = b"\xff\xfe\x00\x06" + (4 * n + slot).to_bytes(4, "big")
                                frame = jpeg[:2] + marker + jpeg[2:]
                            queue.offer(slot, c, (n, time.time(), frame))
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
                            if mosaic:
                                hits, visible = page.evaluate("""() => [hits,
                                    document.querySelectorAll('[data-channel-image]:not([hidden])').length === 2 &&
                                    document.querySelector('[data-live-image]').src.startsWith('blob:') &&
                                    !document.querySelector('[data-live-image]').hidden]""")
                                if visible:
                                    successful_frames.add(camera.result_seq)
                                if hits >= 12 and len(successful_frames) >= 3 and not recovering:
                                    print(
                                        "Mosaic hits, JPEG bytes, distinct primary, elapsed",
                                        hits,
                                        len(frame),
                                        len(successful_frames),
                                        time.monotonic() - start,
                                        flush=True,
                                    )
                                    page.evaluate("""() => {
                                        const get = mosaicFrames.get;
                                        shown.full = [];
                                        mosaicFrames.get = () => get('evicted');
                                    }""")
                                    recovering = True
                                if recovering and page.evaluate("""() => shown.full.length >= 3 &&
                                    document.querySelector('[data-live-image]').src.startsWith('data:image/jpeg') &&
                                    document.querySelectorAll('[data-channel-image]:not([hidden])').length === 2
                                """):
                                    print("Primary display times (ms)", page.evaluate("shown"), flush=True)
                                    success = True
                                    break
                                continue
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
                    if cpu:
                        print(
                            "WASM completion times and box counts",
                            page.evaluate("timings.slice(-10)"),
                            flush=True,
                        )
                    self.assertIs(success, True, last)
                    self.assertFalse(errors)
                    if cpu:
                        self.assertIn("WebAssembly", last)
                    browser.close()
            queue.stop()
            time.sleep(3.1)
            self.assertFalse(payload(camera)["observed"])

    def check_independent_video(self, page, db, queue, cameras, jpeg):
        page.evaluate("""() => {
            window.painted = {};
            const record = () => {
                const elements = document.querySelectorAll('[data-live-image], [data-channel-image]');
                elements.forEach((element, index) => {
                    const key = element.dataset.frameKey || element.dataset.capturedAt;
                    if (key && !element.hidden) (painted[index] ??= new Set()).add(key);
                });
            };
            new MutationObserver(record).observe(document.querySelector('.live-camera-grid'), {
                childList:true, attributes:true, subtree:true,
                attributeFilter:['data-captured-at','data-frame-key','hidden']
            });
        }""")
        start = time.monotonic()
        seq = 0
        paused_at = None
        outcome = None
        try:
            while time.monotonic() - start < 60:
                seq += 1
                captured = time.time()
                for slot, camera in enumerate(cameras, 1):
                    marker = b"\xff\xfe\x00\x06" + (4 * seq + slot).to_bytes(4, "big")
                    packet = (seq, captured, jpeg[:2] + marker + jpeg[2:])
                    publisher = publish_preview if slot == 1 else publish_frame
                    db.submit(publisher, camera, packet).result()
                    if paused_at is None:
                        queue.offer(slot, camera, packet)
                if paused_at is None:
                    db.submit(queue.tick, True).result()
                    counters = page.locator("[data-live-counts], [data-channel-counts]").all_text_contents()
                    if len(counters) == len(cameras) and all("Vehículos: 1" in value for value in counters):
                        page.evaluate("window.painted = {}")
                        paused_at = time.monotonic()
                page.wait_for_timeout(95)
                if paused_at is not None and time.monotonic() - paused_at >= 4:
                    outcome = page.evaluate("Object.values(painted).map(values => values.size)")
                    counters = page.locator("[data-live-counts], [data-channel-counts]").all_text_contents()
                    self.assertTrue(all("Sin observación" in value for value in counters), counters)
                    self.assertEqual(len(outcome), len(cameras), outcome)
                    self.assertGreaterEqual(min(outcome), 16, outcome)
                    print(
                        "Independent video",
                        len(cameras),
                        "channels",
                        outcome,
                        "distinct frames in",
                        round(time.monotonic() - paused_at, 2),
                        "s",
                        flush=True,
                    )
                    break
            self.assertIsNotNone(outcome, "The real detector did not report results on every channel.")
        finally:
            queue.stop()
