# apps/core/urls.py
from django.urls import path
from .views import RoleLoginView, RoleLogoutView, admin_hub, audit_log_list, landing_page, staff_user_update, workspace_redirect

app_name = "core"

urlpatterns = [
    path("", landing_page, name="landing"),
    path("workspace/", workspace_redirect, name="workspace"),
    path("login/", RoleLoginView.as_view(), name="login"),
    path("logout/", RoleLogoutView.as_view(), name="logout"),
    path("audit-logs/", audit_log_list, name="audit_logs"),
    path("gestion/", admin_hub, name="admin_hub"),
    path("gestion/utilisateurs/<int:pk>/", staff_user_update, name="staff_user_update"),
]