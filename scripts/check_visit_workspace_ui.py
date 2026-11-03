"""Contextual visits QA: synthetic MP4, isolated PostgreSQL, real browser and routes."""

import base64
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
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
    from operations.models import EntryEvent, ParkingZone, VideoAnalysis, VideoSource, ZoneEvaluation

    output = ROOT / "runtime/ui/visit-workspace"
    output.mkdir(parents=True, exist_ok=True)
    db = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {
        "dataset": "Synthetic video and known entry observations; not detector accuracy",
        "screens": [],
        "errors": [],
    }
    try:
        password = secrets.token_urlsafe(24)
        admin = User.objects.create_user("workspace.admin", password=password, role="admin")
        User.objects.create_user("workspace.guard", password=password, role="guard")
        source = VideoSource.objects.create(
            name="Acceso de demostración", video="fixture.mp4", size=1, created_by=admin
        )
        other = VideoSource.objects.create(name="Otra cámara", video="fixture.mp4", size=1, created_by=admin)
        analysis = VideoAnalysis.objects.create(
            source=source, status="completed", tracking_enabled=True, duration_ms=12000
        )
        zone = ParkingZone.objects.create(source=source, name="Entrada principal", is_entry=True)
        evaluation = ZoneEvaluation.objects.create(
            zone=zone,
            analysis=analysis,
            revision=zone.revision,
            zone_name=zone.name,
            bounds=[0, 0, 100, 100],
            is_entry=True,
            threshold_seconds=1,
            status="completed",
        )
        entry = EntryEvent.objects.create(
            evaluation=evaluation,
            kind="vehicle",
            track_id=7,
            timestamp_ms=200,
            initial_observation=True,
            box=[0.15, 0.2, 0.35, 0.5],
        )
        second = EntryEvent.objects.create(
            evaluation=evaluation, kind="vehicle", track_id=8, timestamp_ms=400, box=[0.2, 0.2, 0.4, 0.5]
        )
        EntryEvent.objects.create(
            evaluation=evaluation, kind="person", track_id=9, timestamp_ms=400, box=[0.2, 0.2, 0.4, 0.5]
        )
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with (
            tempfile.TemporaryDirectory(prefix="visit-workspace-qa-") as media,
            (output / "server.log").open("w", encoding="utf-8") as log,
        ):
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
                    PARKVISION_MEDIA_ROOT=media,
                    PARKVISION_LOCAL_HTTP="true",
                ),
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
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                context = browser.new_context(viewport={"width": 1440, "height": 1000})
                page = context.new_page()
                page.on("pageerror", lambda error: report["errors"].append(str(error)))
                page.goto(base + "/acceso/")
                encoded = page.evaluate("""async () => {
                  const mime=['video/mp4;codecs=avc1.42001E','video/mp4'].find(t=>MediaRecorder.isTypeSupported(t));
                  const canvas=document.createElement('canvas');canvas.width=640;canvas.height=360;
                  const ctx=canvas.getContext('2d'),stream=canvas.captureStream(10),chunks=[];
                  const recorder=new MediaRecorder(stream,{mimeType:mime});recorder.ondataavailable=e=>chunks.push(e.data);
                  const finished=new Promise(resolve=>recorder.onstop=resolve);
                  const draw=()=>{ctx.fillStyle='#194652';ctx.fillRect(0,0,640,360);ctx.fillStyle='#d6e8df';ctx.fillRect(96,72,128,108);ctx.font='24px sans-serif';ctx.fillText('GRABACIÓN SINTÉTICA · QA',40,310)};
                  draw();recorder.start();const timer=setInterval(draw,100);
                  await new Promise(resolve=>setTimeout(resolve,12200));recorder.stop();await finished;clearInterval(timer);stream.getTracks().forEach(t=>t.stop());
                  return new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(new Blob(chunks,{type:'video/mp4'}))});
                }""")
                (Path(media) / "fixture.mp4").write_bytes(base64.b64decode(encoded))

                def login(role):
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill("workspace." + role)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    expect(page).to_have_url(base + "/")

                def capture(name):
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
                    page.screenshot(path=output / f"{name}.png", full_page=not page.locator('[data-visit-modal]').is_visible())
                    report["screens"].append(name)

                def advance(target):
                    page.get_by_text("Ajustar tiempo y sesión", exact=True).click()
                    page.locator("#simulation-position").fill(str(target))
                    page.get_by_role("button", name="Aplicar avance", exact=True).click()
                    try:
                        expect(page.locator("[data-simulation-clock]")).to_contain_text(f"00:00:{target // 1000:02}")
                    except AssertionError:
                        capture("advance-failure")
                        print({"errors":report["errors"], "notice":page.locator('[data-simulation-error]').text_content()})
                        raise
                    page.get_by_text("Ajustar tiempo y sesión", exact=True).click()

                def open_entry(entry_id):
                    page.get_by_role("button", name="Registrar visita", exact=True).click()
                    page.locator(f'[data-entry-id="{entry_id}"] a').click()
                    expect(page.locator("[data-visit-modal]")).to_be_visible()
                    expect(page.locator("[data-entry-evidence] video")).to_have_js_property("readyState", 4)

                login("guard")
                page.goto(base + f"/monitoreo/?source={source.pk}")
                expect(page.locator('.sidebar a[href="/visitas/"]')).to_have_count(0)
                page.get_by_role("button", name="Habilitar visitas").click()
                expect(page.locator("[data-simulation]")).to_be_visible()
                expect(page.locator("video")).to_have_count(1)
                workspace_url = page.url
                advance(1000)
                open_entry(entry.pk)
                capture("register-desktop-dark")
                page.keyboard.press("Escape")
                expect(page.locator(f'[data-entry-id="{entry.pk}"] a')).to_be_focused()
                page.locator(f'[data-entry-id="{entry.pk}"] a').click()
                modal = page.locator("[data-visit-modal]")
                modal.locator("#id_duration").fill("0.1")
                modal.locator("#id_unit").select_option("minutes")
                modal.locator("#id_confirm_entry").check()
                modal.get_by_role("button", name="Registrar visita", exact=True).click()
                expect(modal).not_to_be_visible()
                expect(page.locator("[data-visit-id]")).to_have_count(1)
                advance(7000)
                expect(page.get_by_text("Plazo excedido · Requiere revisión", exact=True)).to_be_visible()
                page.get_by_role("link", name="Revisar", exact=True).click()
                modal.get_by_role("button", name="Marcar aviso como revisado").click()
                expect(modal).not_to_be_visible()
                page.get_by_role("link", name="Revisar", exact=True).click()
                modal.locator('[name="confirm_exit"]').check()
                modal.get_by_role("button", name="Registrar salida", exact=True).click()
                expect(modal).not_to_be_visible()
                expect(page.get_by_text("No hay visitas activas en esta sesión.")).to_be_visible()
                open_entry(second.pk)
                modal.locator("#id_duration").fill("2")
                modal.locator("#id_unit").select_option("hours")
                modal.locator("#id_confirm_entry").check()
                modal.get_by_role("button", name="Registrar visita", exact=True).click()
                expect(modal).not_to_be_visible()
                for role in ["guard", "admin"]:
                    if role == "admin":
                        page.locator("[data-account-toggle]").click()
                        page.get_by_role("button", name="Cerrar sesión", exact=True).click()
                        login(role)
                    for width in [1440, 768, 390]:
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ["light", "dark"]:
                            page.goto(workspace_url)
                            page.reload()
                            page.evaluate("theme=>{document.documentElement.dataset.theme=theme}", theme)
                            expect(page.locator("video")).to_have_count(1)
                            expect(page.locator("[data-entry-options]")).not_to_have_attribute("open", "")
                            capture(f"workspace-{role}-{theme}-{width}")
                            page.get_by_role("link", name="Revisar", exact=True).click()
                            expect(modal).to_be_visible()
                            capture(f"detail-{role}-{theme}-{width}")
                            page.keyboard.press("Escape")
                            expect(
                                page.get_by_role("link", name="Revisar", exact=True)
                            ).to_be_focused()
                page.goto(base + f"/monitoreo/?source={other.pk}")
                expect(
                    page.get_by_text(
                        "Configura una zona de entrada en Zonas para registrar visitas en esta cámara."
                    )
                ).to_be_visible()
                expect(page.get_by_role("button", name="Habilitar visitas")).to_have_count(0)
                capture("camera-not-ready")
                context.close()
                browser.close()
        assert not report["errors"], report["errors"]
        (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(
            f"Visit workspace QA passed: registration, expiry, review, exit, focus; {len(report['screens'])} screenshots; no JS errors"
        )
    finally:
        if server:
            stop_child(server)
        connections.close_all()
        teardown_databases(db, verbosity=0)


if __name__ == "__main__":
    main()
