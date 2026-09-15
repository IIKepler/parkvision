from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from operations.models import AuditEvent


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    AuditEvent.objects.create(actor=user, action=AuditEvent.Action.LOGIN)


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):
    if user:
        AuditEvent.objects.create(actor=user, action=AuditEvent.Action.LOGOUT)


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request, **kwargs):
    # No conservar el contenido de credentials ni el usuario intentado.
    AuditEvent.objects.create(action=AuditEvent.Action.LOGIN_FAILED)
