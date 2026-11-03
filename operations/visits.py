"""Local MP4 clock and manual visits; no identity or inferred exits."""

from decimal import Decimal

from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import User

from .models import (
    EntryEvent,
    Installation,
    SimulationSession,
    Visit,
    VisitAlert,
)


class VisitForm(forms.Form):
    duration = forms.DecimalField(
        label="Tiempo autorizado",
        min_value=Decimal("0.01"),
        max_value=Decimal("596523"),
        decimal_places=2,
        max_digits=9,
    )
    unit = forms.ChoiceField(label="Unidad", choices=[("minutes", "Minutos"), ("hours", "Horas")])
    confirm_entry = forms.BooleanField(label="Confirmo que este vehículo ingresó como visita")

    def clean(self):
        data = super().clean()
        if "duration" in data and "unit" in data:
            seconds = data["duration"] * (60 if data["unit"] == "minutes" else 3600)
            if seconds != seconds.to_integral_value() or not 1 <= seconds <= 2147483647:
                self.add_error(
                    "duration",
                    "Introduce un tiempo equivalente a segundos enteros dentro del rango permitido.",
                )
            else:
                data["seconds"] = int(seconds)
        return data


def active_actor(user):
    Installation.objects.select_for_update().get(pk=1)
    actor = User.objects.get(pk=user.pk)
    if not actor.is_active:
        raise PermissionDenied
    return actor


def visible_sessions(user):
    sessions = SimulationSession.objects.select_related("analysis__source")
    return sessions if user.is_administrator else sessions.filter(analysis__source__is_enabled=True)


def visible_entries(user):
    entries = EntryEvent.objects.select_related("evaluation__zone", "evaluation__analysis__source")
    if not user.is_administrator:
        entries = entries.filter(evaluation__zone__is_enabled=True, evaluation__zone__source__is_enabled=True)
    return entries


def visible_visits(user):
    return Visit.objects.filter(entry__in=visible_entries(user)).select_related(
        "session__analysis__source", "entry__evaluation__zone", "registered_by", "closed_by", "expiry_alert"
    )


def observe_session(session, now=None):
    """Caller owns installation + session locks; frozen sessions never acquire wall-clock time."""
    now = now or timezone.now()
    position = session.clock_ms(now)
    for visit in session.visits.filter(closed_ms=None, due_ms__lt=position).exclude(
        expiry_alert__isnull=False
    ):
        VisitAlert.objects.get_or_create(visit=visit, defaults={"observed_ms": position})
    if session.running and position >= session.analysis.duration_ms:
        session.position_ms, session.anchor_at, session.running = position, now, False
        session.save(update_fields=["position_ms", "anchor_at", "running"])
    return position


@transaction.atomic
def observe_visits(user):
    actor = active_actor(user)
    for session in visible_sessions(actor).select_for_update(of=("self",)).order_by("pk"):
        observe_session(session)


def move_clock(session, action, version, target=None):
    if session.archived:
        raise ValidationError("Esta sesión está archivada. Abre la sesión actual.")
    if version != session.version:
        raise ValidationError("Otra pantalla cambió el reloj. Actualiza antes de continuar.")
    now = timezone.now()
    position = observe_session(session, now)
    if action == "advance":
        if target is None or not position <= target <= session.analysis.duration_ms:
            raise ValidationError("El avance debe estar entre el tiempo actual y el final del MP4.")
        position = target
    elif action not in {"play", "pause"}:
        raise ValidationError("Acción de reloj inválida.")
    session.position_ms, session.anchor_at = position, now
    session.running = action == "play" and position < session.analysis.duration_ms
    session.version += 1
    session.save(update_fields=["position_ms", "anchor_at", "running", "version"])
    observe_session(session, now)


def entry_history_counts(evaluations):
    visits = Visit.objects.filter(entry__evaluation__in=evaluations)
    return {
        "entries": EntryEvent.objects.filter(evaluation__in=evaluations).count(),
        "visits": visits.count(),
        "visit_alerts": VisitAlert.objects.filter(visit__in=visits).count(),
    }


def delete_entry_history(evaluations):
    visits = Visit.objects.filter(entry__evaluation__in=evaluations)
    VisitAlert.objects.filter(visit__in=visits).delete()
    visits.delete()
    EntryEvent.objects.filter(evaluation__in=evaluations).delete()
