from django.urls import path

from accounts import views as accounts
from operations import analysis, notifications, video, views, zone_views

urlpatterns = [
    path("alertas/novedades/", notifications.notification_feed, name="notification_feed"),
    path("alertas/procesamiento/", notifications.processing_alert_list, name="processing_alert_list"),
    path(
        "alertas/procesamiento/<int:pk>/",
        notifications.processing_alert_detail,
        name="processing_alert_detail",
    ),
    path(
        "alertas/procesamiento/<int:pk>/revisar/",
        notifications.processing_alert_acknowledge,
        name="processing_alert_acknowledge",
    ),
    path("zonas/", zone_views.zone_list, name="zone_list"),
    path("zonas/nueva/", zone_views.zone_edit, name="zone_create"),
    path("zonas/<int:pk>/editar/", zone_views.zone_edit, name="zone_edit"),
    path("zonas/<int:pk>/evaluar/", zone_views.zone_evaluate, name="zone_evaluate"),
    path("zonas/<int:pk>/estado/", zone_views.zone_status, name="zone_status"),
    path("alertas/", zone_views.alert_list, name="alert_list"),
    path("alertas/<int:pk>/", zone_views.alert_detail, name="alert_detail"),
    path("reportes/", zone_views.report_list, name="report_list"),
    path("reportes/<int:pk>/pdf/", zone_views.report_pdf, name="report_pdf"),
    path("acceso/", accounts.SignInView.as_view(), name="login"),
    path("salir/", accounts.SignOutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("monitoreo/", views.monitoring, name="monitoring"),
    path("camaras/", video.camera_list, name="camera_list"),
    path("camaras/nueva/", video.camera_create, name="camera_create"),
    path("camaras/<int:pk>/editar/", video.camera_edit, name="camera_edit"),
    path("camaras/<int:pk>/retirar/", video.camera_delete, name="camera_delete"),
    path("camaras/<int:pk>/video/", video.camera_stream, name="camera_stream"),
    path("camaras/<int:pk>/analizar/", analysis.analysis_start, name="analysis_start"),
    path("camaras/<int:pk>/analisis/cancelar/", analysis.analysis_cancel, name="analysis_cancel"),
    path("camaras/<int:pk>/analisis/", analysis.analysis_status, name="analysis_status"),
    path(
        "camaras/<int:pk>/analisis/<int:analysis_id>/fotogramas/",
        analysis.analysis_frames,
        name="analysis_frames",
    ),
    path("usuarios/", accounts.user_list, name="user_list"),
    path("usuarios/nuevo/", accounts.user_create, name="user_create"),
    path("usuarios/<int:pk>/editar/", accounts.user_edit, name="user_edit"),
    path("usuarios/<int:pk>/clave/", accounts.user_password, name="user_password"),
    path("mi-cuenta/clave/", accounts.OwnPasswordView.as_view(), name="own_password"),
    path("historial/", views.audit_history, name="audit_history"),
    path("configuracion/", views.configuration, name="configuration"),
    path("estado/", views.health, name="health"),
]
handler403 = "operations.views.forbidden"
handler404 = "operations.views.not_found"
handler500 = "operations.views.server_error"
