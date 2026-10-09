from django import forms

from .models import ParkingZone, PresenceAlert, VideoSource


class ZoneForm(forms.ModelForm):
    class Meta:
        model = ParkingZone
        fields = [
            "source",
            "name",
            "x",
            "y",
            "width",
            "height",
            "rule",
            "restriction_active",
            "threshold_seconds",
            "is_enabled",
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
        self.fields["rule"].required = False

    def clean(self):
        values = super().clean()
        values["rule"] = values.get("rule") or ParkingZone.Rule.PRESENCE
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
