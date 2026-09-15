"""Genera secretos locales sin imprimirlos ni sobrescribir una configuración."""

import argparse
import secrets
from pathlib import Path

root = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--local-http", action="store_true", help="Solo desarrollo en loopback.")
    parser.add_argument("--port", type=int, default=5432, help="Puerto de PostgreSQL.")
    args = parser.parse_args()
    values = (root / ".env.example").read_text(encoding="utf-8")
    values = values.replace("CAMBIAR_CLAVE_DJANGO", secrets.token_urlsafe(64))
    values = values.replace("CAMBIAR_CLAVE_POSTGRES", secrets.token_urlsafe(36))
    values = values.replace("CAMBIAR_CLAVE_ADMIN_POSTGRES", secrets.token_urlsafe(36))
    values = values.replace("POSTGRES_PORT=5432", f"POSTGRES_PORT={args.port}")
    if args.local_http:
        values = values.replace("PARKVISION_LOCAL_HTTP=false", "PARKVISION_LOCAL_HTTP=true")
    try:
        with (root / ".env").open("x", encoding="utf-8") as handle:
            handle.write(values)
    except FileExistsError:
        parser.exit(1, "Ya existe .env; se conserva sin cambios.\n")
    print(".env creado con secretos aleatorios. No contiene una cuenta ni contraseña de acceso web.")


if __name__ == "__main__":
    main()
