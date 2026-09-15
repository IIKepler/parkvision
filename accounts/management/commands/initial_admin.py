from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import User
from operations.models import AuditEvent, Installation


class Command(BaseCommand):
    help = "Crea el primer administrador de forma interactiva, sin contraseña fija."

    def handle(self, *args, **options):
        if User.objects.filter(is_active=True, role=User.Role.ADMIN).exists():
            raise CommandError("Ya existe un administrador activo; usa el panel para gestionar usuarios.")
        username = input("Nombre de usuario del administrador: ").strip()
        name = input("Nombre visible: ").strip()
        password = getpass("Contraseña (mínimo 12 caracteres): ")
        confirmation = getpass("Repetir contraseña: ")
        if password != confirmation:
            raise CommandError("Las contraseñas no coinciden.")
        candidate = User(username=username, first_name=name, role=User.Role.ADMIN)
        candidate.set_password(password)
        try:
            candidate.full_clean()
            validate_password(password, candidate)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            if User.objects.filter(is_active=True, role=User.Role.ADMIN).exists():
                raise CommandError("Otro proceso ya creó el administrador inicial.")
            candidate.save()
            AuditEvent.objects.create(
                actor=candidate,
                subject=candidate,
                action=AuditEvent.Action.USER_CREATED,
                details={"role": "admin", "is_active": True, "origen": "initial_admin"},
            )
        self.stdout.write(self.style.SUCCESS("Administrador creado. Ya puedes iniciar sesión."))
