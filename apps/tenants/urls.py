from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import MembershipViewSet, TenantContextView, TenantViewSet


router = DefaultRouter()
router.register("tenants", TenantViewSet, basename="tenant")
router.register("memberships", MembershipViewSet, basename="membership")


urlpatterns = router.urls
urlpatterns += [
    path("tenant-context/", TenantContextView.as_view(), name="tenant_context"),
]
