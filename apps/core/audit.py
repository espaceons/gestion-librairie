# apps/core/audit.py
from .models import AuditLog


def log_audit(user, action: str, details: str = ""):
    actor = user if getattr(user, "is_authenticated", False) else None
    return AuditLog.objects.create(
        user=actor,
        action=action,
        details=details[:500] if details else "",
    )