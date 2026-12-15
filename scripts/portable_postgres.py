"""Ayuda opcional para desarrollo Windows. PostgreSQL aislado dentro de runtime/."""

import argparse
import os
import subprocess
import zipfile
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / "runtime"
BIN = RUNTIME / "postgres" / "pgsql" / "bin"
DATA = RUNTIME / "pgdata"
VERSION = "17.11"


def run(args, *, check=True, **kwargs):
    return subprocess.run(
        [str(a) for a in args], check=check, creationflags=subprocess.CREATE_NO_WINDOW, **kwargs
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "start", "stop", "status"])
    args = parser.parse_args()
    if os.name != "nt":
        parser.exit(1, "Esta ayuda es para Windows; en otros sistemas usa Compose o PostgreSQL nativo.\n")
    config = dotenv_values(ROOT / ".env")
    if not config.get("POSTGRES_PASSWORD"):
        parser.exit(1, "Primero ejecuta scripts/configure.py.\n")
    RUNTIME.mkdir(exist_ok=True)
    if args.action == "prepare":
        if not BIN.exists():
            download_url = (
                f"https://get.enterprisedb.com/postgresql/postgresql-{VERSION}-1-windows-x64-binaries.zip"
            )
            archive = RUNTIME / "postgresql-windows.zip"
            print(f"Descargando PostgreSQL {VERSION} desde EDB para preparación local…", flush=True)
            run(
                [
                    "curl.exe",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "600",
                    "--output",
                    archive,
                    download_url,
                ]
            )
            destination = (RUNTIME / "postgres").resolve()
            with zipfile.ZipFile(archive) as handle:
                # Solo componentes del servidor; nunca ejecutar instaladores globales.
                members = [
                    entry
                    for entry in handle.infolist()
                    if entry.filename.startswith(("pgsql/bin/", "pgsql/lib/", "pgsql/share/"))
                ]
                for entry in members:
                    resolved = (destination / entry.filename).resolve()
                    if not resolved.is_relative_to(destination):
                        raise ValueError("Ruta fuera del destino permitido en el ZIP.")
                handle.extractall(destination, members)
            print("Binarios descargados. ZIP y servidor excluidos de Git.", flush=True)
        if not (DATA / "PG_VERSION").exists():
            password_file = RUNTIME / "pg-init-password.tmp"
            try:
                password_file.write_text(config["POSTGRES_PASSWORD"], encoding="utf-8")
                run(
                    [
                        BIN / "initdb.exe",
                        "-D",
                        DATA,
                        "-U",
                        config["POSTGRES_USER"],
                        "--auth=scram-sha-256",
                        "--encoding=UTF8",
                        "--locale=C",
                        f"--pwfile={password_file}",
                    ]
                )
            finally:
                password_file.unlink(missing_ok=True)
        print("PostgreSQL preparado. Ejecuta start para iniciar solo en 127.0.0.1.")
    elif args.action == "start":
        ctl = [BIN / "pg_ctl.exe", "-D", DATA]
        status = run([*ctl, "status"], check=False, stdout=subprocess.DEVNULL)
        if status.returncode == 3:  # pg_ctl reports that this data directory has no running server.
            run(
                [
                    *ctl,
                    "-l",
                    RUNTIME / "postgres.log",
                    "-o",
                    f"-h 127.0.0.1 -p {int(config['POSTGRES_PORT'])}",
                    "-w",
                    "start",
                ]
            )
        else:
            status.check_returncode()
        import psycopg

        with psycopg.connect(
            host="127.0.0.1",
            port=int(config["POSTGRES_PORT"]),
            user=config["POSTGRES_USER"],
            password=config["POSTGRES_PASSWORD"],
            dbname="postgres",
            autocommit=True,
        ) as conn:
            if not conn.execute(
                "SELECT 1 FROM pg_database WHERE datname=%s", (config["POSTGRES_DB"],)
            ).fetchone():
                conn.execute(
                    psycopg.sql.SQL("CREATE DATABASE {}").format(
                        psycopg.sql.Identifier(config["POSTGRES_DB"])
                    )
                )
        print("Base local disponible. El rol de este helper es de desarrollo; no usar en producción.")
    else:
        run(
            [
                BIN / "pg_ctl.exe",
                "-D",
                DATA,
                *(["-w", "stop", "-m", "fast"] if args.action == "stop" else ["status"]),
            ]
        )


if __name__ == "__main__":
    main()
