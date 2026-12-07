from django.contrib import admin
from .models import Category, Supplier, Product, BookMeta, StockMovement


class BookMetaInline(admin.StackedInline):
    model = BookMeta
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "barcode", "title", "product_type", "selling_price", "stock_qty", "min_stock_alert")
    list_filter = ("product_type", "category", "is_active")
    search_fields = ("sku", "barcode", "title", "book_meta__isbn", "book_meta__author")
    inlines = [BookMetaInline]


admin.site.register(Category)
admin.site.register(Supplier)
admin.site.register(StockMovement)