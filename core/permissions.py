from rest_framework import permissions

from apps.tenants.models import Membership
from .tenant_context import get_current_membership


class HasTenantMembership(permissions.BasePermission):
    """
    Requires the request user to belong to the tenant in X-Tenant-ID.
    """

    def has_permission(self, request, view):
        request.current_membership = get_current_membership(request)
        request.current_tenant = request.current_membership.tenant
        return True


class HasTenantRole(HasTenantMembership):
    """
    Base class for permissions that require one of the allowed tenant roles.
    """

    allowed_roles = ()

    def has_permission(self, request, view):
        super().has_permission(request, view)
        return request.current_membership.role in self.allowed_roles


class IsTenantOwnerOrAdmin(HasTenantRole):
    allowed_roles = (
        Membership.Role.OWNER,
        Membership.Role.ADMIN,
    )


class CanManageTenantData(HasTenantRole):
    allowed_roles = (
        Membership.Role.OWNER,
        Membership.Role.ADMIN,
        Membership.Role.MANAGER,
        Membership.Role.STAFF,
    )


class CanViewTenantData(HasTenantRole):
    allowed_roles = (
        Membership.Role.OWNER,
        Membership.Role.ADMIN,
        Membership.Role.MANAGER,
        Membership.Role.STAFF,
        Membership.Role.ACCOUNTANT,
        Membership.Role.VIEWER,
    )


class CanManageTenantObject(permissions.BasePermission):
    """
    Allows tenant owners and administrators to change the tenant itself.

    Tenant list visibility is still constrained by the view queryset.
    """

    def has_object_permission(self, request, view, obj):
        return Membership.objects.filter(
            tenant=obj,
            user=request.user,
            role__in=(Membership.Role.OWNER, Membership.Role.ADMIN),
            is_active=True,
            tenant__is_active=True,
        ).exists()
