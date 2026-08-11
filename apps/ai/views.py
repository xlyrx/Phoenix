from django.conf import settings
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import Product
from apps.products.serializers import ProductSerializer
from core.permissions import CanManageTenantData, CanViewTenantData
from core.tenant_context import get_current_tenant
from .quota import complete_event, get_balance, refund_credit, reserve_credit
from .serializers import GenerateProductContentSerializer
from .services import (
    AIContentGenerator,
    AIProviderNotConfigured,
    AIProviderResponseError,
)


class AIServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "AI content generation is temporarily unavailable."
    default_code = "ai_service_unavailable"


class AIQuotaView(APIView):
    permission_classes = (permissions.IsAuthenticated, CanViewTenantData)

    def get(self, request):
        balance = get_balance(request.current_tenant)
        return Response(
            {
                "monthly_limit": balance.monthly_limit,
                "used_credits": balance.used_credits,
                "remaining_credits": balance.remaining_credits,
                "cycle_started_at": balance.cycle_started_at,
            }
        )


class GenerateProductContentView(APIView):
    permission_classes = (permissions.IsAuthenticated, CanManageTenantData)

    def post(self, request):
        serializer = GenerateProductContentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tenant = get_current_tenant(request)
        try:
            product = Product.objects.get(
                uuid=serializer.validated_data["product_uuid"],
                tenant=tenant,
            )
        except Product.DoesNotExist:
            return Response(
                {"detail": "Product not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        event = reserve_credit(
            tenant=tenant,
            user=request.user,
            product=product,
            operation="generate_product_content",
        )
        try:
            result = AIContentGenerator().generate(
                product=product,
                language=serializer.validated_data["language"],
                tone=serializer.validated_data["tone"],
            )
        except (AIProviderNotConfigured, AIProviderResponseError) as exc:
            refund_credit(event=event, error_message=str(exc))
            raise AIServiceUnavailable(detail=str(exc)) from exc
        except Exception as exc:
            refund_credit(event=event, error_message=str(exc))
            raise AIServiceUnavailable() from exc

        content = result["content"]
        product.title = content["title"]
        product.description = content["description"]
        product.keywords = content["keywords"]
        product.tags = content["tags"]
        product.seo_title = content["seo_title"]
        product.seo_description = content["seo_description"]
        product.ai_generated_at = timezone.now()
        product.save(
            update_fields=(
                "title",
                "description",
                "keywords",
                "tags",
                "seo_title",
                "seo_description",
                "ai_generated_at",
                "updated_at",
            )
        )
        complete_event(
            event=event,
            model=result.get("model", settings.ANTHROPIC_MODEL),
            input_tokens=result.get("input_tokens", 0),
            output_tokens=result.get("output_tokens", 0),
        )
        balance = get_balance(tenant)
        return Response(
            {
                "product": ProductSerializer(product).data,
                "remaining_credits": balance.remaining_credits,
            }
        )
