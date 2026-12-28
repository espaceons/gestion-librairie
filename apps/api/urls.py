from django.urls import path
from . import views

app_name = "api"

urlpatterns = [
    path("catalog/lookup/", views.catalog_lookup, name="catalog_lookup"),
    path("catalog/products/", views.product_create_api, name="product_create"),
    path("catalog/stock-movements/", views.stock_movement_api, name="stock_movement"),
]