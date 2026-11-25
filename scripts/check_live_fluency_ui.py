"""Real private-frame endpoints and synthetic MJPEG cadence in isolated PostgreSQL."""

import io
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

PAINT_PROBE = """(() => {
  window.__paints=[];
  const original=CanvasRenderingContext2D.prototype.fillText;
  CanvasRenderingContext2D.prototype.fillText=function(text,...args){
    if(/^(Persona|Auto) \\d+$/.test(String(text))) {
      const key=document.querySelector('[data-live-image]')?.dataset.frameKey;
      window.__paints.push({text:String(text),key});
      if(window.__paints.length>2000)window.__paints.shift();
    }
    return original.call(this,text,...args);
  };
})();"""

SAMPLE = """async duration => {
  const start=performance.now(),sources=new Set();let blanks=0,samples=0,backwards=0,last=0;
  while(performance.now()-start<duration){
    const image=document.querySelector('[data-live-image]');
    if(!image||image.hidden||!image.complete||!image.naturalWidth)blanks++;
    else {const key=image.dataset.frameKey||image.currentSrc;sources.add(key);const match=key.match(/:(\\d+)\\/(\\d+)$/);
      if(match){const sequence=Number(match[2]);if(sequence<last)backwards++;last=sequence;}}
    samples++;await new Promise(resolve=>requestAnimationFrame(resolve));
  }
  return {seconds:(performance.now()-start)/1000,frames:sources.size,blanks,samples,backwards};
}"""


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
    from operations.models import LiveCamera

    output = ROOT / "runtime/ui/live-fluency"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    stop = threading.Event()
    phase = {"value": "warmup"}
    produced = {"analysis": 0}
    report = {
        "dataset": "SYNTHETIC frames/detections; isolated PostgreSQL; no phone or YOLO",
        "errors": [],
        "screens": [],
    }
    try:
        password = secrets.token_urlsafe(24)
        users = {
            role: User.objects.create_user("fluency.qa." + role, password=password, role=role)
            for role in ("admin", "guard")
        }
        LiveCamera.objects.create(endpoint="http://192.168.1.20:8080/video")
        image = Image.new("RGB", (640, 360), "#233943")
        ImageDraw.Draw(image).text((24, 24), "SYNTHETIC LIVE FLUENCY QA", fill="white")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with (
            tempfile.TemporaryDirectory(prefix="fluency-") as directory,
            (output / "server.log").open("w", encoding="utf-8") as log,
        ):
            settings.LIVE_CACHE_ROOT = Path(directory)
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
                    PARKVISION_LIVE_CACHE_ROOT=directory,
                ),
                stdout=log,
                stderr=log,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for _ in range(100):
                try:
                    if urlopen(base + "/acceso/", timeout=1).status == 200:
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise RuntimeError("QA web unavailable")

            def publisher():
                try:
                    camera = LiveCamera.objects.get()
                    sequence = 0
                    tick = time.monotonic()
                    while not stop.is_set():
                        sequence += 1
                        if phase["value"] != "off":
                            picture = image.copy()
                            painter = ImageDraw.Draw(picture)
                            painter.text((24, 50), f"Frame {sequence}", fill="white")
                            painter.rectangle(
                                (60 + sequence % 20, 90, 160 + sequence % 20, 280), outline="#66c3ff", width=3
                            )
                            buffer = io.BytesIO()
                            picture.save(buffer, format="JPEG")
                            packet = (sequence, timezone.now().timestamp(), buffer.getvalue())
                            publish_preview(camera, packet)
                            if phase["value"] in {"active", "zero"} and sequence % 2 == 0:
                                boxes = [
                                    dict(
                                        kind="person", label=f"Persona {sequence}", xyxy=[0.1, 0.15, 0.3, 0.8]
                                    ),
                                    dict(kind="car", label=f"Auto {sequence}", xyxy=[0.5, 0.4, 0.9, 0.8]),
                                ]
                                if publish(camera, packet, [] if phase["value"] == "zero" else boxes):
                                    produced["analysis"] += 1
                        tick += 0.05
                        if tick < time.monotonic() - 0.05:
                            tick = time.monotonic()
                        stop.wait(max(0, tick - time.monotonic()))
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=1) as executor, sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                future = None
                try:
                    for role in ("admin", "guard"):
                        context = browser.new_context()
                        context.add_init_script(PAINT_PROBE)
                        page = context.new_page()
                        page.on("pageerror", lambda error: report["errors"].append(str(error)))
                        page.goto(base + "/acceso/")
                        page.locator("#id_username").fill(users[role].username)
                        page.locator("#id_password").fill(password)
                        page.get_by_role("button", name="Ingresar al panel").click()
                        page.wait_for_url(base + "/")
                        page.goto(base + "/monitoreo/vivo/")
                        expect(page.locator("[data-detection-view]")).to_have_count(0)
                        if role == "admin":
                            page.locator('[data-live-action="start"]').click()
                            expect(page.locator("[data-live-status]")).to_contain_text("Conectando")
                            future = executor.submit(publisher)
                            expect(page.locator("[data-live-image]")).to_be_visible()
                            page.wait_for_timeout(500)
                            assert page.evaluate("window.__paints.length") == 0
                            phase["value"] = "active"
                            page.wait_for_function("() => window.__paints.length>4")
                            initial_frames = produced["analysis"]
                            report["analyzed_continuity"] = page.evaluate(SAMPLE, 6000)
                            result = report["analyzed_continuity"]
                            report["source_analyzed_frames"] = produced["analysis"] - initial_frames
                            assert (
                                result["frames"] >= 36 and result["blanks"] == 0 and result["backwards"] == 0
                            ), result
                            phase["value"] = "zero"
                            expect(page.locator("[data-live-counts]")).to_contain_text("Personas: 0")
                            page.wait_for_timeout(200)
                            assert page.locator("canvas").evaluate(
                                'e=>{const a=e.getContext("2d").getImageData(0,0,e.width,e.height).data;return !a.some((v,i)=>i%4===3&&v>0);}'
                            )
                            report["zero_clears_boxes"] = True
                            phase["value"] = "warmup"
                            page.wait_for_timeout(3350)
                            expect(page.locator("[data-live-image]")).to_be_visible()
                            expect(page.locator("[data-live-counts]")).to_contain_text("Sin observación")
                            assert (
                                page.locator("[data-live-image]")
                                .get_attribute("data-frame-key")
                                .startswith("preview:")
                            )
                            assert page.locator("canvas").evaluate(
                                'e=>{const a=e.getContext("2d").getImageData(0,0,e.width,e.height).data;return !a.some((v,i)=>i%4===3&&v>0);}'
                            )
                            phase["value"] = "off"
                            page.wait_for_timeout(3350)
                            expect(page.locator("[data-live-image]")).not_to_be_visible()
                            phase["value"] = "active"
                            expect(page.locator("[data-live-counts]")).to_contain_text("Personas: 1")
                            page.wait_for_function(
                                '() => !document.querySelector("[data-live-image]").hidden'
                            )
                            report["fallback_expiry_recovery"] = True
                        else:
                            expect(page.locator("[data-live-counts]")).to_contain_text("Personas: 1")
                            page.wait_for_function("() => window.__paints.length>4")
                        paints = page.evaluate("window.__paints")
                        assert paints and all(
                            p["key"].endswith("/" + p["text"].rsplit(" ", 1)[1]) for p in paints
                        ), paints[-8:]
                        report[role + "_automatic_boxes_match_frame"] = True
                        for width in (1440, 390, 320):
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ("light", "dark"):
                                page.evaluate("value=>document.documentElement.dataset.theme=value", theme)
                                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                                name = f"{role}-{width}-{theme}"
                                page.screenshot(path=output / (name + ".png"), full_page=True)
                                report["screens"].append(name)
                        context.close()
                finally:
                    stop.set()
                    if future:
                        future.result(timeout=10)
                    browser.close()
                report["cache_jpegs"] = len(list(Path(directory).glob("*.jpg")))
                assert report["cache_jpegs"] <= 16
        assert not report["errors"], report["errors"]
        report["result"] = "passed"
        print(
            json.dumps(
                {key: value for key, value in report.items() if key not in ("errors", "screens", "dataset")}
                | {"screens": len(report["screens"])}
            )
        )
    finally:
        stop.set()
        if server:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)
        (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
