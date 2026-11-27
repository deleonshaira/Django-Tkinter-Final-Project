from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'size', 'color', 'price', 'quantity')
    list_filter = ('category', 'size')
    search_fields = ('name', 'color')
