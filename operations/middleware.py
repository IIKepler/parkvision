from zoneinfo import ZoneInfo

from django.utils import timezone

from .models import Installation


class InstallationTimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.installation = None
        if request.user.is_authenticated:
            request.installation = Installation.objects.get(pk=1)
        zone = (
            ZoneInfo(request.installation.time_zone)
            if request.installation
            else timezone.get_default_timezone()
        )
        with timezone.override(zone):
            return self.get_response(request)


class PrivateResponseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if "text/html" in response.get("Content-Type", "") or request.user.is_authenticated:
            response["Cache-Control"] = "no-store, private"
        response["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
        )
        if getattr(request.resolver_match, "url_name", None) == "live_monitor":
            response["Content-Security-Policy"] = response["Content-Security-Policy"].replace(
                "img-src 'self' data:", "img-src 'self' data: blob:"
            )
        if request.path == "/motor/detector.mjs":
            response["Content-Security-Policy"] = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response
