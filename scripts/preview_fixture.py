"""Base SEPARADA para revisión visual con usuarios ficticios y claves aleatorias."""

import json
import os
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"


def main():
    import django
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    import psycopg

    name = "parkvision_ui_review"
    with psycopg.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname="postgres",
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
    ) as conn:
        if conn.execute("SELECT 1 FROM pg_database WHERE datname=%s", (name,)).fetchone():
            raise SystemExit("La base de revisión ya existe; se conserva. No se reemplaza automáticamente.")
        conn.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
    os.environ["POSTGRES_DB"] = name
    django.setup()
    from django.core.management import call_command

    from accounts.models import User
    from operations.models import Installation

    call_command("migrate", verbosity=0)
    settings = Installation.objects.get(pk=1)
    settings.name = "Recinto ficticio · Revisión visual"
    settings.parking_name = "Datos administrativos de prueba"
    settings.save()
    password = secrets.token_urlsafe(24)
    for username, role, first_name in [
        ("revision.admin", "admin", "Administrador ficticio"),
        ("revision.guardia", "guard", "Guardia ficticio"),
    ]:
        User.objects.create_user(username, password=password, first_name=first_name, role=role)
    (ROOT / "runtime" / "ui-review.json").write_text(
        json.dumps(
            {"database": name, "admin": "revision.admin", "guard": "revision.guardia", "password": password}
        ),
        encoding="utf-8",
    )
    print("Base de revisión creada. Credenciales temporales en runtime/ui-review.json; excluidas de Git.")


if __name__ == "__main__":
    main()
