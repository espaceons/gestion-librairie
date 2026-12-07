from django.db import models
from catalog.models import Product


class SchoolList(models.Model):
    school_name = models.CharField(max_length=150)
    grade_level = models.CharField(max_length=100)
    title = models.CharField(max_length=180)

    def __str__(self):
        return f"{self.title} - {self.school_name} ({self.grade_level})"


class SchoolListItem(models.Model):
    school_list = models.ForeignKey(SchoolList, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    mandatory = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.quantity} x {self.product.title}"