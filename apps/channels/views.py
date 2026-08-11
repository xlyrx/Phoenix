from django.utils import timezone
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.products.models import Product
from core.permissions import CanManageTenantData, CanViewTenantData
from core.tenant_context import get_current_tenant
from .etsy import (
    EtsyAPIError,
    EtsyClient,
    EtsyConfigurationError,
    begin_oauth,
    exchange_oauth_code,
)
from .models import ChannelConnection, ChannelListing
from .serializers import (
    ChannelConnectionSerializer,
    ChannelListingSerializer,
    EtsyDraftListingSerializer,
)


class ChannelServiceUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "The marketplace channel is temporarily unavailable."
    default_code = "channel_unavailable"


class ChannelConnectionViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ChannelConnectionSerializer
    lookup_field = "uuid"

    def get_permissions(self):
        role_permission = (
            CanViewTenantData
            if self.request.method in permissions.SAFE_METHODS
            else CanManageTenantData
        )
        return [permissions.IsAuthenticated(), role_permission()]

    def get_queryset(self):
        return ChannelConnection.objects.filter(
            tenant=get_current_tenant(self.request)
        )


class ChannelListingViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = ChannelListingSerializer
    permission_classes = (permissions.IsAuthenticated, CanViewTenantData)
    lookup_field = "uuid"

    def get_queryset(self):
        return ChannelListing.objects.select_related("product", "connection").filter(
            connection__tenant=get_current_tenant(self.request)
        )


class EtsyOAuthStartView(APIView):
    permission_classes = (permissions.IsAuthenticated, CanManageTenantData)

    def post(self, request):
        try:
            authorize_url = begin_oauth(
                tenant=get_current_tenant(request),
                user=request.user,
            )
        except EtsyConfigurationError as exc:
            raise ChannelServiceUnavailable(detail=str(exc)) from exc
        return Response({"authorize_url": authorize_url})


class EtsyOAuthCallbackView(APIView):
    permission_classes = (permissions.AllowAny,)

    def get(self, request):
        if request.query_params.get("error"):
            return Response(
                {
                    "detail": request.query_params.get(
                        "error_description", "Etsy authorization was denied."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        state_value = request.query_params.get("state")
        code = request.query_params.get("code")
        if not state_value or not code:
            return Response(
                {"detail": "The OAuth callback is missing state or code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            connection = exchange_oauth_code(state=state_value, code=code)
        except (EtsyAPIError, EtsyConfigurationError) as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(ChannelConnectionSerializer(connection).data)


class EtsyDraftListingView(APIView):
    permission_classes = (permissions.IsAuthenticated, CanManageTenantData)

    def post(self, request):
        serializer = EtsyDraftListingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        tenant = get_current_tenant(request)
        try:
            connection = ChannelConnection.objects.get(
                uuid=serializer.validated_data["connection_uuid"],
                tenant=tenant,
                provider=ChannelConnection.Provider.ETSY,
                status=ChannelConnection.Status.CONNECTED,
            )
            product = Product.objects.get(
                uuid=serializer.validated_data["product_uuid"],
                tenant=tenant,
            )
        except (ChannelConnection.DoesNotExist, Product.DoesNotExist):
            return Response(
                {"detail": "Connection or product not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        shop_id = serializer.validated_data.get("shop_id") or connection.shop_id
        if not shop_id:
            return Response(
                {"detail": "An Etsy shop_id is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if product.price is None:
            return Response(
                {"detail": "The product needs a price before Etsy export."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        payload = {
            "quantity": max(product.quantity, 1),
            "title": product.title[:140],
            "description": product.description,
            "price": str(product.price),
            "who_made": serializer.validated_data["who_made"],
            "when_made": serializer.validated_data["when_made"],
            "taxonomy_id": serializer.validated_data["taxonomy_id"],
            "is_supply": str(serializer.validated_data["is_supply"]).lower(),
            "tags": [tag[:20] for tag in product.tags[:13]],
            "materials": product.materials,
        }
        shipping_profile_id = serializer.validated_data.get("shipping_profile_id")
        if shipping_profile_id:
            payload["shipping_profile_id"] = shipping_profile_id

        try:
            result = EtsyClient(connection).create_draft_listing(
                shop_id=shop_id,
                payload=payload,
            )
        except (EtsyAPIError, EtsyConfigurationError) as exc:
            connection.last_error = str(exc)
            connection.status = ChannelConnection.Status.ERROR
            connection.save(
                update_fields=("last_error", "status", "updated_at")
            )
            raise ChannelServiceUnavailable(detail=str(exc)) from exc

        listing_id = str(result["listing_id"])
        listing, _ = ChannelListing.objects.update_or_create(
            connection=connection,
            product=product,
            defaults={
                "external_listing_id": listing_id,
                "external_url": result.get("url", ""),
                "state": result.get("state", "draft"),
                "sync_status": ChannelListing.SyncStatus.SYNCED,
                "last_error": "",
                "last_synced_at": timezone.now(),
            },
        )
        if not connection.shop_id:
            connection.shop_id = str(shop_id)
        connection.last_synced_at = timezone.now()
        connection.last_error = ""
        connection.save(
            update_fields=(
                "shop_id",
                "last_synced_at",
                "last_error",
                "updated_at",
            )
        )
        return Response(
            ChannelListingSerializer(listing).data,
            status=status.HTTP_201_CREATED,
        )
