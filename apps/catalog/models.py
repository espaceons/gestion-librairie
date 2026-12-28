from decimal import Decimal
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="children",
    )
    show_on_landing = models.BooleanField(
        default=True,
        verbose_name="Afficher sur la vitrine",
    )

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    class ProductType(models.TextChoices):
        BOOK = "book", "Livre / Manuel"
        STATIONERY = "stationery", "Papeterie / Fourniture"
        SERVICE = "service", "Service / Impression"

    sku = models.CharField(max_length=50, unique=True)
    barcode = models.CharField(max_length=32, blank=True, db_index=True)
    title = models.CharField(max_length=255)
    product_type = models.CharField(max_length=20, choices=ProductType.choices, default=ProductType.STATIONERY)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    selling_price = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"))
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("19.00"))
    stock_qty = models.IntegerField(default=0)
    min_stock_alert = models.IntegerField(default=5)
    cover_image = models.ImageField(upload_to="covers/", blank=True, null=True)
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    show_in_catalog = models.BooleanField(
        default=True,
        verbose_name="Afficher dans le catalogue",
    )

    def __str__(self):
        return f"{self.title} ({self.sku})"

# isbn : International Standard Book Number
# sku : Stock Keeping Unit, en français UGS ou unité de gestion des stocks

class BookMeta(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="book_meta")
    isbn = models.CharField(max_length=20, unique=True)
    author = models.CharField(max_length=180, blank=True)
    publisher = models.CharField(max_length=180, blank=True)
    school_level = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.product.title} - ISBN {self.isbn}"


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        IN = "in", "Entrée stock"
        OUT = "out", "Sortie vente"
        ADJUST = "adjust", "Ajustement inventaire"
        RETURN = "return", "Retour client / fournisseur"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField(max_length=15, choices=MovementType.choices)
    quantity = models.IntegerField()
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_movement_type_display()} : {self.product.title} ({self.quantity})"