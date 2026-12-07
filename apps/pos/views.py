# apps/pos/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError
from catalog.models import Product
from .services import create_sale


@login_required
def pos_terminal(request):
    products = Product.objects.filter(is_active=True).order_by("title")

    if request.method == "POST":
        product_id = request.POST.get("product_id")
        quantity = request.POST.get("quantity", "1")
        payment_method = request.POST.get("payment_method", "cash")

        try:
            sale = create_sale(
                cashier=request.user,
                items_data=[{"product_id": product_id, "quantity": quantity}],
                payment_method=payment_method,
            )
            messages.success(request, f"Vente enregistrée (Ticket #{sale.id} - Total : {sale.total_amount}).")
            return redirect("pos:terminal")
        except ValidationError as exc:
            messages.error(request, str(exc))

    return render(request, "pos/terminal.html", {"products": products})