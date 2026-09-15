from django.db import migrations


def initial_installation(apps, schema_editor):
    apps.get_model("operations", "Installation").objects.get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [("operations", "0001_initial")]
    operations = [
        migrations.RunPython(initial_installation, migrations.RunPython.noop),
        migrations.RunSQL(
            sql="""
            CREATE FUNCTION parkvision_audit_immutable() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'ParkVision: audit events are append only';
            END;
            $$ LANGUAGE plpgsql;
            CREATE TRIGGER parkvision_audit_immutable_trigger
            BEFORE UPDATE OR DELETE ON operations_auditevent
            FOR EACH ROW EXECUTE FUNCTION parkvision_audit_immutable();
            """,
            reverse_sql="""
            DROP TRIGGER parkvision_audit_immutable_trigger ON operations_auditevent;
            DROP FUNCTION parkvision_audit_immutable();
            """,
        ),
    ]
