# apps/catalog/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CategoryForm, ProductForm, StockMovementForm
from .models import Category, Product, StockMovement
from .services import apply_stock_movement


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
        category.delete()
        messages.success(request, f"Catégorie '{name}' supprimée.")
        return redirect("catalog:category_list")

    return render(
        request,
        "catalog/category_confirm_delete.html",
        {"category": category},
    )


# --- CRUD Articles & Stock ---

@login_required
def product_list(request):
    q = request.GET.get("q", "").strip()
    product_type = request.GET.get("type", "").strip()

    products = (
        Product.objects.select_related("category", "supplier", "book_meta")
        .filter(is_active=True)
        .order_by("title")
    )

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
                apply_stock_movement(
                    product_id=product.pk,
                    movement_type=movement_form.cleaned_data["movement_type"],
                    quantity=movement_form.cleaned_data["quantity"],
                    note=movement_form.cleaned_data["note"],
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
            messages.success(request, f"Article '{product.title}' créé avec succès.")
            return redirect("catalog:product_detail", pk=product.pk)
    else:
        form = ProductForm()

    return render(
        request,
        "catalog/product_form.html",
        {"form": form, "page_title": "Nouvel article"},
    )


@login_required
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == "POST":
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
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
        product.delete()
        messages.success(request, f"Article '{title}' supprimé.")
        return redirect("catalog:product_list")

    return render(request, "catalog/product_confirm_delete.html", {"product": product})