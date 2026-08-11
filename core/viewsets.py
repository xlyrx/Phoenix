from .tenant_context import get_current_tenant


class TenantScopedQuerysetMixin:
    """
    Filters tenant-owned querysets by the tenant in X-Tenant-ID.
    """

    tenant_field = "tenant"

    def get_current_tenant(self):
        if not hasattr(self.request, "current_tenant"):
            self.request.current_tenant = get_current_tenant(self.request)

        return self.request.current_tenant

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.filter(**{self.tenant_field: self.get_current_tenant()})

    def perform_create(self, serializer):
        serializer.save(**{self.tenant_field: self.get_current_tenant()})
