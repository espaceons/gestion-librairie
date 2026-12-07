# apps/reporting/views.py
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Sum
from django.shortcuts import render
from catalog.models import Product
from pos.models import Sale, SaleItem


@login_required
def dashboard(request):
    sales_agg = Sale.objects.aggregate(
        total=Sum("total_amount"),
        count=Count("id"),
    )
    total_sales = sales_agg["total"] or Decimal("0.000")
    sales_count = sales_agg["count"] or 0

    active_products_count = Product.objects.filter(is_active=True).count()

    low_stock_products = Product.objects.filter(
        is_active=True,
        stock_qty__lte=F("min_stock_alert"),
    ).order_by("stock_qty", "title")

    recent_sales = (
        Sale.objects.select_related("cashier")
        .order_by("-created_at")[:8]
    )

    top_products = (
        SaleItem.objects.values("product__title")
        .annotate(
            total_qty=Sum("quantity"),
            total_amount=Sum("line_total"),
        )
        .order_by("-total_qty")[:8]
    )

    context = {
        "total_sales": total_sales,
        "sales_count": sales_count,
        "active_products_count": active_products_count,
        "low_stock_products": low_stock_products,
        "recent_sales": recent_sales,
        "top_products": top_products,
    }
    return render(request, "reporting/dashboard.html", context)