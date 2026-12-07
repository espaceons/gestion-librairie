from decimal import Decimal
from django.db import models


class PrintJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "En attente"
        PRINTING = "printing", "En cours"
        READY = "ready", "Prêt"
        DELIVERED = "delivered", "Remis"

    customer_name = models.CharField(max_length=120)
    customer_phone = models.CharField(max_length=30, blank=True)
    page_count = models.PositiveIntegerField(default=1)
    copies = models.PositiveIntegerField(default=1)
    is_color = models.BooleanField(default=False)
    double_sided = models.BooleanField(default=True)
    unit_page_price = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("0.100"))
    total_price = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.QUEUED)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        self.total_price = Decimal(self.page_count * self.copies) * self.unit_page_price
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Impression #{self.id} - {self.customer_name} ({self.get_status_display()})"