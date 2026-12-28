# apps/catalog/views.py
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from core.utils import log_audit
from .forms import CategoryForm, ProductForm, StockMovementForm
from .models import Category, Product
from .services import apply_stock_movement
from django.http import JsonResponse
from django.urls import reverse

# --- CRUD Catégories ---

@login_required
def category_list(request):
    q = request.GET.get("q", "").strip()
    categories = (
        Category.objects.select_related("parent")
        .annotate(product_count=Count("product"))
        .order_by("name")
    )
    if q:
        categories = categories.filter(
            Q(name__icontains=q) | Q(parent__name__icontains=q)
        )

    return render(
        request,
        "catalog/category_list.html",
        {"categories": categories, "q": q},
    )


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            log_audit(
                request.user,
                "CREATION_CATEGORIE",
                f"Création de la catégorie '{category.name}' (id={category.pk})",
            )
            messages.success(request, f"Catégorie '{category.name}' créée.")
            return redirect("catalog:category_list")
    else:
        form = CategoryForm()

    return render(
        request,
        "catalog/category_form.html",
        {"form": form, "page_title": "Nouvelle catégorie"},
    )


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            log_audit(
                request.user,
                "MODIFICATION_CATEGORIE",
                f"Mise à jour de la catégorie '{category.name}' (id={category.pk})",
            )
            messages.success(request, f"Catégorie '{category.name}' mise à jour.")
            return redirect("catalog:category_list")
    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "catalog/category_form.html",
        {"form": form, "category": category, "page_title": f"Modifier : {category.name}"},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        name = category.name
        category_id = category.pk
        category.delete()
        log_audit(
            request.user,
            "SUPPRESSION_CATEGORIE",
            f"Suppression de la catégorie '{name}' (id={category_id})",
        )
        messages.success(request, f"Catégorie '{name}' supprimée.")
        return redirect("catalog:category_list")

    return render(
        request,
        "catalog/category_confirm_delete.html",
        {"category": category},
    )

# Ajouter article avec code a barres (scan) et recherche par code a barres

@login_required
def barcode_lookup(request):
    code = (request.GET.get("code") or "").strip()
    if not code:
        return JsonResponse({"found": False, "error": "Code vide."}, status=400)

    product = (
        Product.objects.select_related("book_meta")
        .filter(
            Q(barcode__iexact=code)
            | Q(sku__iexact=code)
            | Q(book_meta__isbn__iexact=code)
        )
        .first()
    )

    if product:
        return JsonResponse({
            "found": True,
            "product_id": product.pk,
            "title": product.title,
            "sku": product.sku,
            "stock_qty": product.stock_qty,
            "redirect_url": reverse("catalog:product_detail", args=[product.pk]),
        })

    create_url = f"{reverse('catalog:product_create')}?barcode={code}"
    return JsonResponse({
        "found": False,
        "code": code,
        "redirect_url": create_url,
    })


# --- CRUD Articles & Stock ---

@login_required
def product_list(request):
    q = request.GET.get("q", "").strip()
    product_type = request.GET.get("type", "").strip()
    visibility = request.GET.get("visibility", "").strip()

    products = (
        Product.objects.select_related("category", "supplier", "book_meta")
        .filter(is_active=True)
        .order_by("title")
    )
    if visibility == "catalog":
        products = products.filter(show_in_catalog=True)
    elif visibility == "hidden":
        products = products.filter(show_in_catalog=False)
    if q:
        products = products.filter(
            Q(sku__icontains=q)
            | Q(barcode__icontains=q)
            | Q(title__icontains=q)
            | Q(book_meta__isbn__icontains=q)
            | Q(book_meta__author__icontains=q)
        )

    if product_type in dict(Product.ProductType.choices):
        products = products.filter(product_type=product_type)

    context = {
        "products": products,
        "q": q,
        "product_type": product_type,
        "product_types": Product.ProductType.choices,
    }
    return render(request, "catalog/product_list.html", context)


@login_required
def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related("category", "supplier", "book_meta"),
        pk=pk,
    )
    movements = product.movements.order_by("-created_at")[:30]
    movement_form = StockMovementForm()

    if request.method == "POST":
        movement_form = StockMovementForm(request.POST)
        if movement_form.is_valid():
            try:
                movement_type = movement_form.cleaned_data["movement_type"]
                quantity = movement_form.cleaned_data["quantity"]
                note = movement_form.cleaned_data["note"]
                apply_stock_movement(
                    product_id=product.pk,
                    movement_type=movement_type,
                    quantity=quantity,
                    note=note,
                )
                log_audit(
                    request.user,
                    "MOUVEMENT_STOCK",
                    f"Article '{product.title}' (SKU: {product.sku}, id={product.pk}) : {movement_type} ({quantity}) - {note or 'sans note'}",
                )
                messages.success(request, "Mouvement de stock enregistré.")
                return redirect("catalog:product_detail", pk=product.pk)
            except ValidationError as exc:
                messages.error(request, str(exc))

    context = {
        "product": product,
        "movements": movements,
        "movement_form": movement_form,
    }
    return render(request, "catalog/product_detail.html", context)


@login_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            log_audit(
                request.user,
                "CREATION_ARTICLE",
                f"Création de l'article '{product.title}' (SKU: {product.sku}, id={product.pk}, stock: {product.stock_qty})",
            )
            messages.success(request, f"Article '{product.title}' créé avec succès.")
            return redirect("catalog:product_detail", pk=product.pk)
    else:
        scanned_barcode = (request.GET.get("barcode") or "").strip()
        scanned_sku = (request.GET.get("sku") or "").strip()
        initial = {}
        if scanned_barcode:
            initial["barcode"] = scanned_barcode
        if scanned_sku:
            initial["sku"] = scanned_sku
        form = ProductForm(initial=initial or None)

    return render(
        request,
        "catalog/product_form.html",
        {
            "form": form,
            "page_title": "Nouvel article",
            "scanned_barcode": (request.GET.get("barcode") or "").strip(),
        },
    )


@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            log_audit(
                request.user,
                "MODIFICATION_ARTICLE",
                f"Mise à jour de l'article '{product.title}' (SKU: {product.sku}, id={product.pk}, stock: {product.stock_qty})",
            )
            messages.success(request, f"Article '{product.title}' mis à jour.")
            return redirect("catalog:product_detail", pk=product.pk)
    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "catalog/product_form.html",
        {"form": form, "product": product, "page_title": f"Modifier : {product.title}"},
    )


@login_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        title = product.title
        sku = product.sku
        product_id = product.pk
        product.delete()
        log_audit(
            request.user,
            "SUPPRESSION_ARTICLE",
            f"Suppression de l'article '{title}' (SKU: {sku}, id={product_id})",
        )
        messages.success(request, f"Article '{title}' supprimé.")
        return redirect("catalog:product_list")

    return render(request, "catalog/product_confirm_delete.html", {"product": product})




# visibilite dans la vitrine (article et catalogue)
@login_required
@require_POST
def category_toggle_landing(request, pk):
    category = get_object_or_404(Category, pk=pk)
    category.show_on_landing = not category.show_on_landing
    category.save(update_fields=["show_on_landing"])

    etat = "visible sur la vitrine" if category.show_on_landing else "masquée de la vitrine"
    log_audit(
        request.user,
        "MODIFICATION_CATEGORIE",
        f"Catégorie '{category.name}' (id={category.pk}) : {etat}",
    )
    messages.success(request, f"Catégorie '{category.name}' : {etat}.")
    return redirect("catalog:category_list")


@login_required
@require_POST
def product_toggle_catalog(request, pk):
    product = get_object_or_404(Product, pk=pk)
    product.show_in_catalog = not product.show_in_catalog
    product.save(update_fields=["show_in_catalog"])

    etat = "affiché dans le catalogue/vitrine" if product.show_in_catalog else "masqué du catalogue/vitrine"
    log_audit(
        request.user,
        "MODIFICATION_ARTICLE",
        f"Article '{product.title}' (SKU: {product.sku}, id={product.pk}) : {etat}",
    )
    messages.success(request, f"Article '{product.title}' : {etat}.")
    return redirect("catalog:product_list")