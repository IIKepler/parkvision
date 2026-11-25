"""Manual visits: server clock, bounded contact, and time-dependent disclosure."""

import re
from datetime import timedelta

from django import forms
from django.db import transaction
from django.utils import timezone

from .models import AuditEvent, OperationalVisit, OperationalVisitExpiry
from .visits import active_actor


class RegistrationForm(forms.Form):
    declared_name = forms.CharField(label="Nombre declarado", min_length=2, max_length=120)
    phone = forms.CharField(label="Celular", max_length=32)
    plate = forms.CharField(label="Matrícula", min_length=2, max_length=20)
    duration = forms.DecimalField(label="Tiempo acordado", min_value=0.01, max_value=10080, decimal_places=2)
    unit = forms.ChoiceField(label="Unidad", choices=[("minutes", "Minutos"), ("hours", "Horas")])
    confirm_entry = forms.BooleanField(label="Confirmo el ingreso de esta visita")

    def clean_declared_name(self):
        value = " ".join(self.cleaned_data["declared_name"].split())
        if len(value) < 2 or any(ord(c) < 32 for c in value):
            raise forms.ValidationError("Escribe un nombre de 2 a 120 caracteres.")
        return value

    def clean_phone(self):
        value = self.cleaned_data["phone"]
        if not re.fullmatch(r"\+?[0-9 ()\-\.]+", value):
            raise forms.ValidationError("Usa dígitos y, opcionalmente, + al inicio.")
        normalized = re.sub(r"[ ()\-\.]", "", value)
        if not 7 <= len(normalized.lstrip("+")) <= 15:
            raise forms.ValidationError("El celular debe tener entre 7 y 15 dígitos.")
        return normalized

    def clean_plate(self):
        value = " ".join(self.cleaned_data["plate"].split()).upper()
        if not re.fullmatch(r"[\w -]{2,20}", value) or not any(c.isalnum() for c in value):
            raise forms.ValidationError("Escribe la matrícula con letras, números, espacios o guiones.")
        return value

    def clean(self):
        data = super().clean()
        if "duration" in data and "unit" in data:
            seconds = data["duration"] * (60 if data["unit"] == "minutes" else 3600)
            if seconds != seconds.to_integral_value() or not 60 <= seconds <= 604800:
                self.add_error("duration", "Elige entre 1 minuto y 7 días, equivalente a segundos enteros.")
            else:
                data["seconds"] = int(seconds)
        return data


@transaction.atomic
def register(user, data):
    actor = active_actor(user)
    now = timezone.now()
    visit = OperationalVisit.objects.create(
        declared_name=data["declared_name"],
        phone=data["phone"],
        plate=data["plate"],
        duration_seconds=data["seconds"],
        started_at=now,
        due_at=now + timedelta(seconds=data["seconds"]),
        registered_by=actor,
    )
    AuditEvent.objects.create(
        actor=actor, action="visit_registered", details={"operational_visit_id": visit.pk}
    )
    return visit


def observe(now=None):
    now = now or timezone.now()
    for visit_id in OperationalVisit.objects.filter(closed_at=None, due_at__lte=now).values_list(
        "pk", flat=True
    ):
        # Serialize against confirmed departure and simultaneous worker/browser observers.
        with transaction.atomic():
            visit = OperationalVisit.objects.select_for_update().get(pk=visit_id)
            if visit.closed_at is None:
                OperationalVisitExpiry.objects.get_or_create(visit=visit, defaults={"created_at": now})


def serialize(visit, user, now):
    expired = now >= visit.due_at
    item = dict(
        id=visit.pk,
        started_at=visit.started_at.isoformat(),
        due_at=visit.due_at.isoformat(),
        closed_at=visit.closed_at.isoformat() if visit.closed_at else None,
        status="Salida registrada" if visit.closed_at else "Plazo alcanzado" if expired else "Vigente",
        expired=expired,
    )
    if user.is_administrator or (not expired and visit.closed_at is None):
        item["contact"] = dict(
            declared_name=visit.declared_name or "No registrado",
            phone=visit.phone or "No registrado",
            plate=visit.plate or "No registrado",
        )
    return item
