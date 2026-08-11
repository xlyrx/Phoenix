from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import CanManageTenantObject, HasTenantMembership
from .models import Membership, Tenant
from .serializers import (
    MembershipSerializer,
    TenantContextSerializer,
    TenantSerializer,
)


class TenantViewSet(viewsets.ModelViewSet):
    serializer_class = TenantSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_field = "uuid"

    def get_permissions(self):
        permission_classes = [permissions.IsAuthenticated]
        if self.action in {"update", "partial_update", "destroy"}:
            permission_classes.append(CanManageTenantObject)
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        return Tenant.objects.filter(
            memberships__user=self.request.user,
            memberships__is_active=True,
            is_active=True,
        ).distinct()

    def perform_create(self, serializer):
        tenant = serializer.save(owner=self.request.user)
        Membership.objects.get_or_create(
            tenant=tenant,
            user=self.request.user,
            defaults={"role": Membership.Role.OWNER},
        )


class MembershipViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MembershipSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return Membership.objects.filter(
            tenant__memberships__user=self.request.user,
            tenant__memberships__is_active=True,
        ).select_related(
            "tenant",
            "user",
        ).distinct()


class TenantContextView(APIView):
    permission_classes = (
        permissions.IsAuthenticated,
        HasTenantMembership,
    )

    def get(self, request):
        serializer = TenantContextSerializer(
            {
                "tenant": request.current_tenant,
                "membership": request.current_membership,
                "role": request.current_membership.role,
            }
        )
        return Response(serializer.data)
