from decimal import Decimal

from django import forms

from .models import ParkingZone, PresenceAlert, VideoSource
from .zone_geometry import polygon_from_vertices


class ZoneForm(forms.ModelForm):
    visitor_duration = forms.DecimalField(
        label="Tiempo permitido para visitas",
        required=False,
        min_value=Decimal("0.000001"),
        max_value=10080,
        max_digits=12,
        decimal_places=6,
        widget=forms.NumberInput(attrs={"step": "any", "min": "0.000001"}),
        help_text="Escribe la cantidad y elige minutos u horas. Por ejemplo: 2 horas.",
    )
    visitor_unit = forms.ChoiceField(
        label="Unidad de tiempo",
        choices=[("minutes", "Minutos"), ("hours", "Horas")],
        required=False,
        initial="hours",
    )

    shape = forms.ChoiceField(
        label="Forma",
        choices=[("rectangle", "Rectángulo"), ("polygon", "Polígono")],
        widget=forms.RadioSelect,
        required=False,
        initial="rectangle",
    )
    vertices = forms.JSONField(
        label="Puntos del polígono",
        required=False,
        max_length=4096,
        widget=forms.HiddenInput,
    )

    class Meta:
        model = ParkingZone
        fields = [
            "source",
            "name",
            "x",
            "y",
            "width",
            "height",
            "vertices",
            "rule",
            "restriction_active",
            "threshold_seconds",
            "is_enabled",
            "is_entry",
            "is_parking",
            "is_visitor",
            "visitor_duration",
            "visitor_unit",
        ]
        labels = {"source": "Video MP4"}
        widgets = {
            key: forms.NumberInput(attrs={"min": 0, "max": 100, "step": "0.1"})
            for key in ["x", "y", "width", "height"]
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["threshold_seconds"].widget.attrs.update({"min": 1, "max": 86400})
        self.fields["source"].queryset = VideoSource.objects.order_by("name")
        if self.instance.pk:
            self.fields["source"].disabled = True
        self.fields["shape"].initial = "polygon" if self.instance.vertices is not None else "rectangle"
        if self.is_bound and self.data.get("shape") == "polygon":
            for name in ("x", "y", "width", "height"):
                self.fields[name].required = False
        self.fields["rule"].required = False
        self._original_visitor_seconds = self.instance.visitor_limit_seconds
        seconds = self.instance.visitor_limit_seconds or 7200
        unit = "hours" if seconds % 3600 == 0 else "minutes"
        factor = 3600 if unit == "hours" else 60
        self.initial.setdefault(
            "visitor_duration",
            seconds // factor
            if seconds % factor == 0
            else (Decimal(seconds) / factor).quantize(Decimal("0.000001")),
        )
        self.initial.setdefault("visitor_unit", unit)

    def has_changed(self):
        changed = set(super().changed_data) - {"visitor_duration", "visitor_unit"}
        return bool(changed) or self.instance.visitor_limit_seconds != self._original_visitor_seconds

    def clean(self):
        values = super().clean()
        shape = values.get("shape") or "rectangle"
        if self.instance.pk and self.instance.vertices is not None and not self.data.get("shape"):
            self.add_error("shape", "Selecciona la forma de la zona para guardar los cambios.")
        if shape == "polygon":
            if "vertices" not in self.errors:
                try:
                    polygon = polygon_from_vertices(values.get("vertices"))
                    left, top, right, bottom = polygon.bounds
                    values.update(x=left, y=top, width=right - left, height=bottom - top)
                except forms.ValidationError as exc:
                    self.add_error("vertices", exc)
        else:
            values["vertices"] = None
            # An omitted optional model field otherwise keeps its old default-backed value.
            self.instance.vertices = None
        values["rule"] = values.get("rule") or ParkingZone.Rule.PRESENCE
        duration, unit = values.get("visitor_duration"), values.get("visitor_unit")
        supplied = bool(self.data.get("visitor_duration") or self.data.get("visitor_unit"))
        if values.get("is_visitor") or supplied:
            if duration is None and "visitor_duration" not in self.errors:
                self.add_error("visitor_duration", "Escribe el tiempo permitido para visitas.")
            if not unit and "visitor_unit" not in self.errors:
                self.add_error("visitor_unit", "Elige minutos u horas.")
            if duration is not None and unit in {"minutes", "hours"}:
                seconds = int((duration * (60 if unit == "minutes" else 3600)).quantize(Decimal("1")))
                if not 60 <= seconds <= 604800:
                    self.add_error("visitor_duration", "El límite debe estar entre 1 minuto y 7 días.")
                else:
                    self.instance.visitor_limit_seconds = seconds
        if values["rule"] != ParkingZone.Rule.PRESENCE:
            values["threshold_seconds"] = 5 if values["rule"] == ParkingZone.Rule.PERSON else 30
        return values


class AlertReviewForm(forms.Form):
    state = forms.ChoiceField(
        label="Decisión",
        choices=[
            (PresenceAlert.State.CONFIRMED, "Confirmar observación"),
            (PresenceAlert.State.DISMISSED, "Descartar alerta"),
        ],
    )
    note = forms.CharField(
        label="Observación de la revisión", max_length=500, widget=forms.Textarea(attrs={"rows": 3})
    )


class ReportFilterForm(forms.Form):
    source = forms.ModelChoiceField(
        label="Video", queryset=VideoSource.objects.none(), required=False, empty_label="Todos los videos"
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        sources = VideoSource.objects.all()
        if not user.is_administrator:
            sources = sources.filter(is_enabled=True)
        self.fields["source"].queryset = sources


class VisitorLimitForm(forms.Form):
    visitor_duration = ZoneForm.base_fields["visitor_duration"]
    visitor_unit = ZoneForm.base_fields["visitor_unit"]

    def __init__(self, *args, zone, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["visitor_duration"].required = True
        self.fields["visitor_unit"].required = True
        seconds = zone.visitor_limit_seconds
        factor = 3600 if seconds % 3600 == 0 else 60
        self.initial.update(
            visitor_duration=seconds // factor
            if seconds % factor == 0
            else (Decimal(seconds) / factor).quantize(Decimal("0.000001")),
            visitor_unit="hours" if factor == 3600 else "minutes",
        )

    def clean(self):
        values = super().clean()
        value, unit = values.get("visitor_duration"), values.get("visitor_unit")
        if value is not None and unit in {"minutes", "hours"}:
            seconds = int((value * (60 if unit == "minutes" else 3600)).quantize(Decimal("1")))
            if not 60 <= seconds <= 604800:
                self.add_error("visitor_duration", "El límite debe estar entre 1 minuto y 7 días.")
            else:
                values["seconds"] = seconds
        return values
