from django.core.management.base import BaseCommand, CommandError

from operations.live_worker import run


class Command(BaseCommand):
    help = "Procesa una cámara MJPEG local fuera del servidor web; requiere inicio explícito en la interfaz."

    def add_arguments(self, parser):
        parser.add_argument(
            "--resume",
            action="store_true",
            help="Conserva la sesión actual y registra un hueco al reiniciar por mantenimiento.",
        )

    def handle(self, *args, **options):
        self.stdout.write(
            "Procesador en vivo iniciado."
            if options["resume"]
            else "Procesador en vivo iniciado. Cámara detenida hasta una acción del usuario."
        )
        try:
            run(resume=options["resume"])
        except RuntimeError as error:
            raise CommandError(str(error)) from None
