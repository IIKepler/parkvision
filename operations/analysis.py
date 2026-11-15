"""Cola local y endpoints autorizados; este modulo no importa el motor YOLO."""

from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.permissions import administrator_required
from accounts.services import locked_administrator

from .models import AuditEvent, LiveCamera, VideoAnalysis, VideoSource, VisionWorker

ACTIVE = (VideoAnalysis.Status.QUEUED, VideoAnalysis.Status.RUNNING)


def visible_source(request, pk):
    sources = VideoSource.objects.all()
    if not request.user.is_administrator:
        sources = sources.filter(is_enabled=True)
    return get_object_or_404(sources, pk=pk)


def worker_online():
    return VisionWorker.objects.filter(
        name="local", is_running=True, heartbeat_at__gte=timezone.now() - timedelta(seconds=60)
    ).exists()


def serialize_job(job):
    if job is None:
        return None
    return {
        "id": job.pk,
        "status": job.status,
        "label": job.get_status_display(),
        "progress": job.progress,
        "samples": job.samples,
        "duration_ms": job.duration_ms,
        "processed_ms": job.processed_ms,
        "sample_fps": job.sample_fps,
        "model": job.model_name,
        "device": job.device,
        "error": job.error,
        "frames_url": reverse("analysis_frames", args=[job.source_id, job.pk]),
    }


def action_response(request, text, status=200, job=None):
    if "application/json" in request.headers.get("Accept", ""):
        return JsonResponse(
            {"message": text, "analysis": serialize_job(job), "worker_online": worker_online()}, status=status
        )
    (messages.error if status >= 400 else messages.success)(request, text)
    return redirect("monitoring")


@administrator_required
@require_POST
def analysis_start(request, pk):
    with transaction.atomic():
        actor = locked_administrator(request.user)
        source = get_object_or_404(VideoSource, pk=pk)
        job = source.analyses.filter(status__in=ACTIVE).first()
        if job:
            return action_response(request, "Este video ya tiene un análisis en curso.", job=job)
        if not settings.VISION_MODEL_PATH.is_file():
            return action_response(
                request, "El modelo local no está preparado. Ejecuta scripts/prepare_vision.py.", 503
            )
        if not source.video.storage.exists(source.video.name):
            return action_response(request, "El archivo de video no está disponible.", 409)
        job = VideoAnalysis.objects.create(
            source=source,
            requested_by=actor,
            model_name=settings.VISION_MODEL_PATH.name,
            image_size=settings.VISION_IMAGE_SIZE,
        )
        AuditEvent.objects.create(
            actor=actor,
            action=AuditEvent.Action.ANALYSIS_QUEUED,
            details={"video_id": source.pk, "nombre": source.name, "analysis_id": job.pk},
        )
    return action_response(request, "Análisis agregado a la cola local.", 202, job)


@administrator_required
@require_POST
def analysis_cancel(request, pk):
    with transaction.atomic():
        actor = locked_administrator(request.user)
        source = get_object_or_404(VideoSource, pk=pk)
        job = source.analyses.select_for_update().filter(status__in=ACTIVE).first()
        if job:
            job.status = VideoAnalysis.Status.CANCELLED
            job.finished_at = timezone.now()
            job.save(update_fields=["status", "finished_at"])
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.ANALYSIS_CANCELLED,
                details={"video_id": source.pk, "nombre": source.name, "analysis_id": job.pk},
            )
    return action_response(request, "Análisis cancelado.", job=job)


@login_required
@require_GET
def analysis_status(request, pk):
    source = visible_source(request, pk)
    return JsonResponse(
        {
            "analysis": serialize_job(source.analyses.first()),
            "worker_online": worker_online(),
            "live_priority": LiveCamera.objects.filter(is_enabled=True, desired="running").exists(),
        }
    )


@login_required
@require_GET
def analysis_frames(request, pk, analysis_id):
    source = visible_source(request, pk)
    job = get_object_or_404(VideoAnalysis, pk=analysis_id, source=source)
    try:
        start = int(request.GET.get("start_ms", "0"))
        if not 0 <= start <= 2**53:
            raise ValueError
    except ValueError:
        return JsonResponse({"error": "Tiempo inválido."}, status=400)
    end = start + 10000
    # Una muestra previa permite dibujar el intervalo que cruza el borde de la ventana.
    frames = job.frames.filter(timestamp_ms__gte=max(0, start - 1000), timestamp_ms__lt=end)
    return JsonResponse(
        {
            "analysis_id": job.pk,
            "start_ms": start,
            "end_ms": end,
            "frames": list(frames.values("timestamp_ms", "boxes")) if job.status == "completed" else [],
        }
    )
