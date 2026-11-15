"""QA de tarjeta compacta y corrección con PostgreSQL aislado y datos sintéticos."""

import json
import os
import secrets
import socket
import subprocess
import sys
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
    from django.db import connection, connections
    from django.test.utils import setup_databases, teardown_databases
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import (
        AuditEvent,
        ParkingZone,
        PresenceAlert,
        VideoAnalysis,
        VideoSource,
        ZoneEvaluation,
    )

    output = ROOT / "runtime/ui/notification-review"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    try:
        password = secrets.token_urlsafe(24)
        user = User.objects.create_user("notice.fixture", password=password, role="guard")
        source = VideoSource.objects.create(
            name="Fuente sintética", video="fixture.mp4", size=1, created_by=user
        )
        analysis = VideoAnalysis.objects.create(source=source)
        zone = ParkingZone.objects.create(source=source, name="Zona sintética")
        evaluation = ZoneEvaluation.objects.create(
            zone=zone,
            analysis=analysis,
            revision=1,
            zone_name=zone.name,
            bounds=[0, 0, 10, 10],
            threshold_seconds=10,
        )
        first = PresenceAlert.objects.create(evaluation=evaluation, start_ms=0, end_ms=12000)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LOCAL_HTTP="true")
        with (output / "server.log").open("w", encoding="utf8") as log:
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
                env=env,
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
                raise RuntimeError("Servidor de pruebas no disponible")
            errors = []
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                page = browser.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base + "/acceso/")
                page.locator("#id_username").fill(user.username)
                page.locator("#id_password").fill(password)
                page.get_by_role("button", name="Ingresar al panel").click()
                panel = page.locator("[data-notifications]")
                page.locator("[data-notification-toggle]").click()
                expect(panel.locator(".notification-item")).to_have_count(1)
                note = panel.locator("textarea")
                note.fill("Ensayo de descarte")

                # A new pending notice must not replace a draft under review.
                def add_alert():
                    try:
                        PresenceAlert.objects.create(
                            evaluation_id=evaluation.pk, start_ms=14000, end_ms=28000
                        )
                    finally:
                        connections.close_all()

                with ThreadPoolExecutor(max_workers=1) as executor:
                    executor.submit(add_alert).result()
                page.wait_for_timeout(5500)
                expect(note).to_have_value("Ensayo de descarte")
                for width in (1440, 390, 320):
                    page.set_viewport_size({"width": width, "height": 900})
                    for theme in ("light", "dark"):
                        page.evaluate("(theme)=>document.documentElement.dataset.theme=theme", theme)
                        assert panel.bounding_box()["width"] <= 380
                        action = panel.get_by_role("button", name="Confirmar", exact=True).bounding_box()
                        bounds = panel.bounding_box()
                        assert action["y"] + action["height"] <= bounds["y"] + bounds["height"]
                        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                        page.screenshot(path=output / f"{theme}-{width}.png", full_page=True)
                with page.expect_response(
                    lambda response: response.url.endswith("/guardar/") and response.request.method == "POST"
                ) as saved:
                    panel.get_by_role("button", name="Descartar", exact=True).click()
                assert saved.value.status == 200
                key = f"zone-{first.pk}"
                page.goto(base + f"/alertas/revisiones/{key}/")
                expect(page.get_by_text("Ensayo de descarte", exact=True)).to_be_visible()
                page.locator("#review-note").fill("Corrección con evidencia sintética")
                page.get_by_role("button", name="Guardar corrección").click()
                expect(page.get_by_text("Corrección con evidencia sintética", exact=True)).to_be_visible()

                def review_count():
                    try:
                        return AuditEvent.objects.filter(details__notification_key=key).count()
                    finally:
                        connections.close_all()

                with ThreadPoolExecutor(max_workers=1) as executor:
                    assert executor.submit(review_count).result() == 2
                assert not errors, errors
                browser.close()
            (output / "report.json").write_text(
                json.dumps(
                    {
                        "screenshots": 6,
                        "errors": errors,
                        "draft_preserved": True,
                        "correction_preserved": True,
                    }
                ),
                encoding="utf8",
            )
            print(
                "Tarjeta QA: 6 capturas, borrador estable, descarte y corrección conservados, sin errores JS."
            )
    finally:
        if server is not None:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)


if __name__ == "__main__":
    main()
