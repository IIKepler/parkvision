"""Spatial editor with real persistence in isolated PostgreSQL; no camera connection."""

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
    from django.urls import reverse
    from playwright.sync_api import expect, sync_playwright

    from accounts.models import User
    from operations.management.commands.runlocal import stop_child
    from operations.models import LiveCamera, LiveMapPlacement, LiveParkingZone

    output = ROOT / "runtime/ui/spatial-editor"
    output.mkdir(parents=True, exist_ok=True)

    def corner_positions(page):
        return page.locator("[data-map-vertex]").evaluate_all(
            "nodes=>nodes.map(node=>{const c=node.querySelector('circle');return [Number(c.getAttribute('cx'))/10,Number(c.getAttribute('cy'))/6];})"
        )

    def drag_vertex(page, index, dx, dy):
        handle = page.locator(f'[data-map-vertex="{index}"]')
        handle.scroll_into_view_if_needed()
        before = corner_positions(page)
        bounds = handle.bounding_box()
        x, y = bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + dx, y + dy, steps=5)
        page.mouse.up()
        after = corner_positions(page)
        assert sum(abs(a - b) for a, b in zip(before[index], after[index], strict=True)) > 0.02, (
            before,
            after,
        )
        for other in range(4):
            if other != index:
                assert max(abs(a - b) for a, b in zip(before[other], after[other], strict=True)) < 0.002, (
                    other,
                    before,
                    after,
                )

    def select_space(page, identity):
        if not page.locator("[data-map-form]").is_visible():
            page.locator("[data-map-editor] summary").click()
        page.locator('[data-map-form] [name="zone"]').select_option(str(identity))

    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"dataset": "SYNTHETIC plazas; isolated PostgreSQL; stopped camera", "screens": [], "errors": []}
    try:
        password = secrets.token_urlsafe(24)
        users = {
            role: User.objects.create_user("spatial.qa." + role, password=password, role=role)
            for role in ("admin", "guard")
        }
        camera = LiveCamera.objects.create(endpoint="http://192.168.1.20:8080/video", desired="stopped")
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
        # Existing rotated space is a fixture; numeric geometry is not part of the visible editor.
        LiveMapPlacement.objects.create(zone=zones[0], x=8, y=10, width=8.2, height=22.5, angle=15)
        geometry = list(LiveParkingZone.objects.values())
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
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="msedge", headless=True)
                report["browser"] = browser.version
                for role in ("admin", "guard"):
                    context = browser.new_context()
                    page = context.new_page()
                    page.on("pageerror", lambda error: report["errors"].append(str(error)))
                    page.goto(base + "/acceso/")
                    page.locator("#id_username").fill(users[role].username)
                    page.locator("#id_password").fill(password)
                    page.get_by_role("button", name="Ingresar al panel").click()
                    page.wait_for_url(base + "/")
                    if role == "admin":
                        requested = []
                        page.on("request", lambda request: requested.append(request.url))
                        page.goto(base + reverse("live_plazas"))
                        expect(page.locator(".map-slot")).to_have_count(20)
                        expect(page.locator("[data-map-unknown]")).to_have_text("20")
                        expect(
                            page.locator("[data-live-monitor], [data-live-action], [data-live-image]")
                        ).to_have_count(0)
                        page.get_by_role("button", name="A01: Sin observación", exact=True).click()
                        form = page.locator("[data-map-form]")
                        expect(form.locator("input:visible")).to_have_count(1)
                        report["geometry_panel_hidden"] = True
                        form.locator('[name="name"]').fill("A01 accesible")
                        form.locator('[name="kind"]').select_option("accessible")
                        with page.expect_response("**/monitoreo/plano/guardar/") as saved:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert saved.value.status == 200
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        slot = page.get_by_role(
                            "button", name="A01 accesible: Sin observación, accesible", exact=True
                        )
                        expect(slot).to_be_visible()
                        slot.scroll_into_view_if_needed()
                        bounds = slot.bounding_box()
                        page.mouse.move(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2)
                        page.mouse.down()
                        page.mouse.move(
                            bounds["x"] + bounds["width"] / 2 + 30,
                            bounds["y"] + bounds["height"] / 2 + 10,
                            steps=4,
                        )
                        page.mouse.up()
                        assert float(form.locator('[name="x"]').input_value()) > 8
                        with page.expect_response("**/monitoreo/plano/guardar/") as dragged:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert dragged.value.status == 200, dragged.value.text()
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        select_space(page, zones[0].pk)
                        expect(page.locator("[data-map-vertex]")).to_have_count(4)
                        assert all("%" not in text for text in form.locator("label").all_text_contents())
                        for index, delta in enumerate([(8, 7), (-10, 8), (-8, -8), (10, -8)]):
                            drag_vertex(page, index, *delta)
                        before_keyboard = corner_positions(page)
                        page.locator('[data-map-vertex="0"]').focus()
                        page.keyboard.press("ArrowRight")
                        after_keyboard = corner_positions(page)
                        assert after_keyboard[0][0] > before_keyboard[0][0]
                        expected_corners = corner_positions(page)
                        with page.expect_response("**/monitoreo/plano/guardar/") as shaped:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert shaped.value.status == 200, shaped.value.text()
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        page.reload()
                        select_space(page, zones[0].pk)
                        for expected, actual in zip(expected_corners, corner_positions(page), strict=True):
                            assert max(abs(a - b) for a, b in zip(expected, actual, strict=True)) < 0.002
                        report["four_independent_vertices_keyboard_reload"] = True
                        page.get_by_role("button", name="Nueva plaza", exact=True).click()
                        form.locator('[name="name"]').fill("Visita del plano")
                        form.locator('[name="kind"]').select_option("visitor")
                        with page.expect_response("**/monitoreo/plano/guardar/") as created:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert created.value.status == 200
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        expect(page.locator(".map-slot")).to_have_count(21)
                        page.reload()
                        expect(
                            page.get_by_role(
                                "button", name="Visita del plano: Sin observación, visita", exact=True
                            )
                        ).to_be_visible()
                        edge_slot = page.get_by_role(
                            "button", name="Visita del plano: Sin observación, visita", exact=True
                        )
                        edge_slot.scroll_into_view_if_needed()
                        bounds = edge_slot.bounding_box()
                        page.mouse.move(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2)
                        page.mouse.down()
                        page.mouse.move(10, 10, steps=5)
                        page.mouse.up()
                        with page.expect_response("**/monitoreo/plano/guardar/") as edge_saved:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert edge_saved.value.status == 200, edge_saved.value.text()
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        edge_slot.click()
                        drag_vertex(page, 1, -6, 6)
                        with page.expect_response("**/monitoreo/plano/guardar/") as rotated_shape:
                            page.get_by_role("button", name="Guardar plaza", exact=True).click()
                        assert rotated_shape.value.status == 200, rotated_shape.value.text()
                        expect(form.locator('[type="submit"]')).to_be_enabled()
                        page.get_by_role("button", name="Nueva plaza", exact=True).click()
                        expect(page.locator(".map-slot")).to_have_count(22)
                        page.get_by_role("button", name="Cancelar", exact=True).click()
                        expect(page.locator(".map-slot")).to_have_count(21)
                        select_space(page, zones[0].pk)
                        assert not any("/monitoreo/vivo/" in url for url in requested), requested
                        report["create_edit_drag_reload"] = True
                        snapshot = page.request.get(base + reverse("live_map_state")).json()
                    else:
                        assert page.request.get(base + reverse("live_plazas")).status == 403
                        expect(page.locator("[data-map-form], [data-map-new]")).to_have_count(0)
                        expect(page.locator(".map-slot")).to_have_count(21)
                        report["guard_read_only"] = True
                    for width in (1440, 390, 320):
                        page.set_viewport_size({"width": width, "height": 1000})
                        for theme in ("light", "dark"):
                            page.evaluate("value => document.documentElement.dataset.theme=value", theme)
                            page.evaluate("document.activeElement?.blur(); window.scrollTo(0,0)")
                            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                                role,
                                width,
                                theme,
                            )
                            name = f"{role}-{width}-{theme}"
                            page.screenshot(path=output / (name + ".png"), full_page=True)
                            report["screens"].append(name)
                    page.get_by_role("button", name="Ampliar plano", exact=True).click()
                    assert page.locator(".map-viewport").evaluate("e=>e.scrollWidth>e.clientWidth")
                    page.get_by_role("button", name="Vista completa", exact=True).click()
                    # Controlled freshness only; no claim of real detector accuracy.
                    fake = dict(snapshot, observed=True, remaining_ms=2000)
                    fake["slots"] = [
                        dict(slot, state="free" if index == 0 else "unknown")
                        for index, slot in enumerate(snapshot["slots"])
                    ]
                    pattern = "**/monitoreo/plano/estado/"
                    page.route(pattern, lambda route: route.fulfill(json=fake))
                    expect(page.locator("[data-map-free]")).to_have_text("1")
                    page.unroute(pattern)
                    context.set_offline(True)
                    page.wait_for_timeout(2300)
                    expect(page.locator("[data-map-free]")).to_have_text("0")
                    expect(page.locator("[data-map-unknown]")).to_have_text("21")
                    context.close()
                browser.close()
        assert list(LiveParkingZone.objects.values()) == geometry
        camera.refresh_from_db()
        assert camera.desired == "stopped" and camera.image_seq == 0
        assert LiveMapPlacement.objects.filter(
            zone__isnull=True, name="Visita del plano", is_visitor=True
        ).exists()
        assert LiveMapPlacement.objects.get(zone=zones[0]).x > 8
        assert not report["errors"], report["errors"]
        report.update(result="passed", offline_unknown=True, camera_and_geometry_unchanged=True)
        print(
            json.dumps(
                {key: value for key, value in report.items() if key not in ("errors", "dataset", "screens")}
                | {"screens": len(report["screens"])}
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
