# apps/core/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from catalog.models import Category, Product

from .forms import RoleLoginForm, StaffUserCreateForm, StaffUserUpdateForm
from .models import AuditLog, User
from .utils import has_role, log_audit, redirect_by_role


def landing_page(request):
    """Page vitrine publique de la librairie avec catégories et articles."""
    category_id = request.GET.get("category", "").strip()
    q = request.GET.get("q", "").strip()

    categories = Category.objects.order_by("name")
    products = (
        Product.objects.select_related("category", "book_meta")
        .filter(is_active=True, show_in_catalog=True, category__show_on_landing=True)
        .order_by("-id")
    )

    selected_category = None
    if category_id.isdigit():
        selected_category = int(category_id)
        products = products.filter(category_id=selected_category)

    if q:
        products = products.filter(
            Q(title__icontains=q)
            | Q(sku__icontains=q)
            | Q(category__name__icontains=q)
            | Q(book_meta__author__icontains=q)
        )

    context = {
        "categories": categories,
        "products": products[:12],
        "selected_category": selected_category,
        "q": q,
    }
    return render(request, "core/landing.html", context)


class RoleLoginView(LoginView):
    template_name = "core/login.html"
    authentication_form = RoleLoginForm
    redirect_authenticated_user = False

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect_by_role(request.user)
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        user = self.request.user
        if user.is_superuser or user.role in ("admin", "manager"):
            return reverse_lazy("reporting:dashboard")
        if user.role == "print_operator":
            return "/admin/print_shop/printjob/"
        return reverse_lazy("pos:terminal")


class RoleLogoutView(LogoutView):
    next_page = reverse_lazy("core:login")


def workspace_redirect(request):
    """Redirige l'utilisateur connecté vers son espace métier."""
    return redirect_by_role(request.user)


@login_required
def audit_log_list(request):
    if not has_role(request.user, User.Role.ADMIN, User.Role.MANAGER):
        return redirect("core:workspace")

    query = request.GET.get("q", "").strip()
    user_filter = request.GET.get("user", "").strip()

    logs = AuditLog.objects.select_related("user").all()
    if query:
        logs = logs.filter(Q(action__icontains=query) | Q(details__icontains=query))
    if user_filter:
        logs = logs.filter(user__username__icontains=user_filter)

    context = {
        "logs": logs[:200],
        "query": query,
        "user_filter": user_filter,
    }
    return render(request, "core/audit_log_list.html", context)


@login_required
def admin_hub(request):
    """Page d'administration personnalisée réservée aux administrateurs et gérants."""
    if not has_role(request.user, User.Role.ADMIN, User.Role.MANAGER):
        messages.error(request, "Accès réservé à l'administration et à la direction.")
        return redirect("core:workspace")

    staff_users = User.objects.order_by("username")
    create_form = StaffUserCreateForm()

    if request.method == "POST":
        create_form = StaffUserCreateForm(request.POST)
        if create_form.is_valid():
            new_user = create_form.save()
            log_audit(
                request.user,
                "CREATION_UTILISATEUR",
                f"Création de {new_user.username} (id={new_user.pk}) avec le rôle {new_user.get_role_display()}",
            )
            messages.success(request, f"Utilisateur '{new_user.username}' créé.")
            return redirect("core:admin_hub")

    context = {
        "staff_users": staff_users,
        "create_form": create_form,
    }
    return render(request, "core/admin_hub.html", context)


@login_required
def staff_user_update(request, pk):
    """Modification du rôle ou de l'état d'un membre de l'équipe."""
    if not has_role(request.user, User.Role.ADMIN, User.Role.MANAGER):
        messages.error(request, "Accès refusé.")
        return redirect("core:workspace")

    member = get_object_or_404(User, pk=pk)
    form = StaffUserUpdateForm(request.POST or None, instance=member)

    if request.method == "POST" and form.is_valid():
        updated_member = form.save()
        log_audit(
            request.user,
            "MODIFICATION_UTILISATEUR",
            f"Mise à jour de {updated_member.username} (id={updated_member.pk}, rôle : {updated_member.get_role_display()}, actif : {updated_member.is_active})",
        )
        messages.success(request, f"Profil de '{updated_member.username}' mis à jour.")
        return redirect("core:admin_hub")

    return render(
        request,
        "core/staff_user_form.html",
        {"form": form, "member": member},
    )


@login_required
def staff_user_delete(request, pk):
    """Suppression d'un compte membre d'équipe."""
    if not has_role(request.user, User.Role.ADMIN):
        messages.error(request, "Accès réservé aux administrateurs.")
        return redirect("core:workspace")

    member = get_object_or_404(User, pk=pk)
    if request.method == "POST":
        username = member.username
        member_id = member.pk
        member.delete()
        log_audit(
            request.user,
            "SUPPRESSION_UTILISATEUR",
            f"Suppression de {username} (id={member_id})",
        )
        messages.success(request, f"Utilisateur '{username}' supprimé.")
        return redirect("core:admin_hub")

    return render(
        request,
        "core/staff_user_confirm_delete.html",
        {"member": member},
    )
