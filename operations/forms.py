from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django import forms
from django.conf import settings
from django.utils import timezone

from .models import AuditEvent, Installation, VideoSource


class VideoSourceForm(forms.ModelForm):
    class Meta:
        model = VideoSource
        fields = ["name", "location", "video", "is_enabled"]
        widgets = {"video": forms.FileInput(attrs={"accept": ".mp4,video/mp4"})}

    def clean_video(self):
        video = self.cleaned_data["video"]
        if not video.name.lower().endswith(".mp4"):
            raise forms.ValidationError("Selecciona un archivo con extensión .mp4.")
        if video.size > settings.VIDEO_MAX_UPLOAD_BYTES:
            raise forms.ValidationError("El video supera el límite de 1 GB.")
        # Comprobación del contenedor; el navegador valida y decodifica las pistas.
        header = video.read(12)
        video.seek(0)
        if len(header) < 12 or header[4:8] != b"ftyp":
            raise forms.ValidationError("El archivo no tiene una cabecera de video MP4 válida.")
        return video


class VideoSourceEditForm(forms.ModelForm):
    class Meta:
        model = VideoSource
        fields = ["name", "location", "is_enabled"]


class InstallationForm(forms.ModelForm):
    time_zone = forms.ChoiceField(
        label="Zona horaria",
        choices=[
            ("America/Santiago", "Chile continental · Santiago"),
            ("America/Punta_Arenas", "Magallanes · Punta Arenas"),
            ("America/Coyhaique", "Aysén · Coyhaique"),
            ("Pacific/Easter", "Rapa Nui"),
        ],
    )

    class Meta:
        model = Installation
        fields = ["name", "parking_name", "time_zone"]

    def clean_time_zone(self):
        value = self.cleaned_data["time_zone"]
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise forms.ValidationError(
                "La zona no está disponible. Actualiza tzdata en la preparación del entorno."
            ) from None
        return value


class AuditFilterForm(forms.Form):
    start = forms.DateField(label="Desde", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(label="Hasta", required=False, widget=forms.DateInput(attrs={"type": "date"}))
    action = forms.ChoiceField(
        label="Acción", required=False, choices=[("", "Todas las acciones"), *AuditEvent.Action.choices]
    )
    q = forms.CharField(label="Usuario", required=False, max_length=150)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start") and cleaned.get("end") and cleaned["end"] < cleaned["start"]:
            raise forms.ValidationError("La fecha final debe ser igual o posterior a la inicial.")
        if cleaned.get("end") and cleaned["end"].year >= 9999:
            raise forms.ValidationError("La fecha final está fuera del rango permitido.")
        return cleaned

    def apply(self, queryset):
        if not self.is_valid():
            return queryset.none()
        values = self.cleaned_data
        zone = timezone.get_current_timezone()
        if values.get("start"):
            queryset = queryset.filter(
                created_at__gte=timezone.make_aware(datetime.combine(values["start"], time.min), zone)
            )
        if values.get("end"):
            exclusive = datetime.combine(values["end"] + timedelta(days=1), time.min)
            queryset = queryset.filter(created_at__lt=timezone.make_aware(exclusive, zone))
        if values.get("action"):
            queryset = queryset.filter(action=values["action"])
        if values.get("q"):
            queryset = queryset.filter(actor__username__icontains=values["q"])
        return queryset
