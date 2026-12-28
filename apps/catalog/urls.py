from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
   # Catalogue / Catégories
    path("", views.category_list, name="category_list"),
    path("categories/new/", views.category_create, name="category_create"),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
    path("categories/<int:pk>/toggle-landing/", views.category_toggle_landing, name="category_toggle_landing"),

    # Articles / Produits
    path("articles/", views.product_list, name="product_list"),
    path("articles/new/", views.product_create, name="product_create"),
    path("articles/<int:pk>/", views.product_detail, name="product_detail"),
    path("articles/<int:pk>/edit/", views.product_update, name="product_update"),
    path("articles/<int:pk>/delete/", views.product_delete, name="product_delete"),
    path("articles/<int:pk>/toggle-catalog/", views.product_toggle_catalog, name="product_toggle_catalog"),

    # gestion avec scanners de codes-barres
    path("scan/lookup/", views.barcode_lookup, name="barcode_lookup"),
]