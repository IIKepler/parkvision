"""Backup, restore and compare the approved 011/012 additive migrations.

Creates a private backup and a NEW recovery database, never replaces an existing DB.
--apply migrates the operational DB only after restoration and content verification.
Recovery database and dump are retained for deliberate operator review.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def fingerprint(conn, limits=None):
    from psycopg import sql

    names = [
        r[0]
        for r in conn.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename")
    ]
    result = {}
    for table in names:
        if limits is not None and table not in limits:
            continue
        columns = limits[table]["columns"] if limits else [
            row[0] for row in conn.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",
                (table,),
            )
        ]
        has_id = bool(
            conn.execute(
                "SELECT 1 FROM information_schema.columns WHERE table_schema='public' AND table_name=%s AND column_name='id'",
                (table,),
            ).fetchone()
        )
        maximum = (
            limits[table]["max_id"]
            if limits
            else conn.execute(sql.SQL("SELECT max(id) FROM {}").format(sql.Identifier(table))).fetchone()[0]
            if has_id
            else None
        )
        query = sql.SQL(
            "SELECT row_to_json(t)::text FROM (SELECT {} FROM {}) t WHERE id <= %s ORDER BY id"
            if has_id
            else "SELECT row_to_json(t)::text FROM (SELECT {} FROM {}) t ORDER BY 1"
        ).format(sql.SQL(", ").join(map(sql.Identifier, columns)), sql.Identifier(table))
        count = 0
        digest = hashlib.sha256()
        with conn.cursor() as cursor:
            cursor.execute(query, (maximum if maximum is not None else -1,) if has_id else None)
            for row in cursor:
                digest.update(row[0].encode())
                digest.update(b"\n")
                count += 1
        result[table] = {"count": count, "sha256": digest.hexdigest(), "max_id": maximum, "columns": columns}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--label", choices=["012", "013_visits", "013_map", "013_reset", "013_map_edit", "013_map_vertices", "013_channels"], default="012")
    args = parser.parse_args()
    import django

    django.setup()
    import psycopg
    from django.conf import settings
    from psycopg import sql

    config = settings.DATABASES["default"]
    values = dict(host=config["HOST"], port=config["PORT"], user=config["USER"], password=config["PASSWORD"])
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    recovery = "parkvision_restore_" + args.label + "_" + stamp
    assert recovery != config["NAME"]
    directory = ROOT / "runtime/backups" / ("increment" + args.label + "_" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    dump = directory / "before.dump"
    report = {
        "restore_database": recovery,
        "apply_requested": args.apply,
        "restored": False,
        "restored_migrated": False,
        "operational_migrated": False,
    }
    environment = dict(os.environ, PGPASSWORD=config["PASSWORD"])
    flags = ["-h", str(config["HOST"]), "-p", str(config["PORT"]), "-U", config["USER"]]
    binary = ROOT / "runtime/postgres/pgsql/bin"

    def run(arguments, filename, env=environment):
        with (directory / filename).open("w", encoding="utf-8") as log:
            subprocess.run(
                [str(v) for v in arguments],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=log,
                check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )

    try:
        with psycopg.connect(**values, dbname=config["NAME"]) as source:
            source.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            snapshot = source.execute("SELECT pg_export_snapshot()").fetchone()[0]
            run(
                [
                    binary / "pg_dump.exe",
                    *flags,
                    "-d",
                    config["NAME"],
                    "-Fc",
                    "--snapshot",
                    snapshot,
                    "-f",
                    dump,
                ],
                "backup.log",
            )
            original = fingerprint(source)
        with psycopg.connect(**values, dbname="postgres", autocommit=True) as system:
            if system.execute("SELECT 1 FROM pg_database WHERE datname=%s", (recovery,)).fetchone():
                raise RuntimeError("Recovery DB already exists; nothing replaced.")
            system.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(recovery)))
        run(
            [
                binary / "pg_restore.exe",
                *flags,
                "-d",
                recovery,
                "--no-owner",
                "--no-privileges",
                "--exit-on-error",
                dump,
            ],
            "restore.log",
        )
        with psycopg.connect(**values, dbname=recovery) as restored:
            if fingerprint(restored) != original:
                raise RuntimeError("Restored content differs from backup snapshot.")
        report["restored"] = True
        run(
            [sys.executable, "-B", "manage.py", "migrate", "--noinput"],
            "migrate-recovery.log",
            dict(environment, POSTGRES_DB=recovery),
        )
        with psycopg.connect(**values, dbname=recovery) as restored:
            if fingerprint(restored, original) != original:
                raise RuntimeError("An existing row changed after recovery migration.")
        report["restored_migrated"] = True
        report["previous_tables"] = len(original)
        report["previous_rows"] = sum(item["count"] for item in original.values())
        if args.apply:
            with psycopg.connect(**values, dbname=config["NAME"]) as source:
                if fingerprint(source) != original:
                    raise RuntimeError(
                        "Operational data changed during verification. Take a fresh backup before applying."
                    )
            run([sys.executable, "-B", "manage.py", "migrate", "--noinput"], "migrate-operational.log")
            with psycopg.connect(**values, dbname=config["NAME"]) as source:
                if fingerprint(source, original) != original:
                    raise RuntimeError(
                        "Existing operational rows differ; review private report before any recovery."
                    )
            report["operational_migrated"] = True
        (directory / "fingerprints.json").write_text(
            json.dumps(original, indent=2, default=str), encoding="utf-8"
        )
        print(
            json.dumps(
                {
                    "result": "verified",
                    "tables": report["previous_tables"],
                    "rows": report["previous_rows"],
                    "applied": report["operational_migrated"],
                    "private_report": str(directory / "report.json"),
                }
            )
        )
    finally:
        (directory / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
