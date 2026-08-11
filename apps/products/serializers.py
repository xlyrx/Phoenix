from rest_framework import serializers

from core.tenant_context import get_current_tenant
from .models import Product, ProductImage


def validate_string_list(value, field_name):
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise serializers.ValidationError(
            f"{field_name} must be a list of non-empty strings."
        )
    return [item.strip() for item in value]


class ProductImageSerializer(serializers.ModelSerializer):
    product = serializers.SlugRelatedField(
        slug_field="uuid",
        queryset=Product.objects.all(),
    )

    class Meta:
        model = ProductImage
        fields = (
            "uuid",
            "product",
            "url",
            "alt_text",
            "sort_order",
            "is_primary",
            "created_at",
        )
        read_only_fields = ("uuid", "created_at")

    def validate_product(self, value):
        request = self.context["request"]
        if value.tenant_id != get_current_tenant(request).id:
            raise serializers.ValidationError(
                "The product does not belong to the current tenant."
            )
        return value


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    created_by_username = serializers.CharField(
        source="created_by.username",
        read_only=True,
    )

    class Meta:
        model = Product
        fields = (
            "uuid",
            "status",
            "title",
            "description",
            "brand",
            "category",
            "materials",
            "primary_color",
            "secondary_color",
            "size",
            "weight",
            "weight_unit",
            "dimensions",
            "sku",
            "quantity",
            "price",
            "currency",
            "keywords",
            "tags",
            "seo_title",
            "seo_description",
            "images",
            "created_by_username",
            "ai_generated_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "uuid",
            "created_by_username",
            "ai_generated_at",
            "created_at",
            "updated_at",
        )

    def validate_materials(self, value):
        return validate_string_list(value, "materials")

    def validate_keywords(self, value):
        return validate_string_list(value, "keywords")

    def validate_tags(self, value):
        return validate_string_list(value, "tags")

    def validate_currency(self, value):
        normalized = value.upper()
        if len(normalized) != 3 or not normalized.isalpha():
            raise serializers.ValidationError(
                "Currency must be a three-letter ISO code."
            )
        return normalized

    def validate(self, attrs):
        attrs = super().validate(attrs)
        sku = attrs.get("sku")
        if sku:
            tenant = get_current_tenant(self.context["request"])
            queryset = Product.objects.filter(tenant=tenant, sku=sku)
            if self.instance:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                raise serializers.ValidationError(
                    {"sku": "SKU values must be unique within a tenant."}
                )
        return attrs
