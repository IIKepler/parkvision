"""QA del dashboard con datos sintéticos por rol, PostgreSQL aislado y Edge."""

import copy
import json
import os
import secrets
import socket
import subprocess
import sys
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
    from django.utils import timezone
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.live_state import zone_snapshot
    from operations.management.commands.runlocal import stop_child
    from operations.models import LiveCamera, LiveParkingZone, LiveSession
    from operations.monitor_metrics import summary

    output = ROOT / "runtime/ui/dashboard-visual"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"dataset": "Synthetic dashboard states, not field measurements", "screens": [], "errors": []}
    try:
        password = secrets.token_urlsafe(24)
        users = {
            role: User.objects.create_user("dashboard." + role, password=password, role=role)
            for role in ("admin", "guard")
        }
        camera = LiveCamera.objects.create(
            name="Acceso de prueba",
            endpoint="http://192.168.1.25:8080/video",
            desired="running",
            status="En vivo",
            image_seq=1,
            result_seq=1,
            received_at=timezone.now(),
            result_at=timezone.now(),
        )
        zones = [
            LiveParkingZone.objects.create(
                camera=camera, name="Plaza " + str(i), vertices=[[1, 1], [10, 1], [10, 10], [1, 10]]
            )
            for i in range(3)
        ]
        LiveSession.objects.create(
            camera=camera,
            generation=0,
            created_by=users["admin"],
            zones=zone_snapshot(camera),
            states={
                str(z.pk): {"state": state}
                for z, state in zip(zones, ("free", "occupied", "unknown"), strict=True)
            },
        )
        snapshots = {role: summary(user) for role, user in users.items()}
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        # Serve the source assets under test even when a prior collectstatic exists.
        env = dict(
            os.environ, POSTGRES_DB=connection.settings_dict["NAME"], PARKVISION_LOCAL_HTTP="true", DJANGO_DEBUG="true"
        )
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
                raise RuntimeError("Dashboard QA server unavailable")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                for role in ("admin", "guard"):
                    page = browser.new_page()
                    page.on("pageerror", lambda err: report["errors"].append(str(err)))
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill(users[role].username)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    data = copy.deepcopy(snapshots[role])
                    data["visits_open"] = 3
                    data["live"]["camera"]["observation_ms"] = None
                    data["live"]["channels"] = [
                        {"slot": 2, "name": "Cámara 2", "status": "En vivo · sin análisis reciente"},
                    ]
                    prefix = []
                    if role == "admin":
                        data["live"]["visible_vehicles"] = 3
                        data["live"]["vehicles_ms"] = None
                        prefix = ["3"]

                    def metrics(route):
                        route.fulfill(json=data)

                    page.route("**/monitoreo/metricas/", metrics)
                    page.goto(base + "/")
                    expect(page.locator(".occupancy-center strong")).to_have_text("50%")
                    expect(page.get_by_role("heading", name="Cámara 2", exact=True)).to_be_visible()
                    expect(page.locator(".dashboard-kpis").first.locator("strong")).to_have_text(
                        prefix + ["1", "1", "1", "0", "3"]
                    )
                    expect(page.get_by_role("heading", name="Administración", exact=True)).to_have_count(
                        1 if role == "admin" else 0
                    )
                    expect(page.get_by_role("navigation", name="Acciones principales")).to_have_count(0)
                    expect(page.get_by_text("Visitas en curso", exact=True)).to_be_visible()
                    link = page.locator('.nav-list a[href="/monitoreo/"]')
                    link.focus()
                    page.wait_for_timeout(2200)
                    expect(link).to_be_focused()
                    for width in (1440, 768, 390, 320):
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ("light", "dark"):
                            page.evaluate("(t)=>document.documentElement.dataset.theme=t", theme)
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                                role,
                                width,
                                theme,
                            )
                            name = f"{role}-{width}-{theme}"
                            page.screenshot(path=output / (name + ".png"), full_page=True)
                            report["screens"].append(name)
                    current = data["live"]["camera"]
                    current["observation_ms"] = 600
                    if role == "admin":
                        data["live"]["vehicles_ms"] = 600
                    expect(page.locator(".occupancy-center strong")).to_have_text("—", timeout=4000)
                    if role == "admin":
                        expect(page.locator(".vehicles strong")).to_have_text("—")
                    current["observation_ms"] = None
                    if role == "admin":
                        data["live"]["vehicles_ms"] = None
                    expect(page.locator(".occupancy-center strong")).to_have_text("50%", timeout=4000)
                    page.unroute("**/monitoreo/metricas/", metrics)

                    def failure(route):
                        route.fulfill(status=503, body="")

                    page.route("**/monitoreo/metricas/", failure)
                    expect(page.locator("[data-metrics-status]")).to_contain_text("Sin conexión")
                    expect(page.locator(".occupancy-center strong")).to_have_text("—")
                    if role == "admin":
                        expect(page.locator(".vehicles strong")).to_have_text("—")
                    page.unroute("**/monitoreo/metricas/", failure)
                    page.route("**/monitoreo/metricas/", metrics)
                    expect(page.locator(".occupancy-center strong")).to_have_text("50%", timeout=4000)
                    current.update(free=0, occupied=0, unknown=3, occupancy=None, coverage=0)
                    page.reload()
                    expect(page.locator(".occupancy-center strong")).to_have_text("—")
                    expect(page.locator(".dashboard-kpis").first.locator("strong")).to_have_text(
                        prefix + ["0", "0", "3", "0", "3"]
                    )
                    data["live"]["camera"] = None
                    data["live"]["channels"] = []
                    page.reload()
                    expect(page.get_by_text("Sin cámaras configuradas", exact=True)).to_be_visible()
                    expect(page.locator(".dashboard-kpis").first.locator("strong")).to_have_text(
                        prefix + ["—", "—", "—", "0", "3"]
                    )
                    page.unroute("**/monitoreo/metricas/", metrics)
                    page.route("**/monitoreo/metricas/", lambda route: route.fulfill(status=503, body=""))
                    page.reload()
                    expect(page.locator("[data-metrics-status]")).to_contain_text("Sin conexión")
                    page.close()
                browser.close()
        assert not report["errors"], report["errors"]
        (output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        print(
            "Dashboard QA aprobado: 16 capturas, roles/temas/tamaños, desconocido, ausencia de datos, error y foco."
        )
    finally:
        if server is not None:
            stop_child(server)
        connections.close_all()
        teardown_databases(database, verbosity=0)


if __name__ == "__main__":
    main()
