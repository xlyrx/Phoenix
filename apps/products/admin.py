from django.contrib import admin

from .models import Product, ProductImage


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "tenant",
        "status",
        "sku",
        "price",
        "currency",
        "updated_at",
    )
    list_filter = ("status", "currency", "tenant")
    search_fields = ("title", "sku", "tenant__name")
    raw_id_fields = ("tenant", "created_by")
    inlines = (ProductImageInline,)


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "is_primary", "sort_order", "created_at")
    raw_id_fields = ("product",)
