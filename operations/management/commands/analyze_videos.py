import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils import timezone

from operations.models import AuditEvent, VideoAnalysis, VideoSource, VisionWorker, ZoneEvaluation
from operations.vision import LocalDetector, claim_job, heartbeat, process_job
from operations.zones_engine import claim_evaluation, enqueue_analysis, evaluate

LOCK_ID = 726041


class Command(BaseCommand):
    help = "Procesa la cola local de videos. No descarga modelos ni inicia servidores web."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true", help="Procesar como máximo un trabajo y salir.")
        parser.add_argument("--video", type=int, help="Analizar un video por ID y salir (operador local).")

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(%s)", [LOCK_ID])
            if not cursor.fetchone()[0]:
                raise CommandError("Ya hay un procesador de videos conectado a esta base.")
        try:
            ZoneEvaluation.objects.filter(status="running").update(status="queued")
            VideoAnalysis.objects.filter(status="running").update(
                status="failed",
                error="El análisis se interrumpió. Puedes volver a analizar el video.",
                finished_at=timezone.now(),
            )
            detector = None
            target_id = None
            if options["video"] is not None:
                try:
                    source = VideoSource.objects.get(pk=options["video"])
                except VideoSource.DoesNotExist:
                    raise CommandError("El video indicado no existe.") from None
                job = source.analyses.filter(status="queued").first()
                if job is None:
                    job = VideoAnalysis.objects.create(
                        source=source,
                        model_name=settings.VISION_MODEL_PATH.name,
                        image_size=settings.VISION_IMAGE_SIZE,
                    )
                    AuditEvent.objects.create(
                        action=AuditEvent.Action.ANALYSIS_QUEUED,
                        details={
                            "video_id": source.pk,
                            "nombre": source.name,
                            "analysis_id": job.pk,
                            "origen": "consola_local",
                        },
                    )
                target_id = job.pk
            self.stdout.write("Procesador local iniciado.")
            while True:
                heartbeat()
                evaluation = claim_evaluation() if target_id is None else None
                if evaluation:
                    evaluate(evaluation)
                    if options["once"]:
                        break
                    continue
                job = claim_job(target_id)
                if job:
                    if detector is None:
                        try:
                            detector = LocalDetector()
                        except Exception as error:
                            VideoAnalysis.objects.filter(pk=job.pk, status="running").update(
                                status="failed",
                                error="No se pudo cargar YOLO. Revisa el modelo y las dependencias locales.",
                                finished_at=timezone.now(),
                            )
                            raise CommandError(str(error)) from error
                    self.stdout.write(f"Analizando video {job.source_id}, trabajo {job.pk}.")
                    process_job(job, detector)
                    job = VideoAnalysis.objects.filter(pk=job.pk).first()
                    if job is not None and job.status == "completed":
                        enqueue_analysis(job)
                if options["once"] or target_id is not None:
                    break
                if not job:
                    time.sleep(2)
        except KeyboardInterrupt:
            VideoAnalysis.objects.filter(status="running").update(
                status="failed",
                error="El procesador se detuvo. Puedes volver a analizar el video.",
                finished_at=timezone.now(),
            )
        finally:
            VisionWorker.objects.filter(name="local").update(is_running=False, heartbeat_at=timezone.now())
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_unlock(%s)", [LOCK_ID])
        if (
            options["video"] is not None
            and VideoAnalysis.objects.filter(pk=target_id, status="failed").exists()
        ):
            raise CommandError("El análisis falló. Consulta su estado y el registro local.")
