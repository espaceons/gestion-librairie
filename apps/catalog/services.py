# apps/catalog/services.py
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Product, StockMovement


@transaction.atomic
def apply_stock_movement(*, product_id, movement_type, quantity, note=""):
    qty = int(quantity)
    if qty <= 0:
        raise ValidationError("La quantité doit être supérieure à zéro.")

    product = Product.objects.select_for_update().get(pk=product_id)

    if movement_type == StockMovement.MovementType.IN:
        delta = qty
    elif movement_type == StockMovement.MovementType.RETURN:
        delta = qty
    elif movement_type == StockMovement.MovementType.OUT:
        if product.stock_qty < qty:
            raise ValidationError(f"Stock insuffisant ({product.stock_qty} disponible).")
        delta = -qty
    elif movement_type == StockMovement.MovementType.ADJUST:
        # Ici, quantity représente le nouveau stock cible ou un ajustement selon votre choix ;
        # ce bloc définit quantity comme le nouveau stock cible (>= 0).
        delta = qty - product.stock_qty
    else:
        raise ValidationError("Type de mouvement invalide.")

    product.stock_qty += delta
    product.save(update_fields=["stock_qty"])

    return StockMovement.objects.create(
        product=product,
        movement_type=movement_type,
        quantity=delta,
        note=note,
    )