import json
from functools import wraps

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from catalog.models import BookMeta, Category, Product, StockMovement
from catalog.services import apply_stock_movement
from core.utils import log_audit

from .models import ApiToken


def api_auth_required(view_func):
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if request.user.is_authenticated:
            return view_func(request, *args, **kwargs)

        auth_header = request.headers.get("Authorization", "")
        token_key = ""
        if auth_header.startswith("Bearer "):
            token_key = auth_header.removeprefix("Bearer ").strip()
        else:
            token_key = (request.headers.get("X-Api-Key") or "").strip()

        if token_key:
            token = (
                ApiToken.objects.select_related("user")
                .filter(key=token_key, is_active=True, user__is_active=True)
                .first()
            )
            if token:
                request.user = token.user
                return view_func(request, *args, **kwargs)

        return JsonResponse({"error": "Authentification requise."}, status=401)

    return _wrapped


@api_auth_required
@require_GET
def catalog_lookup(request):
    code = (request.GET.get("code") or "").strip()
    if not code:
        return JsonResponse({"error": "Paramètre 'code' requis."}, status=400)

    product = (
        Product.objects.select_related("category", "supplier", "book_meta")
        .filter(
            Q(barcode__iexact=code)
            | Q(sku__iexact=code)
            | Q(book_meta__isbn__iexact=code)
        )
        .first()
    )

    if not product:
        return JsonResponse({"found": False, "code": code}, status=404)

    book_meta = getattr(product, "book_meta", None)
    return JsonResponse({
        "found": True,
        "product": {
            "id": product.pk,
            "sku": product.sku,
            "barcode": product.barcode,
            "title": product.title,
            "product_type": product.product_type,
            "selling_price": str(product.selling_price),
            "stock_qty": product.stock_qty,
            "isbn": book_meta.isbn if book_meta else None,
        },
    })


@api_auth_required
@require_POST
def product_create_api(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide."}, status=400)

    sku = (payload.get("sku") or payload.get("barcode") or "").strip()
    title = (payload.get("title") or "").strip()
    if not sku or not title:
        return JsonResponse({"error": "Les champs 'sku' et 'title' sont requis."}, status=400)

    if Product.objects.filter(sku=sku).exists():
        return JsonResponse({"error": "Un article avec ce SKU existe déjà."}, status=409)

    category = None
    if payload.get("category_id"):
        category = Category.objects.filter(pk=payload["category_id"]).first()

    product_type = payload.get("product_type") or Product.ProductType.STATIONERY
    product = Product.objects.create(
        sku=sku,
        barcode=(payload.get("barcode") or "").strip(),
        title=title,
        product_type=product_type,
        category=category,
        selling_price=payload.get("selling_price") or "0.000",
        purchase_price=payload.get("purchase_price") or "0.000",
        stock_qty=int(payload.get("stock_qty") or 0),
    )

    isbn = (payload.get("isbn") or "").replace("-", "").replace(" ", "").strip()
    if product_type == Product.ProductType.BOOK or isbn:
        if not isbn:
            product.delete()
            return JsonResponse({"error": "L'ISBN est requis pour un livre."}, status=400)
        BookMeta.objects.create(
            product=product,
            isbn=isbn,
            author=(payload.get("author") or "").strip(),
            publisher=(payload.get("publisher") or "").strip(),
            school_level=(payload.get("school_level") or "").strip(),
        )

    log_audit(request.user, "API_CREATION_ARTICLE", f"API création '{product.title}' (SKU: {product.sku})")
    return JsonResponse({"id": product.pk, "sku": product.sku, "title": product.title}, status=201)


@api_auth_required
@require_POST
def stock_movement_api(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide."}, status=400)

    try:
        movement = apply_stock_movement(
            product_id=payload["product_id"],
            movement_type=payload.get("movement_type") or StockMovement.MovementType.IN,
            quantity=payload.get("quantity", 1),
            note=(payload.get("note") or "Scan API").strip(),
        )
    except (KeyError, ValueError, ValidationError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    log_audit(
        request.user,
        "API_MOUVEMENT_STOCK",
        f"API stock produit #{movement.product_id} ({movement.movement_type} {movement.quantity})",
    )
    return JsonResponse({
        "movement_id": movement.pk,
        "product_id": movement.product_id,
        "new_stock_qty": movement.product.stock_qty,
    })