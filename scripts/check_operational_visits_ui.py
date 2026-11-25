"""Edge QA with fictitious contacts and an isolated PostgreSQL database."""

import json
import os
import secrets
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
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
    from django.utils import timezone
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import OperationalVisit

    output = ROOT / "runtime/ui/operational-visits"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    report = {"dataset": "FICTITIOUS contacts, isolated PostgreSQL", "screens": [], "errors": []}
    server = None
    try:
        password = secrets.token_urlsafe(24)
        users = {
            role: User.objects.create_user("visits.qa." + role, password=password, role=role)
            for role in ("guard", "admin")
        }
        guard_id = users["guard"].pk

        def seed():
            try:
                now = timezone.now()
                visit = OperationalVisit.objects.create(
                    declared_name="Persona FICTICIA Privada",
                    phone="+56900000000",
                    plate="TEST-01",
                    duration_seconds=7200,
                    started_at=now - timedelta(seconds=7196),
                    due_at=now + timedelta(seconds=4),
                    registered_by_id=guard_id,
                )
                return visit.pk
            finally:
                connections.close_all()

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with (output / "server.log").open("w", encoding="utf-8") as log:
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
                    os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LOCAL_HTTP="true"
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
                raise RuntimeError("QA server unavailable")
            with ThreadPoolExecutor(max_workers=1) as executor, sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                for role in ("guard", "admin"):
                    context = browser.new_context()
                    page = context.new_page()
                    page.on("pageerror", lambda e: report["errors"].append(str(e)))
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill(users[role].username)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    page.wait_for_url(base + "/")
                    if role == "guard":
                        executor.submit(seed).result()
                    page.goto(base + "/visitas/")
                    if role == "guard":
                        expect(page.locator(".visit-contact")).to_have_count(1)
                        context.set_offline(True)
                        page.wait_for_timeout(4500)
                        expect(page.locator(".visit-contact")).to_have_count(0)
                        expect(page.get_by_text("Plazo alcanzado", exact=True).first).to_be_visible()
                        report["offline_concealment"] = True
                        context.set_offline(False)
                        page.reload()
                        expect(page.locator(".visit-contact")).to_have_count(0)
                        payload = page.request.get(base + "/visitas/estado/").json()
                        assert all("contact" not in item for item in payload["items"])
                        assert page.request.get(base + "/visitas/estado/?history=1").status == 403
                        page.locator("#id_declared_name").fill("Registro FICTICIO Manual")
                        page.locator("#id_phone").fill("+56 9 0000 0001")
                        page.locator("#id_plate").fill("TEST-02")
                        page.locator("#id_duration").fill("5")
                        page.locator("#id_confirm_entry").check()
                        page.get_by_role("button", name="Registrar ingreso", exact=True).click()
                        expect(page.get_by_text("Registro FICTICIO Manual", exact=True)).to_be_visible()
                        card = page.locator(".operational-visit-card").filter(
                            has_text="Registro FICTICIO Manual"
                        )
                        card.get_by_role("button", name="Registrar salida").click()
                        expect(page.locator("#visit-exit-dialog")).to_be_visible()
                        page.get_by_role("button", name="Cancelar", exact=True).click()
                        expect(card).to_be_visible()
                        card.get_by_role("button", name="Registrar salida").click()
                        page.get_by_role("button", name="Confirmar salida", exact=True).click()
                        expect(page.get_by_text("Registro FICTICIO Manual", exact=True)).to_have_count(0)
                    else:
                        page.get_by_role("button", name="Ver historial", exact=True).click()
                        expect(page.get_by_text("Persona FICTICIA Privada", exact=True)).to_be_visible()
                        expect(page.get_by_text("Registro FICTICIO Manual", exact=True)).to_be_visible()
                        report["admin_retains_details"] = True
                    for width in (1440, 390, 320):
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ("light", "dark"):
                            page.evaluate("t=>document.documentElement.dataset.theme=t", theme)
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                                role,
                                width,
                                theme,
                            )
                            name = f"{role}-{width}-{theme}"
                            page.screenshot(path=output / (name + ".png"), full_page=True)
                            report["screens"].append(name)
                    context.close()
                browser.close()
        assert not report["errors"], report["errors"]
        report["result"] = "passed"
        print(
            json.dumps(
                {
                    "result": "passed",
                    "screens": len(report["screens"]),
                    "offline_concealment": True,
                    "admin_history": True,
                }
            )
        )
    finally:
        if server:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)
        (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
