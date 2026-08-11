from django.db.models import Q
from rest_framework import permissions, viewsets

from core.permissions import CanManageTenantData, CanViewTenantData
from core.tenant_context import get_current_tenant
from core.viewsets import TenantScopedQuerysetMixin
from .models import Product, ProductImage
from .serializers import ProductImageSerializer, ProductSerializer


class TenantRoleViewSetMixin:
    def get_permissions(self):
        role_permission = (
            CanViewTenantData
            if self.request.method in permissions.SAFE_METHODS
            else CanManageTenantData
        )
        return [permissions.IsAuthenticated(), role_permission()]


class ProductViewSet(
    TenantRoleViewSetMixin,
    TenantScopedQuerysetMixin,
    viewsets.ModelViewSet,
):
    serializer_class = ProductSerializer
    lookup_field = "uuid"
    queryset = Product.objects.select_related("created_by", "tenant").prefetch_related(
        "images"
    )

    def get_queryset(self):
        queryset = super().get_queryset()
        status_value = self.request.query_params.get("status")
        search = self.request.query_params.get("search")

        if status_value:
            queryset = queryset.filter(status=status_value)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(sku__icontains=search)
                | Q(category__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        serializer.save(
            tenant=get_current_tenant(self.request),
            created_by=self.request.user,
        )


class ProductImageViewSet(TenantRoleViewSetMixin, viewsets.ModelViewSet):
    serializer_class = ProductImageSerializer
    lookup_field = "uuid"

    def get_queryset(self):
        return ProductImage.objects.select_related("product").filter(
            product__tenant=get_current_tenant(self.request)
        )
