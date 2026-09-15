from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.decorators import method_decorator
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from operations.models import AuditEvent

from . import services
from .forms import SignInForm, UserCreateForm, UserEditForm, UserPasswordForm
from .models import LoginThrottle, User
from .permissions import administrator_required


@method_decorator(sensitive_post_parameters("password"), name="dispatch")
class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        # Un contador por cuenta normalizada protege también frente a IP variables.
        key = salted_hmac(
            "login", request.POST.get("username", "")[:150].strip().casefold(), algorithm="sha256"
        ).hexdigest()
        with transaction.atomic():
            LoginThrottle.objects.get_or_create(key=key)
            throttle = LoginThrottle.objects.select_for_update().get(key=key)
            now = timezone.now()
            if throttle.blocked_until and throttle.blocked_until > now:
                form = self.get_form_class()(request=request)
                form.is_bound = True
                form.cleaned_data = {}
                form.add_error(None, "Demasiados intentos. Espera cinco minutos antes de volver a intentar.")
                response = self.render_to_response(self.get_context_data(form=form), status=429)
                response["Retry-After"] = str(max(1, int((throttle.blocked_until - now).total_seconds())))
                return response
            if (
                throttle.blocked_until
                or (now - throttle.updated_at).total_seconds() > settings.LOGIN_LOCKOUT_SECONDS
            ):
                throttle.failures = 0
                throttle.blocked_until = None
            response = super().post(request, *args, **kwargs)
            if response.status_code == 302:
                throttle.failures = 0
                throttle.blocked_until = None
            else:
                throttle.failures += 1
                if throttle.failures >= settings.LOGIN_ATTEMPT_LIMIT:
                    throttle.blocked_until = now + timedelta(seconds=settings.LOGIN_LOCKOUT_SECONDS)
            throttle.save()
            return response


class SignOutView(LogoutView):
    http_method_names = ["post", "options"]


@administrator_required
def user_list(request):
    users = User.objects.order_by("username", "id")
    query = request.GET.get("q", "").strip()[:150]
    role = request.GET.get("role", "")
    status = request.GET.get("status", "")
    if query:
        users = users.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query)
        )
    if role in User.Role.values:
        users = users.filter(role=role)
    if status in {"active", "inactive"}:
        users = users.filter(is_active=status == "active")
    return render(
        request,
        "accounts/user_list.html",
        {
            "page_obj": Paginator(users, 12).get_page(request.GET.get("page")),
            "query": query,
            "role_filter": role,
            "status_filter": status,
            "roles": User.Role.choices,
            "nav": "users",
            "title": "Usuarios",
        },
    )


@administrator_required
@require_http_methods(["GET", "POST"])
@sensitive_post_parameters("password1", "password2")
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            services.create_user(request.user, form)
        except IntegrityError:
            form.add_error(None, "No se pudo guardar: el nombre de usuario ya está en uso.")
        else:
            messages.success(request, "Usuario creado. Su acceso ya está disponible.")
            return redirect("user_list")
    return render(
        request, "accounts/user_form.html", {"form": form, "title": "Crear usuario", "nav": "users"}
    )


@administrator_required
@require_http_methods(["GET", "POST"])
def user_edit(request, pk):
    target = get_object_or_404(User, pk=pk)
    form = UserEditForm(request.POST or None, instance=target)
    if request.method == "POST" and form.is_valid():
        try:
            services.edit_user(request.user, pk, form.cleaned_data)
        except ValidationError as error:
            form.add_error(None, error)
        except IntegrityError:
            form.add_error(None, "El nombre de usuario ya está en uso. Revisa los datos.")
        else:
            messages.success(request, "Cambios guardados y registrados en la auditoría.")
            return redirect("user_list")
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "target_user": target, "title": "Editar usuario", "nav": "users"},
    )


@administrator_required
@require_http_methods(["GET", "POST"])
@sensitive_post_parameters("new_password1", "new_password2")
def user_password(request, pk):
    target = get_object_or_404(User, pk=pk)
    form = UserPasswordForm(target, request.POST or None)
    if request.method == "POST" and form.is_valid():
        updated = services.reset_password(request.user, pk, form.cleaned_data["new_password1"])
        if updated.pk == request.user.pk:
            update_session_auth_hash(request, updated)
        messages.success(
            request, "Contraseña actualizada. Las otras sesiones deberán iniciar sesión nuevamente."
        )
        return redirect("user_list")
    return render(
        request,
        "accounts/user_form.html",
        {"form": form, "title": f"Cambiar contraseña · {target.username}", "nav": "users"},
    )


@method_decorator(login_required, name="dispatch")
class OwnPasswordView(PasswordChangeView):
    template_name = "accounts/user_form.html"
    success_url = reverse_lazy("dashboard")
    extra_context = {"title": "Cambiar mi contraseña"}

    @transaction.atomic
    def form_valid(self, form):
        response = super().form_valid(form)
        AuditEvent.objects.create(
            actor=self.request.user, subject=self.request.user, action=AuditEvent.Action.PASSWORD_CHANGED
        )
        messages.success(self.request, "Tu contraseña fue actualizada.")
        return response
