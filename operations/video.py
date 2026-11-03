"""Entrega privada por rangos. La decodificacion ocurre en el navegador."""

import asyncio
import logging
import re
from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from accounts.permissions import administrator_required
from accounts.services import locked_administrator

from .forms import VideoSourceEditForm, VideoSourceForm
from .models import AuditEvent, PresenceAlert, ProcessingAlert, SimulationSession, VideoSource, ZoneEvaluation
from .visits import delete_entry_history, entry_history_counts

logger = logging.getLogger(__name__)


@login_required
def camera_list(request):
    return render(
        request,
        "operations/cameras.html",
        {
            "title": "Cámaras",
            "nav": "cameras",
            "page_obj": Paginator(VideoSource.objects.all(), 12).get_page(request.GET.get("page")),
        },
    )


@administrator_required
@require_http_methods(["GET", "POST"])
def camera_create(request):
    form = VideoSourceForm(request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        source = form.save(commit=False)
        source.size = form.cleaned_data["video"].size
        try:
            with transaction.atomic():
                source.created_by = locked_administrator(request.user)
                source.save()
                AuditEvent.objects.create(
                    actor=source.created_by,
                    action=AuditEvent.Action.VIDEO_CREATED,
                    details={"video_id": source.pk, "nombre": source.name},
                )
        except Exception:
            if source.video and source.video._committed:
                remove_video_file(source.video.storage, source.video.name)
            raise
        messages.success(request, "Video guardado. La cámara simulada está disponible.")
        return redirect("camera_list")
    return render(
        request,
        "operations/camera_form.html",
        {
            "title": "Agregar video",
            "nav": "cameras",
            "form": form,
            "upload": True,
        },
    )


@administrator_required
@require_http_methods(["GET", "POST"])
def camera_edit(request, pk):
    source = get_object_or_404(VideoSource, pk=pk)
    form = VideoSourceEditForm(request.POST if request.method == "POST" else None, instance=source)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            actor = locked_administrator(request.user)
            source = get_object_or_404(VideoSource.objects.select_for_update(), pk=pk)
            changes = {}
            for field in form.Meta.fields:
                before, after = getattr(source, field), form.cleaned_data[field]
                if before != after:
                    changes[field] = {"antes": before, "despues": after}
                    setattr(source, field, after)
            if changes:
                source.save(update_fields=list(changes))
                AuditEvent.objects.create(
                    actor=actor,
                    action=AuditEvent.Action.VIDEO_UPDATED,
                    details={"video_id": source.pk, "cambios": changes},
                )
        messages.success(request, "Cámara actualizada.")
        return redirect("camera_list")
    return render(
        request,
        "operations/camera_form.html",
        {
            "title": "Editar cámara",
            "nav": "cameras",
            "form": form,
        },
    )


def remove_video_file(storage, name):
    try:
        storage.delete(name)
    except OSError:
        # Windows puede mantener un archivo abierto durante una transmisión activa.
        logger.warning("Archivo retirado de la biblioteca pendiente de limpieza: %s", name)


@administrator_required
@require_http_methods(["GET", "POST"])
def camera_delete(request, pk):
    source = get_object_or_404(VideoSource, pk=pk)
    if request.method == "POST" and request.POST.get("confirm_delete") == "yes":
        with transaction.atomic():
            actor = locked_administrator(request.user)
            source = get_object_or_404(VideoSource.objects.select_for_update(), pk=pk)
            storage, name = source.video.storage, source.video.name
            # Lock worker results before deleting their protected dependencies.
            list(source.analyses.select_for_update().values_list("pk", flat=True))
            evaluations = ZoneEvaluation.objects.filter(analysis__source=source)
            list(evaluations.select_for_update().values_list("pk", flat=True))
            delete_entry_history(evaluations)
            SimulationSession.objects.filter(analysis__source=source).delete()
            PresenceAlert.objects.filter(evaluation__in=evaluations).delete()
            ProcessingAlert.objects.filter(analysis__source=source).delete()
            evaluations.delete()
            source.zones.all().delete()
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.VIDEO_DELETED,
                details={"video_id": source.pk, "nombre": source.name},
            )
            source.delete()
            transaction.on_commit(lambda: remove_video_file(storage, name))
        messages.success(request, "Cámara eliminada junto con su video y todos sus datos asociados.")
        return redirect("camera_list")
    if request.method == "POST":
        messages.error(request, "Debes confirmar que deseas eliminar la cámara y sus datos asociados.")
    return render(
        request,
        "operations/camera_delete.html",
        {
            "title": "Eliminar cámara",
            "nav": "cameras",
            "source": source,
            "entry_history": entry_history_counts(ZoneEvaluation.objects.filter(analysis__source=source)),
        },
    )


def byte_range(value, size):
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", value)
    if not match or not any(match.groups()) or size == 0:
        raise ValueError
    first, last = match.groups()
    if not first:
        suffix = int(last)
        if suffix <= 0:
            raise ValueError
        return max(0, size - suffix), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start > end or start >= size:
        raise ValueError
    return start, end


async def video_chunks(path, start, length):
    # Iterador asíncrono: ASGI no materializa el video completo en memoria.
    with path.open("rb") as handle:
        handle.seek(start)
        while length > 0:
            chunk = await asyncio.to_thread(handle.read, min(256 * 1024, length))
            if not chunk:
                break
            length -= len(chunk)
            yield chunk


@login_required
@require_safe
def camera_stream(request, pk):
    sources = VideoSource.objects.all()
    if not request.user.is_administrator:
        sources = sources.filter(is_enabled=True)
    source = get_object_or_404(sources, pk=pk)
    path = Path(source.video.path)
    try:
        size = path.stat().st_size
    except OSError:
        raise Http404("El archivo no está disponible.") from None
    start, end, status = 0, size - 1, 200
    if request.headers.get("Range") and not request.headers.get("If-Range"):
        try:
            start, end = byte_range(request.headers["Range"], size)
        except ValueError:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
        status = 206
    length = end - start + 1
    response = (
        HttpResponse(content_type="video/mp4", status=status)
        if request.method == "HEAD"
        else StreamingHttpResponse(video_chunks(path, start, length), content_type="video/mp4", status=status)
    )
    response["Content-Length"] = str(length)
    response["Accept-Ranges"] = "bytes"
    response["Content-Disposition"] = 'inline; filename="camera.mp4"'
    response["Cache-Control"] = "no-store, private"
    if status == 206:
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    return response
