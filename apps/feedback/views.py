from rest_framework import permissions, viewsets

from core.permissions import HasTenantMembership
from core.tenant_context import get_current_tenant
from .models import Feedback
from .serializers import FeedbackSerializer


class FeedbackViewSet(viewsets.ModelViewSet):
    serializer_class = FeedbackSerializer
    permission_classes = (permissions.IsAuthenticated, HasTenantMembership)
    lookup_field = "uuid"
    http_method_names = ("get", "post", "head", "options")

    def get_queryset(self):
        return Feedback.objects.filter(
            tenant=get_current_tenant(self.request),
            user=self.request.user,
        )

    def perform_create(self, serializer):
        serializer.save(
            tenant=get_current_tenant(self.request),
            user=self.request.user,
        )
