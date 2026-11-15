"""Isolated PostgreSQL + Edge QA. All media/detections are labelled synthetic fixtures."""

import base64
import io
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    import django

    django.setup()
    from django.conf import settings
    from django.db import connection, connections
    from django.test.utils import setup_databases, teardown_databases
    from django.utils import timezone
    from PIL import Image, ImageDraw
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.live_worker import publish, publish_preview
    from operations.management.commands.runlocal import stop_child
    from operations.models import (
        DetectionFrame,
        LiveCamera,
        ParkingPlayback,
        ParkingZone,
        VideoAnalysis,
        VideoSource,
    )

    output = ROOT / "runtime/ui/monitor012"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)

    def database_call(callback):
        def execute():
            try:
                return callback()
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(execute).result()

    server = None
    report = {
        "dataset": "Fictitious sources, synthetic images and known detections; not YOLO precision or physical camera validation",
        "screens": [],
        "errors": [],
        "layout": [],
    }
    try:
        password = secrets.token_urlsafe(24)
        admin = User.objects.create_user("monitor.admin.qa", password=password, role="admin")
        User.objects.create_user("monitor.guard.qa", password=password, role="guard")
        sources = []
        for index in range(5):
            source = VideoSource.objects.create(
                name=f"Cámara ficticia {index + 1}", video="fixture.mp4", size=1, created_by=admin
            )
            sources.append(source)
            for n in range(2):
                ParkingZone.objects.create(
                    source=source,
                    name=f"A{index + 1}-{n + 1}",
                    is_parking=True,
                    vertices=[[10 + n * 45, 20], [40 + n * 45, 20], [40 + n * 45, 75], [10 + n * 45, 75]],
                )
            analysis = VideoAnalysis.objects.create(
                source=source, status="completed", duration_ms=10000, samples=50, sample_fps=5
            )
            DetectionFrame.objects.bulk_create(
                [
                    DetectionFrame(
                        analysis=analysis,
                        timestamp_ms=ms,
                        boxes=[dict(kind="car", label="Auto", confidence=0.99, xyxy=[0.15, 0.3, 0.30, 0.6])],
                    )
                    for ms in range(0, 10001, 200)
                ]
            )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with (
            tempfile.TemporaryDirectory(prefix="monitor012-") as media,
            (output / "server.log").open("w", encoding="utf-8") as log,
        ):
            settings.LIVE_CACHE_ROOT = Path(media) / "live-cache"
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
                env=dict(
                    os.environ,
                    POSTGRES_DB=connection.settings_dict["NAME"],
                    PARKVISION_LOCAL_HTTP="true",
                    PARKVISION_MEDIA_ROOT=media,
                    PARKVISION_LIVE_CACHE_ROOT=str(settings.LIVE_CACHE_ROOT),
                ),
                stdout=log,
                stderr=log,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for _ in range(80):
                try:
                    if urlopen(base + "/acceso/", timeout=1).status == 200:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("QA server failed to start")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page(viewport={"width": 1366, "height": 768})
                page.on("pageerror", lambda e: report["errors"].append(str(e)))
                page.goto(base + "/acceso/")
                encoded = page.evaluate("""async()=>{
                  const mime=['video/mp4;codecs=avc1.42001E','video/mp4'].find(t=>MediaRecorder.isTypeSupported(t));
                  const c=document.createElement('canvas');c.width=640;c.height=360;const x=c.getContext('2d'),stream=c.captureStream(10),chunks=[];
                  const recorder=new MediaRecorder(stream,{mimeType:mime});recorder.ondataavailable=e=>chunks.push(e.data);const done=new Promise(r=>recorder.onstop=r);
                  const draw=()=>{x.fillStyle='#233943';x.fillRect(0,0,640,360);x.strokeStyle='#c8d1d8';x.lineWidth=3;[64,256,352,544].forEach(p=>{x.beginPath();x.moveTo(p,72);x.lineTo(p,270);x.stroke()});x.fillStyle='#8fb6ff';x.fillRect(96,108,96,108);x.fillStyle='#fff';x.font='20px sans-serif';x.fillText('PRUEBA SINTÉTICA · QA',170,330);};
                  draw();recorder.start();const timer=setInterval(draw,100);await new Promise(r=>setTimeout(r,10200));recorder.stop();await done;clearInterval(timer);stream.getTracks().forEach(t=>t.stop());return new Promise(r=>{const reader=new FileReader();reader.onload=()=>r(reader.result.split(',')[1]);reader.readAsDataURL(new Blob(chunks,{type:'video/mp4'}));});
                }""")
                (Path(media) / "fixture.mp4").write_bytes(base64.b64decode(encoded))

                def login(role):
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill(f"monitor.{role}.qa")
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    expect(page).to_have_url(base + "/")

                def screen(name):
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                        name + " horizontal overflow"
                    )
                    page.screenshot(path=output / f"{name}.png", full_page=True)
                    report["screens"].append(name)

                login("guard")
                page.goto(base + "/monitoreo/")
                expect(page.locator("[data-parking-monitor]")).to_have_count(4)
                page.wait_for_function(
                    "() => [...document.querySelectorAll('video')].every(v=>v.readyState>=2)"
                )
                for button in page.locator("[data-parking-play]").all():
                    button.click()
                page.wait_for_function(
                    "() => [...document.querySelectorAll('[data-tile-summary]')].every(el=>el.textContent.includes('1 libres')&&el.textContent.includes('1 ocupados'))",
                    timeout=15000,
                )
                for button in page.locator("[data-parking-play]").all():
                    button.click()
                assert database_call(lambda: ParkingPlayback.objects.count()) == 4
                for width, height in [(1366, 768), (1440, 900), (390, 844), (320, 844), (768, 1000)]:
                    page.set_viewport_size({"width": width, "height": height})
                    page.wait_for_timeout(350)
                    for theme in ["light", "dark"]:
                        page.evaluate("t=>document.documentElement.dataset.theme=t", theme)
                        page.evaluate("scrollTo(0,0)")
                        screen(f"grid-{width}-{theme}")
                        if width > 1000:
                            boxes = page.locator(".monitor-tile").evaluate_all(
                                "(els)=>els.map(e=>({top:e.getBoundingClientRect().top,bottom:e.getBoundingClientRect().bottom}))"
                            )
                            report["layout"].append(
                                dict(width=width, height=height, theme=theme, boxes=boxes)
                            )
                            assert all(0 <= b["top"] and b["bottom"] <= height for b in boxes), (
                                f"Four tiles do not fit: {width}, {boxes}"
                            )
                page.set_viewport_size({"width": 1366, "height": 768})
                tile = page.locator(".monitor-tile").first
                tile.locator("[data-tile-expand]").click()
                expect(tile.locator(".tile-detail")).to_be_visible()
                screen("expanded")
                page.keyboard.press("Escape")
                expect(tile.locator("[data-tile-expand]")).to_be_focused()
                tile.locator("[data-parking-play]").click()
                page.wait_for_timeout(750)
                tile.locator("[data-parking-play]").click()
                assert database_call(lambda: ParkingPlayback.objects.count()) == 4, "Play duplicated session"
                tile.locator("[data-tile-expand]").click()
                tile.locator(".parking-options summary").click()
                tile.locator("[data-parking-mode]").select_option("manual")
                tile.locator("[data-parking-create]").click()
                expect(tile.locator("[data-parking-origin]")).to_contain_text("PRUEBA MANUAL")
                tile.get_by_role("button", name="Simular entrada", exact=True).first.click()
                tile.locator("[data-parking-manual-resume]").click()
                expect(tile.locator("[data-parking-clock]")).not_to_have_text("00:00:00")
                tile.locator("[data-parking-play]").click()
                assert database_call(lambda: ParkingPlayback.objects.count()) == 5
                screen("manual-preserved")
                page.keyboard.press("Escape")
                page.locator("[data-grid-page]").last.click()
                expect(page.locator(".monitor-tile")).to_have_count(1)
                page.goto(base + "/")
                expect(page.locator("[data-metrics-content]")).to_contain_text("Libres estimados")
                expect(page.locator("[data-metrics-content]")).not_to_contain_text("Usuarios activos")
                screen("guard-dashboard")
                page.goto(base + "/monitoreo/vivo/")
                expect(page.locator("[data-live-config]")).to_have_count(0)
                screen("guard-live-unconfigured")
                page.locator("[data-account-toggle]").click()
                page.get_by_role("button", name="Cerrar sesión", exact=True).click()
                login("admin")
                expect(page.locator("[data-metrics-content]")).to_contain_text("Usuarios activos")
                screen("admin-dashboard")
                page.goto(base + "/monitoreo/vivo/")
                form = page.locator("[data-live-config]")
                form.locator("[name=endpoint]").fill("http://127.0.0.1:8080/video")
                form.get_by_role("button").click()
                expect(page.locator("[data-live-error]")).to_contain_text("IPv4 privada")
                form.locator("[name=endpoint]").fill("http://192.168.1.25:8080/video")
                form.get_by_role("button").click()
                expect(page.locator("[data-live-status]")).to_contain_text("Detenida")
                page.locator("[data-live-action=probe]").click()
                expect(page.locator("[data-live-status]")).to_contain_text("Conectando")
                camera = database_call(lambda: LiveCamera.objects.get())
                picture = Image.new("RGB", (640, 360), "#233943")
                ImageDraw.Draw(picture).text((30, 30), "SYNTHETIC LIVE QA", fill="white")
                buffer = io.BytesIO()
                picture.save(buffer, format="JPEG")
                packet = buffer.getvalue()
                database_call(lambda: publish(camera, (1, timezone.now().timestamp(), packet)))
                expect(page.locator("[data-live-image]")).to_be_visible()

                def continuous_frames():
                    for sequence in range(2, 82):
                        publish(camera, (sequence, timezone.now().timestamp(), packet))
                        time.sleep(0.1)

                with ThreadPoolExecutor(max_workers=1) as stream:
                    publishing = stream.submit(database_call, continuous_frames)
                    report["frame_continuity"] = page.evaluate("""async () => {
                      const start=performance.now(), sources=new Set(); let blanks=0, samples=0;
                      while(performance.now()-start<6000) {
                        const image=document.querySelector('[data-live-image]');
                        if(!image || image.hidden || !image.complete || !image.naturalWidth) blanks++;
                        else sources.add(image.currentSrc);
                        samples++;
                        await new Promise(resolve=>requestAnimationFrame(resolve));
                      }
                      return {blanks,samples,frames:sources.size};
                    }""")
                    publishing.result()
                assert report["frame_continuity"]["blanks"] == 0, report["frame_continuity"]
                assert report["frame_continuity"]["frames"] >= 24, report["frame_continuity"]
                zone = page.locator("[data-live-zone]")
                zone.locator("[name=name]").fill("Plaza ficticia vivo")
                zone.get_by_text("Ajuste preciso del contorno", exact=True).click()
                zone.locator("[name=vertices]").fill("[[10,10],[45,10],[45,75],[10,75]]")
                zone.locator("[name=visitor]").check()
                zone.locator("[name=limit]").fill("1")
                zone.get_by_role("button", name="Guardar plaza").click()
                expect(zone.locator("[name=zone] option")).to_have_count(2)
                page.locator("[data-live-action=stop]").click()
                expect(page.locator("[data-live-status]")).to_contain_text("Detenida")
                page.locator("[data-live-action=start]").click()
                expect(page.locator("[data-live-status]")).to_contain_text("Conectando")
                database_call(camera.refresh_from_db)
                report["live_samples"] = []
                for n in range(6):
                    accepted = database_call(
                        lambda: publish(
                            camera,
                            (n + 2, timezone.now().timestamp(), packet),
                            [dict(kind="car", xyxy=[0.2, 0.2, 0.3, 0.5])],
                        )
                    )

                    def diagnose():
                        from operations.live_state import payload
                        from operations.models import LiveSession

                        current = LiveCamera.objects.get()
                        return dict(
                            accepted=accepted,
                            generation=current.generation,
                            desired=current.desired,
                            states=payload(current)["states"],
                            session=list(
                                LiveSession.objects.values("generation", "states", "last_observed_at")
                            ),
                        )

                    report["live_samples"].append(database_call(diagnose))
                    page.wait_for_timeout(550)
                expect(page.locator("[data-live-counts]")).to_contain_text("1 ocupados")

                def analyzed_video():
                    for seq in range(100, 180):
                        stamp = timezone.now().timestamp()
                        publish_preview(camera, (seq, stamp, packet))
                        if seq % 10 == 0:
                            publish(
                                camera, (seq, stamp, packet), [dict(kind="car", xyxy=[0.2, 0.2, 0.3, 0.5])]
                            )
                        time.sleep(0.1)

                with ThreadPoolExecutor(max_workers=1) as stream:
                    publishing = stream.submit(database_call, analyzed_video)
                    page.wait_for_timeout(800)
                    report["analyzed_video_continuity"] = page.evaluate("""async () => {
                      const start=performance.now(),sources=new Set();let blanks=0,samples=0;
                      while(performance.now()-start<6000) {
                        const image=document.querySelector('[data-live-image]');
                        if(!image||image.hidden||!image.complete||!image.naturalWidth)blanks++;
                        else sources.add(image.currentSrc);
                        samples++;
                        await new Promise(resolve=>requestAnimationFrame(resolve));
                      }
                      return {blanks,samples,frames:sources.size};
                    }""")
                    publishing.result()
                assert report["analyzed_video_continuity"]["blanks"] == 0, report["analyzed_video_continuity"]
                assert report["analyzed_video_continuity"]["frames"] >= 24, report[
                    "analyzed_video_continuity"
                ]
                expect(page.locator("[data-live-counts]")).to_contain_text("1 ocupados")
                screen("live-observed-synthetic")
                page.wait_for_timeout(3500)
                expect(page.locator("[data-live-image]")).not_to_be_visible()
                expect(page.locator("[data-live-counts]")).to_contain_text("sin observación")
                screen("live-stale")
                page.locator("[data-live-action=stop]").click()
                expect(page.locator("[data-live-status]")).to_contain_text("Detenida")
                for width in [320, 390, 1440]:
                    page.set_viewport_size({"width": width, "height": 900})
                    page.wait_for_timeout(350)
                    page.locator("details.panel").first.evaluate("(el)=>el.open=true")
                    for theme in ["light", "dark"]:
                        page.evaluate("t=>document.documentElement.dataset.theme=t", theme)
                        screen(f"live-config-{width}-{theme}")
                report["browser"] = browser.version
                browser.close()
        assert not report["errors"], report["errors"]
        print(json.dumps(dict(result="passed", screens=len(report["screens"]), browser=report["browser"])))
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
        if server:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)


if __name__ == "__main__":
    main()
