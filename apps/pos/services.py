from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from catalog.models import Product, StockMovement
from .models import Sale, SaleItem


@transaction.atomic
def create_sale(*, cashier, items_data, payment_method="cash", discount_amount=Decimal("0.000")):
    """
    items_data: liste de dictionnaires [{"product_id": 1, "quantity": 2}, ...]
    """
    if not items_data:
        raise ValidationError("Le panier est vide.")

    sale = Sale.objects.create(
        cashier=cashier,
        payment_method=payment_method,
        discount_amount=Decimal(str(discount_amount)),
    )

    subtotal = Decimal("0.000")

    for entry in items_data:
        qty = int(entry["quantity"])
        if qty <= 0:
            raise ValidationError("La quantité doit être supérieure à zéro.")

        product = Product.objects.select_for_update().get(pk=entry["product_id"])
        if product.stock_qty < qty:
            raise ValidationError(f"Stock insuffisant pour '{product.title}' (disponible : {product.stock_qty}).")

        unit_price = product.selling_price
        line_total = unit_price * qty
        subtotal += line_total

        SaleItem.objects.create(
            sale=sale,
            product=product,
            quantity=qty,
            unit_price=unit_price,
            line_total=line_total,
        )

        product.stock_qty -= qty
        product.save(update_fields=["stock_qty"])

        StockMovement.objects.create(
            product=product,
            movement_type=StockMovement.MovementType.OUT,
            quantity=-qty,
            note=f"Vente Ticket #{sale.id}",
        )

    final_total = max(Decimal("0.000"), subtotal - sale.discount_amount)
    sale.total_amount = final_total
    sale.save(update_fields=["total_amount"])
    return sale