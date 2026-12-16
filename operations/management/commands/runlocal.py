"""Arranque local conjunto; la inferencia sigue en un proceso separado."""

import os
import socket
import subprocess
import sys
import time

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection

from operations.management.commands.analyze_videos import LOCK_ID


def processor_running(lock_id=LOCK_ID):
    # El heartbeat puede seguir fresco después de cerrar el proceso.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_lock(%s)", [lock_id])
        if not cursor.fetchone()[0]:
            return True
        cursor.execute("SELECT pg_advisory_unlock(%s)", [lock_id])
        return False


def stop_child(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        # El ejecutable del venv en Windows puede crear un hijo Python real.
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=False,
        )
    else:
        process.terminate()
    process.wait(timeout=15)


class Command(BaseCommand):
    help = "Inicia web y YOLO juntos en localhost. Mantener esta terminal abierta."
    requires_migrations_checks = True

    def add_arguments(self, parser):
        parser.add_argument("--port", type=int, default=8000)

    def handle(self, *args, **options):
        if not settings.LOCAL_HTTP:
            raise CommandError("runlocal requiere PARKVISION_LOCAL_HTTP=true; no usar para servir en red.")
        port = options["port"]
        if not 1 <= port <= 65535:
            raise CommandError("El puerto debe estar entre 1 y 65535.")
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError as error:
                raise CommandError(
                    f"El puerto {port} no está disponible. Cierra el servidor anterior o usa --port {port + 1}."
                ) from error
        try:
            connection.ensure_connection()
            online = processor_running()
        except DatabaseError as error:
            raise CommandError(
                "PostgreSQL no responde. Para la instalación portátil: python scripts/portable_postgres.py start"
            ) from error
        local_weights = settings.VISION_MODEL_PATH.is_file()
        if settings.LIVE_INFERENCE == "local" and not local_weights:
            raise CommandError(
                "Falta el modelo local. Ejecuta python scripts/prepare_vision.py explícitamente."
            )
        call_command("collectstatic", interactive=False, verbosity=0)
        children = []

        def launch(name, arguments):
            process = subprocess.Popen(
                [sys.executable, "-u", *arguments],
                cwd=settings.BASE_DIR,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            children.append((name, process))

        try:
            if settings.LIVE_INFERENCE == "browser":
                from operations.browser_inference import ASSETS, asset_path

                if not all(asset_path(name).is_file() for name in (*ASSETS, "yolo26s.onnx")):
                    raise CommandError("Faltan recursos ONNX del navegador. Consulta docs/YOLO_NAVEGADOR.md.")
            elif not online and local_weights:
                launch("YOLO", ["manage.py", "analyze_videos"])
            elif online:
                self.stdout.write("Se reutiliza el procesador YOLO que ya está activo.")
            from operations.live_worker import LOCK_ID as LIVE_LOCK

            if not processor_running(LIVE_LOCK):
                launch("Cámara en vivo", ["manage.py", "monitor_live_camera"])
            launch(
                "Web",
                [
                    "-m",
                    "uvicorn",
                    "config.asgi:application",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--no-proxy-headers",
                ],
            )
            self.stdout.write(f"ParkVision: http://127.0.0.1:{port}/acceso/ (Ctrl+C para detener)")
            while True:
                for name, process in children:
                    code = process.poll()
                    if code is not None:
                        raise CommandError(
                            f"{name} se detuvo (código {code}). Revisa el error mostrado arriba."
                        )
                time.sleep(1)
        except KeyboardInterrupt:
            self.stdout.write("Deteniendo los procesos iniciados por runlocal.")
        finally:
            for _, process in reversed(children):
                stop_child(process)
