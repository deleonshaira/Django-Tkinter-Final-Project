from django.db import models


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('tops', 'Tops'),
        ('bottoms', 'Bottoms'),
        ('outerwear', 'Outerwear'),
        ('dresses', 'Dresses'),
        ('footwear', 'Footwear'),
        ('accessories', 'Accessories'),
    ]
    SIZE_CHOICES = [
        ('XS', 'XS'),
        ('S', 'S'),
        ('M', 'M'),
        ('L', 'L'),
        ('XL', 'XL'),
        ('XXL', 'XXL'),
        ('FREE', 'Free Size'),
    ]

    name = models.CharField(max_length=100)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default='tops')
    size = models.CharField(max_length=4, choices=SIZE_CHOICES, default='M')
    color = models.CharField(max_length=30, default='Black')
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.color}/{self.size} ({self.quantity})"
