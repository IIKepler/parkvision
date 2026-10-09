from django.conf import settings


def application_context(request):
    return {
        "installation": getattr(request, "installation", None),
        "local_http": settings.LOCAL_HTTP,
        "increment": "04",
    }
