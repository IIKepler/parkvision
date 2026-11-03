from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("operations", "0008_accessible_alerts")]

    operations = [
        migrations.AddField(
            model_name="parkingzone",
            name="vertices",
            field=models.JSONField(blank=True, default=None, null=True, verbose_name="puntos del polígono"),
        ),
        migrations.AddField(
            model_name="zoneevaluation",
            name="vertices",
            field=models.JSONField(blank=True, default=None, null=True),
        ),
    ]
