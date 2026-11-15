from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import (
    EntryEvent,
    ParkingZone,
    SimulationSession,
    VideoAnalysis,
    VideoSource,
    Visit,
    VisitAlert,
    ZoneEvaluation,
)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class VisitWorkspaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("workspace.admin", role="admin")
        cls.guard = User.objects.create_user("workspace.guard", role="guard")
        cls.source = VideoSource.objects.create(
            name="Acceso", video="fixture.mp4", size=1, created_by=cls.admin
        )
        cls.analysis = VideoAnalysis.objects.create(
            source=cls.source, status="completed", tracking_enabled=True, duration_ms=30000
        )
        cls.zone = ParkingZone.objects.create(source=cls.source, name="Entrada", is_entry=True)
        cls.evaluation = ZoneEvaluation.objects.create(
            zone=cls.zone,
            analysis=cls.analysis,
            revision=cls.zone.revision,
            zone_name="Entrada",
            bounds=[0, 0, 100, 100],
            is_entry=True,
            threshold_seconds=1,
            status="completed",
        )
        cls.entry = EntryEvent.objects.create(
            evaluation=cls.evaluation, kind="vehicle", track_id=1, timestamp_ms=200, box=[0.1, 0.1, 0.3, 0.3]
        )

    def setUp(self):
        self.client.force_login(self.guard)

    def create_session(self):
        response = self.client.post(reverse("simulation_create", args=[self.analysis.pk]), {"workspace": "1"})
        session = SimulationSession.objects.get()
        self.assertRedirects(response, self.monitor(session), fetch_redirect_response=False)
        session.position_ms = 1000
        session.save()
        return session

    def monitor(self, session=None):
        return (
            reverse("visit_list")
            + f"?source={self.source.pk}"
            + (f"&visits=1&session={session.pk}#visits" if session else "")
        )

    def register(self, session, **data):
        return self.client.post(
            reverse("visit_register", args=[session.pk, self.entry.pk]) + "?panel=1",
            {"duration": "0.1", "unit": "minutes", "confirm_entry": "on", **data},
        )

    def test_monitor_is_read_only_and_replaces_sidebar_catalog(self):
        response = self.client.get(self.monitor())
        self.assertContains(response, "Habilitar visitas")
        self.assertNotContains(response, "Entradas y visitas")
        self.assertNotContains(response, "Análisis disponibles")
        self.assertFalse(SimulationSession.objects.exists())
        session = self.create_session()
        before = (session.position_ms, session.version, session.running)
        response = self.client.get(self.monitor(session))
        self.assertContains(response, "Reloj de visitas")
        self.assertContains(response, "data-visit-modal")
        self.assertNotContains(response, "data-parking-monitor")
        session.refresh_from_db()
        self.assertEqual(before, (session.position_ms, session.version, session.running))
        self.assertEqual(response.content.decode().count("<video "), 1)

    def test_ineligible_camera_has_one_actionable_reason(self):
        self.analysis.tracking_enabled = False
        self.analysis.save()
        response = self.client.get(self.monitor())
        self.assertContains(response, "Solicita un nuevo análisis")
        self.assertNotContains(response, "Habilitar visitas")

    def test_panel_registration_validation_duplicate_and_separate_history(self):
        session = self.create_session()
        url = reverse("visit_register", args=[session.pk, self.entry.pk]) + "?panel=1"
        self.assertNotContains(self.client.get(url), "<html")
        self.assertEqual(self.register(session, duration="0").status_code, 200)
        self.assertFalse(Visit.objects.exists())
        self.assertEqual(self.register(session).json(), {"saved": True})
        self.assertContains(self.register(session), "ya está registrado")
        self.assertEqual(Visit.objects.count(), 1)
        state = self.client.post(reverse("simulation_state", args=[session.pk])).json()["html"]
        self.assertNotIn(f'data-entry-id="{self.entry.pk}"', state)
        visit = Visit.objects.get()
        close = reverse("visit_detail", args=[visit.pk]) + "?panel=1"
        self.assertEqual(self.client.post(close, {"action": "close"}).status_code, 400)
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_ms)
        self.assertEqual(
            self.client.post(close, {"action": "close", "confirm_exit": "yes"}).json(), {"saved": True}
        )
        response = self.client.get(self.monitor(session))
        self.assertEqual(response.context["active_page"].paginator.count, 0)
        self.assertEqual(response.context["closed_page"].paginator.count, 1)

    def test_ajax_clock_stale_version_and_expiry_acknowledgement(self):
        session = self.create_session()
        self.register(session)
        clock = reverse("simulation_control", args=[session.pk])
        self.assertEqual(
            self.client.post(
                clock, {"action": "advance", "version": 1, "target_ms": 7000}, HTTP_ACCEPT="application/json"
            ).json(),
            {"saved": True},
        )
        self.assertEqual(
            self.client.post(
                clock, {"action": "pause", "version": 1}, HTTP_ACCEPT="application/json"
            ).status_code,
            409,
        )
        self.assertEqual(VisitAlert.objects.count(), 1)
        visit = Visit.objects.get()
        self.client.post(reverse("visit_detail", args=[visit.pk]) + "?panel=1", {"action": "acknowledge"})
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_ms)
        self.assertIsNotNone(visit.expiry_alert.acknowledged_at)

    def test_source_scoping_disabled_permission_and_csrf(self):
        session = self.create_session()
        other = VideoSource.objects.create(name="Otro", video="other.mp4", size=1, created_by=self.admin)
        self.assertEqual(
            self.client.get(
                reverse("visit_list") + f"?source={other.pk}&visits=1&session={session.pk}"
            ).status_code,
            404,
        )
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.guard)
        self.assertEqual(
            protected.post(
                reverse("visit_register", args=[session.pk, self.entry.pk]) + "?panel=1",
                {"duration": 1, "unit": "minutes", "confirm_entry": "on"},
            ).status_code,
            403,
        )
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(self.client.get(reverse("simulation_detail", args=[session.pk])).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("simulation_detail", args=[session.pk])).status_code, 200)
