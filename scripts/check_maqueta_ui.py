"""Exercise the printed-model layout in Edge against isolated PostgreSQL."""

from django.conf import settings
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.test import Client, override_settings
from playwright.sync_api import expect, sync_playwright

from accounts.models import User
from operations.models import Installation


@override_settings(
    MAQUETA_MAP=True,
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class MaquetaUI(StaticLiveServerTestCase):
    def test_dashboard_and_plazas(self):
        Installation.objects.get_or_create(pk=1)
        output = settings.BASE_DIR / "runtime/ui/maqueta"
        output.mkdir(parents=True, exist_ok=True)
        sessions = {}
        for role in ("admin", "guard"):
            user = User.objects.create_user(f"maqueta.{role}", role=role)
            client = Client()
            client.force_login(user)
            sessions[role] = client.cookies[settings.SESSION_COOKIE_NAME].value
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            for role, session in sessions.items():
                context = browser.new_context(viewport={"width": 1440, "height": 1080})
                context.add_cookies(
                    [
                        dict(
                            name=settings.SESSION_COOKIE_NAME,
                            value=session,
                            url=self.live_server_url,
                        )
                    ]
                )
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(self.live_server_url)
                plan = page.locator("[data-maqueta-map]")
                try:
                    expect(plan.locator(".map-slot")).to_have_count(12)
                except AssertionError:
                    print(
                        "Maqueta UI:",
                        page.url,
                        errors,
                        page.locator("[data-map-status]").all_text_contents(),
                        page.locator("[data-live-map]").count(),
                        plan.count(),
                        flush=True,
                    )
                    page.screenshot(path=output / "failure.png", full_page=True)
                    raise
                expect(plan.locator("[data-map-unknown]")).to_have_text("12")
                expect(page.locator(".dashboard-kpi.unknown strong")).to_have_text("12")
                expect(plan.get_by_role("img", name="A01: Sin observación, visita")).to_be_visible()
                expect(plan.get_by_role("img", name="B01: Sin observación, accesible")).to_be_visible()
                expect(plan.get_by_text("ENTRADA", exact=True)).to_be_visible()
                plan.screenshot(path=output / f"{role}.png")
                page.set_viewport_size({"width": 390, "height": 844})
                self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                if role == "admin":
                    page.goto(self.live_server_url + "/plazas/")
                    expect(page.locator("[data-maqueta-map] .map-slot")).to_have_count(12)
                    page.get_by_role("link", name="Abrir editor de plazas").click()
                    expect(page.get_by_role("button", name="Nueva plaza")).to_be_visible()
                    expect(page.locator("[data-maqueta-map]")).to_have_count(0)
                self.assertFalse(errors, errors)
                context.close()
