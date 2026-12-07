# apps/core/utils.py
from django.shortcuts import redirect
from .models import AuditLog, User


def has_role(user, *roles):
    """Vérifie si l'utilisateur est authentifié et possède l'un des rôles indiqués."""
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return user.role in roles


def get_role_home_url_name(user):
    """Retourne le nom d'URL (ou chemin) principal associé au rôle de l'utilisateur."""
    if not user or not user.is_authenticated:
        return "core:login"

    if user.is_superuser or user.role in (User.Role.ADMIN, User.Role.MANAGER):
        return "reporting:dashboard"

    if user.role == User.Role.CASHIER:
        return "pos:terminal"

    if user.role == User.Role.PRINT_OPERATOR:
        return "/admin/print_shop/printjob/"

    return "pos:terminal"


def redirect_by_role(user):
    """Redirige l'utilisateur vers l'espace adapté à son rôle."""
    target = get_role_home_url_name(user)
    return redirect(target)


def log_audit(user, action, details=""):
    """Enregistre une action sensible dans le journal d'audit."""
    actor = user if (user and getattr(user, "is_authenticated", False)) else None
    return AuditLog.objects.create(
        user=actor,
        action=action,
        details=details,
    )