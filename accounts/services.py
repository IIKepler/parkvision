from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from operations.models import AuditEvent, Installation

from .models import User

EDIT_FIELDS = ("username", "first_name", "last_name", "role", "is_active")


def locked_administrator(actor):
    # Todas las mutaciones administrativas toman el mismo bloqueo primero.
    Installation.objects.select_for_update().get(pk=1)
    fresh = User.objects.get(pk=actor.pk)
    if not fresh.is_administrator:
        raise PermissionDenied
    return fresh


@transaction.atomic
def create_user(actor, form):
    actor = locked_administrator(actor)
    user = form.save(commit=False)
    user.is_staff = False
    user.is_superuser = False
    user.save()
    AuditEvent.objects.create(
        actor=actor,
        subject=user,
        action=AuditEvent.Action.USER_CREATED,
        details={"role": user.role, "is_active": user.is_active},
    )
    return user


@transaction.atomic
def edit_user(actor, pk, cleaned_data):
    actor = locked_administrator(actor)
    target = User.objects.select_for_update().get(pk=pk)
    if target.pk == actor.pk and (not cleaned_data["is_active"] or cleaned_data["role"] != User.Role.ADMIN):
        raise ValidationError("No puedes desactivar tu propio acceso ni retirar tu rol de administrador.")
    if target.is_administrator and (not cleaned_data["is_active"] or cleaned_data["role"] != User.Role.ADMIN):
        if not User.objects.filter(role=User.Role.ADMIN, is_active=True).exclude(pk=pk).exists():
            raise ValidationError("Debe permanecer al menos un administrador activo.")
    changes = {}
    for field in EDIT_FIELDS:
        old, new = getattr(target, field), cleaned_data[field]
        if old != new:
            changes[field] = {"antes": old, "despues": new}
            setattr(target, field, new)
    if changes:
        # Los privilegios técnicos no se asignan desde el panel de producto.
        if target.role != User.Role.ADMIN or not target.is_active:
            target.is_staff = False
            target.is_superuser = False
        target.save()
        AuditEvent.objects.create(
            actor=actor, subject=target, action=AuditEvent.Action.USER_UPDATED, details={"cambios": changes}
        )
    return target


@transaction.atomic
def reset_password(actor, pk, password):
    actor = locked_administrator(actor)
    target = User.objects.select_for_update().get(pk=pk)
    target.set_password(password)
    target.save(update_fields=["password"])
    AuditEvent.objects.create(actor=actor, subject=target, action=AuditEvent.Action.PASSWORD_CHANGED)
    return target
