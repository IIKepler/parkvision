"""Isolated PostgreSQL + synthetic MP4 QA for entry visits; never operational data."""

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
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
OUTPUT = ROOT / "runtime/ui"


def main():
    import django

    django.setup()
    from django.db import connection, connections
    from django.test.utils import setup_databases, teardown_databases
    from playwright.sync_api import expect, sync_playwright
    from pypdf import PdfReader

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import DetectionFrame, ParkingZone, VideoAnalysis, VideoSource, Visit
    from operations.zones_engine import claim_evaluation, evaluate

    OUTPUT.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"dataset": "Synthetic MP4 and tracked boxes; not detector accuracy"}
    try:
        password = secrets.token_urlsafe(24)
        admin = User.objects.create_user("visits.admin", password=password, role="admin")
        User.objects.create_user("visits.guard", password=password, role="guard")
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with tempfile.TemporaryDirectory(prefix="parkvision-visits-qa-") as media:
            environment = dict(
                os.environ,
                POSTGRES_DB=connection.settings_dict["NAME"],
                PARKVISION_MEDIA_ROOT=media,
                PARKVISION_LOCAL_HTTP="true",
            )
            with (OUTPUT / "visits-server.log").open("w", encoding="utf-8") as log:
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
                        if urlopen(base + "/acceso/", timeout=1).status == 200:
                            break
                    except OSError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("QA server did not start")
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel="msedge", headless=True)
                    report["browser"] = browser.version
                    context = browser.new_context(viewport={"width": 1440, "height": 1000})
                    page = context.new_page()
                    page.set_default_timeout(15000)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(base + "/acceso/")
                    encoded = page.evaluate("""async () => {
                      const mime = ['video/mp4;codecs=avc1.42001E','video/mp4'].find(t => MediaRecorder.isTypeSupported(t));
                      const canvas = document.createElement('canvas'); canvas.width = 640; canvas.height = 360;
                      const ctx = canvas.getContext('2d'), stream = canvas.captureStream(15);
                      const recorder = new MediaRecorder(stream, {mimeType:mime}), chunks=[];
                      recorder.ondataavailable = e => chunks.push(e.data);
                      const ended = new Promise(resolve => recorder.onstop = resolve);
                      let i=0;
                      const draw = () => {ctx.fillStyle='#3a6a52';ctx.fillRect(0,0,640,360);
                        ctx.fillStyle='#555';ctx.fillRect(20,60,600,240);ctx.strokeStyle='#fff';ctx.lineWidth=3;
                        for(let x=35;x<600;x+=100)ctx.strokeRect(x,80,85,160);
                        ctx.fillStyle='#f3d45e';ctx.fillRect(50+(i++%500),200,70,40);
                        ctx.fillStyle='#fff';ctx.font='20px sans-serif';ctx.fillText('VISITAS QA - VIDEO SINTETICO',25,35);};
                      draw();recorder.start();const timer=setInterval(draw,1000/15);
                      await new Promise(resolve=>setTimeout(resolve,7000));recorder.stop();await ended;
                      clearInterval(timer);stream.getTracks().forEach(t=>t.stop());
                      return new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);
                        reader.readAsDataURL(new Blob(chunks,{type:'video/mp4'}));});
                    }""")
                    (Path(media) / "fixture.mp4").write_bytes(base64.b64decode(encoded))

                    def db_task(fn):
                        def run():
                            try:
                                return fn()
                            finally:
                                connections.close_all()

                        with ThreadPoolExecutor(max_workers=1) as pool:
                            return pool.submit(run).result()

                    def seed():
                        source = VideoSource.objects.create(
                            name="Entrada QA",
                            video="fixture.mp4",
                            size=len(base64.b64decode(encoded)),
                            created_by=admin,
                        )
                        analysis = VideoAnalysis.objects.create(
                            source=source,
                            status="completed",
                            tracking_enabled=True,
                            duration_ms=7000,
                            sample_fps=5,
                            samples=6,
                            detected_classes=["person", "car"],
                        )
                        for timestamp in [0, 200, 400, 600, 800, 1000]:
                            boxes = []
                            for track, kind, enters in [(7, "car", 200), (8, "person", 400)]:
                                x = 0.7 if timestamp < enters else 0.25
                                boxes.append(
                                    {"track_id": track, "kind": kind, "xyxy": [x - 0.03, 0.2, x + 0.03, 0.3]}
                                )
                            DetectionFrame.objects.create(
                                analysis=analysis, timestamp_ms=timestamp, boxes=boxes
                            )
                        return analysis.pk

                    analysis_id = db_task(seed)

                    def login(username):
                        page.goto(base + "/acceso/")
                        page.locator("#id_username").fill(username)
                        page.locator("#id_password").fill(password)
                        page.get_by_role("button", name="Ingresar al panel").click()
                        expect(page).to_have_url(base + "/")

                    def logout():
                        page.locator("[data-account-toggle]").click()
                        page.get_by_role("button", name="Cerrar sesión", exact=True).click()

                    def capture(name):
                        width = page.viewport_size["width"]
                        page.wait_for_function(
                            "() => innerWidth <= 800 ? document.querySelector('.sidebar').getBoundingClientRect().right <= 1 : true"
                        )
                        overflow = page.evaluate(
                            """width => Array.from(document.querySelectorAll('main h1, main input, main select, main button, main .secondary, main form')).map(e=>({text:e.textContent.slice(0,40),left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right})).filter(e=>e.left < -1 || e.right > width + 1)""",
                            width,
                        )
                        assert page.evaluate("document.documentElement.scrollWidth") <= width, (
                            name,
                            overflow,
                        )
                        assert not overflow, (name, overflow)
                        page.screenshot(
                            path=OUTPUT / f"visits-{name}.png", full_page=True, animations="disabled"
                        )

                    login("visits.admin")
                    page.goto(base + "/zonas/nueva/")
                    expect(page.locator("#id_is_entry")).not_to_be_checked()
                    page.locator("#id_name").fill("Entrada de prueba")
                    page.locator("#id_is_entry").check()
                    page.wait_for_function("() => document.querySelector('video').readyState >= 2")
                    duration_ms = page.locator("video").evaluate("v=>Math.floor(v.duration*1000)")
                    assert duration_ms > 6500
                    page.get_by_role("button", name="Guardar zona", exact=True).click()

                    def process():
                        VideoAnalysis.objects.filter(pk=analysis_id).update(duration_ms=duration_ms)
                        assert ParkingZone.objects.get().is_entry
                        evaluate(claim_evaluation())

                    db_task(process)
                    logout()
                    login("visits.guard")
                    page.goto(base + "/visitas/")
                    page.get_by_role("button", name="Iniciar o abrir sesión").click()
                    session_url = page.url
                    expect(page.locator("[data-entry-id]")).to_have_count(0)
                    page.locator("#simulation-position").fill("400")
                    page.get_by_role("button", name="Aplicar avance", exact=True).click()
                    expect(page.locator("[data-entry-id]")).to_have_count(2)
                    expect(page.get_by_role("link", name="Marcar como visita")).to_have_count(1)
                    page.get_by_role("link", name="Marcar como visita").click()
                    page.wait_for_function(
                        "() => document.querySelector('video').readyState >= 2 && Math.abs(document.querySelector('video').currentTime - 0.2) < 0.05"
                    )
                    page.wait_for_function(
                        "() => Array.from(document.querySelector('canvas').getContext('2d').getImageData(0,0,document.querySelector('canvas').width,document.querySelector('canvas').height).data).some(v=>v)"
                    )
                    capture("register-desktop")
                    page.set_viewport_size({"width": 320, "height": 900})
                    capture("register-mobile")
                    page.set_viewport_size({"width": 1440, "height": 1000})
                    page.locator("#id_duration").fill("0.1")
                    page.locator("#id_unit").select_option("minutes")
                    page.locator("#id_confirm_entry").check()
                    page.get_by_role("button", name="Registrar visita", exact=True).click()
                    visit_url = page.url
                    expect(page.locator("main")).to_contain_text("00:00:06.200")
                    page.get_by_role("link", name="Volver a simulación").click()
                    second = context.new_page()
                    second.goto(session_url)
                    expect(second.locator("[data-simulation-clock]")).to_have_text("00:00:00.400")
                    for width in [1440, 390, 320]:
                        page.set_viewport_size({"width": width, "height": 900})
                        for theme in ["light", "dark"]:
                            current = page.locator("html").get_attribute("data-theme")
                            if current != theme:
                                page.locator("[data-theme-toggle]").click()
                            capture(f"session-{theme}-{width}")
                    page.get_by_role("button", name="Iniciar reloj", exact=True).click()
                    expect(second.locator("[data-simulation-status]")).to_have_text("En reproducción")
                    page.goto(base + "/")
                    expect(page.locator("[data-alert-items]")).to_contain_text(
                        "Visita con tiempo excedido", timeout=20000
                    )
                    expect(page.locator("[data-notifications]")).to_be_visible()
                    capture("expiry-outside-monitoring")
                    page.goto(visit_url)
                    expect(
                        page.get_by_role("heading", name="Tiempo autorizado excedido", exact=True)
                    ).to_be_visible()
                    page.get_by_role("button", name="Marcar aviso como revisado", exact=True).click()
                    expect(page.get_by_role("button", name="Registrar salida", exact=True)).to_be_visible()
                    page.get_by_role("checkbox", name="Confirmo la salida").check()
                    page.get_by_role("button", name="Registrar salida", exact=True).click()
                    expect(page.get_by_role("button", name="Registrar salida", exact=True)).to_have_count(0)
                    assert db_task(lambda: Visit.objects.get().closed_ms) <= duration_ms
                    capture("closed-visit-mobile")
                    page.goto(base + "/reportes/")
                    with page.expect_download() as download:
                        page.get_by_role("button", name="Exportar PDF").click()
                    download.value.save_as(OUTPUT / "visits-report.pdf")
                    text = "\n".join(p.extract_text() for p in PdfReader(OUTPUT / "visits-report.pdf").pages)
                    assert "Visitas registradas" in text and "Aviso de vencimiento" in text
                    assert "visits.guard" in text
                    second.close()
                    browser.close()
                    assert not errors, errors
                    report.update(
                        javascript_errors=errors,
                        viewports=[1440, 390, 320],
                        themes=["light", "dark"],
                        results="entry checkbox; person/vehicle; manual visit; shared MP4 clock; visual expiry away from cameras; manual exit; PDF",
                    )
    finally:
        if server is not None:
            stop_child(server)
        teardown_databases(database, verbosity=0)
    (OUTPUT / "visits-results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
