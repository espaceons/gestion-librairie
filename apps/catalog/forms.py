# apps/catalog/forms.py
from django import forms
from .models import BookMeta, Category, Product, StockMovement


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "parent", "show_on_landing"]
        labels = {
            "name": "Nom de la catégorie",
            "parent": "Catégorie parente (optionnel)",
        }
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Ex: Manuels scolaires, Romans, Papeterie..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Category.objects.order_by("name")
        if self.instance and self.instance.pk:
            descendant_ids = {self.instance.pk}
            to_check = [self.instance.pk]
            while to_check:
                current_id = to_check.pop()
                children_ids = list(
                    Category.objects.filter(parent_id=current_id).values_list("pk", flat=True)
                )
                for cid in children_ids:
                    if cid not in descendant_ids:
                        descendant_ids.add(cid)
                        to_check.append(cid)
            qs = qs.exclude(pk__in=descendant_ids)
        self.fields["parent"].queryset = qs


class ProductForm(forms.ModelForm):
    isbn = forms.CharField(
        label="ISBN",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ex: 9782070360024"}),
    )
    author = forms.CharField(
        label="Auteur",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Nom de l'auteur"}),
    )
    publisher = forms.CharField(
        label="Éditeur",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Maison d'édition"}),
    )
    school_level = forms.CharField(
        label="Niveau scolaire",
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Ex: 6ème année primaire, Collège..."}),
    )

    class Meta:
        model = Product
        fields = [
            "sku",
            "barcode",
            "title",
            "product_type",
            "category",
            "supplier",
            "purchase_price",
            "selling_price",
            "tax_rate",
            "stock_qty",
            "min_stock_alert",
            "is_active",
            "show_in_catalog",
            "cover_image",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and hasattr(self.instance, "book_meta"):
            meta = self.instance.book_meta
            self.fields["isbn"].initial = meta.isbn
            self.fields["author"].initial = meta.author
            self.fields["publisher"].initial = meta.publisher
            self.fields["school_level"].initial = meta.school_level

    def clean(self):
        cleaned_data = super().clean()
        product_type = cleaned_data.get("product_type")
        isbn = (cleaned_data.get("isbn") or "").strip()

        if product_type == Product.ProductType.BOOK and not isbn:
            self.add_error("isbn", "L'ISBN est requis pour un livre ou manuel scolaire.")

        if isbn:
            qs = BookMeta.objects.filter(isbn=isbn)
            if self.instance and self.instance.pk and hasattr(self.instance, "book_meta"):
                qs = qs.exclude(pk=self.instance.book_meta.pk)
            if qs.exists():
                self.add_error("isbn", "Cet ISBN est déjà associé à un autre article.")

        return cleaned_data

    def save(self, commit=True):
        product = super().save(commit=commit)
        if not commit:
            return product

        isbn = (self.cleaned_data.get("isbn") or "").strip()
        author = (self.cleaned_data.get("author") or "").strip()
        publisher = (self.cleaned_data.get("publisher") or "").strip()
        school_level = (self.cleaned_data.get("school_level") or "").strip()

        if product.product_type == Product.ProductType.BOOK or isbn:
            BookMeta.objects.update_or_create(
                product=product,
                defaults={
                    "isbn": isbn,
                    "author": author,
                    "publisher": publisher,
                    "school_level": school_level,
                },
            )
        elif hasattr(product, "book_meta"):
            product.book_meta.delete()

        return product


class StockMovementForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = ["movement_type", "quantity", "note"]

    def clean_quantity(self):
        qty = self.cleaned_data.get("quantity")
        if qty is None or qty <= 0:
            raise forms.ValidationError("Saisissez une quantité positive supérieure à zéro.")
        return qty