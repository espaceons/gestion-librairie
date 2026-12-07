from decimal import Decimal
from django.conf import settings
from django.db import models
from catalog.models import Product


class Sale(models.Model):
    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Espèces"
        CARD = "card", "Carte bancaire"
        CHECK = "check", "Chèque"
        CREDIT = "credit", "Compte / Crédit"

    cashier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="sales")
    payment_method = models.CharField(max_length=15, choices=PaymentMethod.choices, default=PaymentMethod.CASH)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    total_amount = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Ticket #{self.id} - {self.total_amount}"


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=3)
    line_total = models.DecimalField(max_digits=10, decimal_places=3)

    def __str__(self):
        return f"{self.quantity} x {self.product.title}"