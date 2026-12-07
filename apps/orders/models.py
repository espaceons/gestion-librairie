from decimal import Decimal
from django.db import models
from catalog.models import Product


class SpecialOrder(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "À commander"
        ORDERED = "ordered", "Commandé fournisseur"
        ARRIVED = "arrived", "Arrivé en boutique"
        PICKED_UP = "picked_up", "Retiré"

    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=30)
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Commande #{self.id} - {self.product.title}"