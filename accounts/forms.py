from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm, UserCreationForm

from .models import User


class SignInForm(AuthenticationForm):
    username = forms.CharField(
        label="Usuario",
        max_length=150,
        widget=forms.TextInput(
            attrs={"autocomplete": "username", "autocapitalize": "none", "spellcheck": "false"}
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    error_messages = {
        "invalid_login": "Usuario o contraseña incorrectos. Revisa los datos e inténtalo nuevamente.",
        "inactive": "No fue posible iniciar sesión. Contacta al administrador.",
    }


class UsernameValidationMixin:
    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        others = User.objects.filter(username__iexact=username)
        if self.instance.pk:
            others = others.exclude(pk=self.instance.pk)
        if others.exists():
            raise forms.ValidationError("Ya existe un usuario con este nombre.")
        return username


class UserCreateForm(UsernameValidationMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "role"]
        labels = {"first_name": "Nombre", "last_name": "Apellido"}


class UserEditForm(UsernameValidationMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "role", "is_active"]
        labels = {"first_name": "Nombre", "last_name": "Apellido", "is_active": "Acceso habilitado"}
        help_texts = {
            "is_active": "Desactivar impide nuevos accesos e invalida el acceso de las sesiones abiertas en su próxima petición."
        }


class UserPasswordForm(SetPasswordForm):
    pass
