# apps/core/forms.py
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, UserChangeForm
from .models import User


class RoleLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Identifiant",
        widget=forms.TextInput(
            attrs={
                "placeholder": "Nom d'utilisateur",
                "autofocus": True,
                "class": "form-input",
            }
        ),
    )
    password = forms.CharField(
        label="Mot de passe",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Mot de passe",
                "class": "form-input",
            }
        ),
    )

    error_messages = {
        "invalid_login": (
            "Identifiant ou mot de passe incorrect. Vérifiez vos informations et réessayez."
        ),
        "inactive": "Ce compte est désactivé. Contactez le gérant ou l'administrateur.",
    }


class StaffUserCreateForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "is_active",
        )


class StaffUserUpdateForm(UserChangeForm):
    password = None

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "role",
            "is_active",
        )