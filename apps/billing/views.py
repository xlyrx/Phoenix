from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from core.permissions import CanViewTenantData
from .models import Subscription
from .serializers import SubscriptionSerializer


PLAN_CATALOG = (
    {
        "code": "starter",
        "name": "Starter",
        "monthly_price_usd": 19,
        "monthly_ai_credits": 50,
        "shops": 1,
    },
    {
        "code": "professional",
        "name": "Professional",
        "monthly_price_usd": 39,
        "monthly_ai_credits": 200,
        "shops": 3,
    },
    {
        "code": "business",
        "name": "Business",
        "monthly_price_usd": 79,
        "monthly_ai_credits": 1000,
        "shops": 10,
    },
)


class PlanCatalogView(APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        return Response(PLAN_CATALOG)


class CurrentSubscriptionView(APIView):
    permission_classes = (permissions.IsAuthenticated, CanViewTenantData)

    def get(self, request):
        subscription, _ = Subscription.objects.get_or_create(
            tenant=request.current_tenant
        )
        return Response(SubscriptionSerializer(subscription).data)
