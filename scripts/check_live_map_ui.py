"""Spatial UI QA: synthetic frame/states, real isolated PostgreSQL layout edits."""

import io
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
    from django.utils import timezone
    from PIL import Image, ImageDraw
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.live_map import placements
    from operations.live_state import payload, zone_snapshot
    from operations.management.commands.runlocal import stop_child
    from operations.models import LiveCamera, LiveMapPlacement, LiveParkingZone, LiveSession

    output = ROOT / "runtime/ui/live-map"
    output.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    report = {
        "dataset": "SYNTHETIC frame/states; isolated real layout persistence",
        "screens": [],
        "errors": [],
    }
    server = None
    try:
        password = secrets.token_urlsafe(24)
        users = {
            role: User.objects.create_user("map.qa." + role, password=password, role=role)
            for role in ("admin", "guard")
        }
        camera = LiveCamera.objects.create(
            name="Acceso de prueba",
            endpoint="http://192.168.1.20:8080/video",
            desired="running",
            image_seq=1,
            result_seq=1,
            received_at=timezone.now(),
            result_at=timezone.now(),
        )
        zones = [
            LiveParkingZone.objects.create(
                camera=camera,
                name=f"A{i + 1:02}",
                vertices=[
                    [5 + i % 10 * 9, 10 + i // 10 * 60],
                    [12 + i % 10 * 9, 10 + i // 10 * 60],
                    [12 + i % 10 * 9, 30 + i // 10 * 60],
                    [5 + i % 10 * 9, 30 + i // 10 * 60],
                ],
                is_visitor=i == 1,
            )
            for i in range(20)
        ]
        states = {
            str(z.pk): {"state": "unknown" if i == 19 else "occupied" if i % 2 else "free"}
            for i, z in enumerate(zones)
        }
        LiveSession.objects.create(
            camera=camera, generation=0, created_by=users["admin"], zones=zone_snapshot(camera), states=states
        )
        snapshot = payload(camera)
        snapshot.update(observed=True, image_fresh=True, remaining_ms=3000, preview=None, status="En vivo")
        snapshot["states"] = {k: v["state"] for k, v in states.items()}
        geometry = zones[0].vertices

        def map_data():
            try:
                slots = placements(camera, snapshot["zones"])
                for s in slots:
                    s["state"] = snapshot["states"][str(s["id"])]
                return dict(slots=slots, observed=True, remaining_ms=2000)
            finally:
                connections.close_all()

        image = Image.new("RGB", (1000, 600), "#45525c")
        draw = ImageDraw.Draw(image)
        draw.text((25, 20), "CAMARA SINTETICA - QA", fill="white")
        for i, z in enumerate(zones):
            x = 45 + i % 10 * 90
            y = 90 + i // 10 * 330
            draw.polygon(
                [(x, y), (x + 65, y), (x + 80, y + 125), (x - 10, y + 125)], outline="#e1e5e9", width=3
            )
            if states[str(z.pk)]["state"] == "occupied":
                draw.rounded_rectangle((x + 15, y + 25, x + 48, y + 100), radius=8, fill="#c84455")
        buf = io.BytesIO()
        image.save(buf, format="JPEG")
        jpeg = buf.getvalue()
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
                raise RuntimeError("QA web unavailable")
            with ThreadPoolExecutor(max_workers=1) as executor, sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                for role in ("admin", "guard"):
                    context = browser.new_context()
                    page = context.new_page()
                    page.on("pageerror", lambda e: report["errors"].append(str(e)))
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill(users[role].username)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    page.wait_for_url(base + "/")
                    page.route(
                        "**/monitoreo/vivo/estado/", lambda route: route.fulfill(json={"camera": snapshot})
                    )
                    page.route(
                        "**/monitoreo/vivo/imagen/*/*/",
                        lambda route: route.fulfill(body=jpeg, content_type="image/jpeg"),
                    )
                    page.route(
                        "**/monitoreo/plano/estado/",
                        lambda route: route.fulfill(json=executor.submit(map_data).result()),
                    )
                    page.goto(base + "/monitoreo/vivo/")
                    expect(page.locator(".map-slot")).to_have_count(20)
                    expect(page.locator("[data-map-free]")).to_have_text("10")
                    expect(page.locator("[data-map-occupied]")).to_have_text("9")
                    expect(
                        page.locator(".nav-list").get_by_role("link", name="Cámaras", exact=True)
                    ).to_have_count(0)
                    expect(
                        page.locator(".nav-list").get_by_role("link", name="Zonas", exact=True)
                    ).to_have_count(0)
                    expect(page.locator("[data-map-form]")).to_have_count(1 if role == "admin" else 0)
                    if role == "admin":
                        page.get_by_role("button", name="A01: Libre", exact=True).click()
                        page.locator("#map-x").fill("8")
                        page.locator('[name="accessible"]').check()
                        with page.expect_response("**/monitoreo/plano/guardar/") as response:
                            page.get_by_role("button", name="Guardar distribución", exact=True).click()
                        assert response.value.status == 200
                        expect(
                            page.get_by_role("button", name="A01: Libre, accesible", exact=True)
                        ).to_be_visible()
                    for width in (1440, 768, 390, 320):
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ("light", "dark"):
                            page.evaluate("t=>document.documentElement.dataset.theme=t", theme)
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                                role,
                                width,
                                theme,
                            )
                            name = f"{role}-{width}-{theme}"
                            page.evaluate("window.scrollTo(0,0)")
                            page.screenshot(path=output / (name + ".png"), full_page=True)
                            report["screens"].append(name)
                    page.get_by_role("button", name="Ampliar plano", exact=True).click()
                    assert page.locator(".map-viewport").evaluate("e=>e.scrollWidth>e.clientWidth")
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    page.get_by_role("button", name="Vista completa", exact=True).click()
                    page.unroute("**/monitoreo/plano/estado/")
                    context.set_offline(True)
                    page.wait_for_timeout(2400)
                    expect(page.locator("[data-map-free]")).to_have_text("0")
                    expect(page.locator("[data-map-unknown]")).to_have_text("20")
                    context.close()
                browser.close()
        assert LiveMapPlacement.objects.get(zone=zones[0]).x == 8
        zones[0].refresh_from_db()
        assert zones[0].vertices == geometry
        assert not report["errors"], report["errors"]
        report["result"] = "passed"
        report["offline_unknown"] = True
        print(
            json.dumps(
                {
                    "result": "passed",
                    "screens": len(report["screens"]),
                    "offline_unknown": True,
                    "layout_save_preserves_geometry": True,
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
