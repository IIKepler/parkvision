from django.urls import path

from accounts import views as accounts
from operations import video, views

urlpatterns = [
    path("acceso/", accounts.SignInView.as_view(), name="login"),
    path("salir/", accounts.SignOutView.as_view(), name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("monitoreo/", views.monitoring, name="monitoring"),
    path("camaras/", video.camera_list, name="camera_list"),
    path("camaras/nueva/", video.camera_create, name="camera_create"),
    path("camaras/<int:pk>/editar/", video.camera_edit, name="camera_edit"),
    path("camaras/<int:pk>/retirar/", video.camera_delete, name="camera_delete"),
    path("camaras/<int:pk>/video/", video.camera_stream, name="camera_stream"),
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
