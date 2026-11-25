"""Authorized maintenance: verify a restored backup before resetting live zones."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.utils import timezone

from operations.live_zone_delete import delete_zone
from operations.models import Installation, LiveCamera, LiveParkingZone


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("--backup-report", required=True)
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        from scripts.verify_monitor_migration import fingerprint

        report_path = Path(options["backup_report"]).resolve()
        from django.conf import settings

        root = (settings.BASE_DIR / "runtime/backups").resolve()
        if not report_path.is_relative_to(root):
            raise CommandError("El informe debe estar en respaldos privados del proyecto.")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        if not report.get("restored") or not report.get("restored_migrated"):
            raise CommandError("El respaldo no tiene recuperación verificada.")
        expected = json.loads((report_path.parent / "fingerprints.json").read_text(encoding="utf-8"))
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            # Verification helper uses the psycopg connection directly; this check precedes all writes.
            if fingerprint(connection.connection) != expected:
                raise CommandError("La base cambió desde el respaldo. No se borró ninguna plaza.")
            zones = list(LiveParkingZone.objects.select_related("camera").all())
            if options["apply"]:
                now = timezone.now()
                for camera in LiveCamera.objects.select_for_update():
                    camera.sessions.filter(ended_at=None).update(ended_at=now)
                    camera.desired, camera.status = "stopped", "Detenida"
                    camera.generation += 1
                    camera.received_at = camera.result_at = None
                    camera.image_seq = camera.result_seq = 0
                    camera.save()
                for zone in zones:
                    delete_zone(zone)
        self.stdout.write(
            json.dumps(
                {
                    "applied": options["apply"],
                    "deleted_zones": len(zones),
                    "camera_configuration_preserved": True,
                }
            )
        )
