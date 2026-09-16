"""QA con PostgreSQL separado, video sintetico y servidor ASGI temporal."""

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
OUTPUT = ROOT / "runtime" / "ui"


def main():
    import django
    from playwright.sync_api import expect, sync_playwright

    django.setup()
    from django.db import connection
    from django.test.utils import setup_databases, teardown_databases

    from accounts.models import User

    OUTPUT.mkdir(parents=True, exist_ok=True)
    database = setup_databases(verbosity=0, interactive=False)
    server = None
    report = {"dataset": "MP4 sintetico; base PostgreSQL de prueba", "viewports": []}
    try:
        password = secrets.token_urlsafe(24)
        for name, role in [("video.admin", "admin"), ("video.guard", "guard")]:
            User.objects.create_user(name, password=password, role=role)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        with tempfile.TemporaryDirectory(prefix="parkvision-video-qa-") as temporary:
            environment = dict(
                os.environ,
                POSTGRES_DB=connection.settings_dict["NAME"],
                PARKVISION_MEDIA_ROOT=temporary,
                PARKVISION_LOCAL_HTTP="true",
            )
            with (OUTPUT / "video-server.log").open("w", encoding="utf-8") as log:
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
                        with urlopen(base + "/acceso/", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("El servidor de QA no inicio; revisar runtime/ui/video-server.log")
                try:
                    with sync_playwright() as playwright:
                        browser = playwright.chromium.launch(channel="msedge", headless=True)
                        report["browser"] = browser.version
                        context = browser.new_context(viewport={"width": 1440, "height": 1000})
                        page = context.new_page()
                        page.set_default_timeout(15000)
                        errors = []
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(base + "/acceso/")
                        recorded = page.evaluate("""async () => {
                            const mime = ['video/mp4;codecs=avc1.42001E', 'video/mp4'].find(
                                value => MediaRecorder.isTypeSupported(value));
                            if (!mime) throw new Error('El navegador no puede generar MP4 de prueba');
                            const canvas = document.createElement('canvas');
                            canvas.width = 640; canvas.height = 360;
                            const ctx = canvas.getContext('2d');
                            const stream = canvas.captureStream(24);
                            const recorder = new MediaRecorder(stream, {mimeType: mime});
                            const chunks = [];
                            recorder.ondataavailable = event => chunks.push(event.data);
                            const stopped = new Promise(resolve => recorder.onstop = resolve);
                            let frame = 0;
                            const draw = () => {
                                ctx.fillStyle = '#45634f'; ctx.fillRect(0, 0, 640, 360);
                                ctx.fillStyle = '#343a3e'; ctx.fillRect(20, 65, 600, 235);
                                ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3;
                                for (let x = 30; x < 620; x += 90) ctx.strokeRect(x, 80, 78, 80);
                                ctx.fillStyle = '#eab952'; ctx.fillRect(25 + frame % 500, 200, 80, 40);
                                ctx.fillStyle = '#ffffff'; ctx.font = '20px sans-serif';
                                ctx.fillText('VIDEO SINTETICO QA - SIN DATOS REALES', 24, 38);
                                frame += 5;
                            };
                            draw(); recorder.start();
                            const timer = setInterval(draw, 1000 / 24);
                            await new Promise(resolve => setTimeout(resolve, 2500));
                            recorder.stop(); await stopped; clearInterval(timer);
                            stream.getTracks().forEach(track => track.stop());
                            return await new Promise(resolve => {
                                const reader = new FileReader();
                                reader.onload = () => resolve(reader.result.split(',')[1]);
                                reader.readAsDataURL(new Blob(chunks, {type: 'video/mp4'}));
                            });
                        }""")
                        fixture = Path(temporary) / "synthetic.mp4"
                        fixture.write_bytes(base64.b64decode(recorded))

                        def login(username):
                            page.locator("#id_username").fill(username)
                            page.locator("#id_password").fill(password)
                            page.get_by_role("button", name="Ingresar al panel").click()
                            expect(page).to_have_url(base + "/")

                        def capture(name):
                            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
                            page.screenshot(path=OUTPUT / f"video-{name}.png", full_page=True)

                        def wait_for_video(expression):
                            deadline = time.monotonic() + 15
                            while time.monotonic() < deadline:
                                if page.evaluate(expression):
                                    return
                                time.sleep(0.1)
                            raise AssertionError(expression)

                        login("video.admin")
                        for name in ["Acceso norte", "Estacionamiento sur"]:
                            page.goto(base + "/camaras/nueva/")
                            page.locator("#id_name").fill(name)
                            page.locator("#id_location").fill("Sector de prueba")
                            page.locator("#id_video").set_input_files(fixture)
                            page.get_by_role("button", name="Guardar video", exact=True).click()
                            expect(page).to_have_url(base + "/camaras/")
                        for width in [1440, 390, 320]:
                            page.set_viewport_size({"width": width, "height": 900})
                            for theme in ["light", "dark"]:
                                page.evaluate(
                                    "theme => localStorage.setItem('parkvision-theme', theme)", theme
                                )
                                page.goto(base + "/monitoreo/")
                                expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                expect(page.locator("video")).to_have_count(2)
                                wait_for_video(
                                    "[...document.querySelectorAll('video')].every(v => v.readyState >= 2 && v.videoWidth > 0 && !v.error)"
                                )
                                player = page.locator("video").first
                                player.evaluate("v => v.play()")
                                wait_for_video("document.querySelector('video').currentTime > 0.2")
                                player.evaluate("v => { v.pause(); v.currentTime = 1; }")
                                wait_for_video(
                                    "Math.abs(document.querySelector('video').currentTime - 1) < 0.25"
                                )
                                page.locator("[data-video-loop]").first.uncheck()
                                assert player.evaluate("v => !v.loop")
                                page.locator("[data-video-loop]").first.check()
                                assert player.evaluate("v => v.loop")
                                capture(f"monitor-{theme}-{width}")
                                for route, name in [
                                    ("/", "dashboard"),
                                    ("/camaras/", "cameras"),
                                    ("/camaras/nueva/", "upload"),
                                    ("/usuarios/", "users"),
                                    ("/configuracion/", "settings"),
                                    ("/historial/", "history"),
                                ]:
                                    assert page.goto(base + route).status == 200
                                    expect(page.locator("html")).to_have_attribute("data-theme", theme)
                                    if not page.evaluate(
                                        "document.documentElement.scrollWidth <= innerWidth"
                                    ):
                                        page.screenshot(path=OUTPUT / "video-overflow.png", full_page=True)
                                        print(
                                            page.evaluate(
                                                "[...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > innerWidth).map(e => ({tag: e.tagName, cls: e.className, right: e.getBoundingClientRect().right})).slice(0, 30)"
                                            )
                                        )
                                        raise AssertionError((route, width))
                                    if name == "upload":
                                        capture(f"upload-{theme}-{width}")
                                report["viewports"].append({"width": width, "theme": theme, "result": "ok"})
                        page.goto(base + "/camaras/")
                        page.get_by_role("link", name="Editar", exact=True).first.click()
                        page.locator("#id_name").fill("Camara editada QA")
                        page.locator("#id_is_enabled").uncheck()
                        page.get_by_role("button", name="Guardar cambios").click()
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        page.get_by_role("button", name="Salir").click()
                        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                        capture("login-dark-mobile")
                        page.get_by_role("button", name="Activar modo claro").click()
                        page.reload()
                        expect(page.locator("html")).to_have_attribute("data-theme", "light")
                        login("video.guard")
                        page.goto(base + "/monitoreo/")
                        expect(page.locator("video")).to_have_count(1)
                        expect(page.get_by_role("link", name="Agregar video")).to_have_count(0)
                        assert page.goto(base + "/camaras/nueva/").status == 403
                        page.get_by_role("button", name="Salir").click()
                        login("video.admin")
                        page.goto(base + "/camaras/")
                        page.get_by_role("link", name="Retirar", exact=True).first.click()
                        page.get_by_role("button", name="Retirar video", exact=True).click()
                        expect(page.locator(".source-row")).to_have_count(1)
                        context.close()
                        blocked = browser.new_context()
                        blocked.add_init_script(
                            "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('Blocked', 'SecurityError'); }});"
                        )
                        page = blocked.new_page()
                        page.on("pageerror", lambda error: errors.append(str(error)))
                        page.goto(base + "/acceso/")
                        page.locator("[data-theme-toggle]").click()
                        expect(page.locator("html")).to_have_attribute("data-theme", "dark")
                        blocked.close()
                        browser.close()
                        assert not errors, errors
                        report["javascript_errors"] = errors
                        report["playback_seek_loop_permissions_theme_storage"] = "ok"
                finally:
                    server.terminate()
                    server.wait(timeout=15)
                    server = None
    finally:
        if server is not None:
            server.terminate()
            server.wait(timeout=15)
        teardown_databases(database, verbosity=0)
    (OUTPUT / "video-results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
