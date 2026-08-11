import uuid

from django.db.models import Q
from rest_framework.exceptions import PermissionDenied

from apps.tenants.models import Membership


TENANT_HEADER = "HTTP_X_TENANT_ID"


def get_tenant_identifier(request):
    return request.META.get(TENANT_HEADER)


def get_current_membership(request, *, required=True):
    """
    Resolves the active tenant membership from the X-Tenant-ID request header.
    """

    tenant_identifier = get_tenant_identifier(request)

    if not tenant_identifier:
        if required:
            raise PermissionDenied("X-Tenant-ID header is required.")

        return None

    tenant_query = Q(tenant__slug=tenant_identifier)

    if tenant_identifier.isdigit():
        tenant_query |= Q(tenant__id=int(tenant_identifier))

    try:
        tenant_query |= Q(tenant__uuid=uuid.UUID(tenant_identifier))
    except ValueError:
        pass

    membership = (
        Membership.objects.select_related("tenant", "user")
        .filter(
            tenant_query,
            user=request.user,
            is_active=True,
            tenant__is_active=True,
        )
        .first()
    )

    if not membership and required:
        raise PermissionDenied("You do not have access to this tenant.")

    return membership


def get_current_tenant(request, *, required=True):
    membership = get_current_membership(request, required=required)

    if not membership:
        return None

    return membership.tenant
