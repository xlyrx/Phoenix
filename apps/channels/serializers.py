from rest_framework import serializers

from .models import ChannelConnection, ChannelListing


class ChannelConnectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChannelConnection
        fields = (
            "uuid",
            "provider",
            "status",
            "external_user_id",
            "shop_id",
            "shop_name",
            "scopes",
            "token_expires_at",
            "last_synced_at",
            "last_error",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class ChannelListingSerializer(serializers.ModelSerializer):
    product_uuid = serializers.UUIDField(source="product.uuid", read_only=True)

    class Meta:
        model = ChannelListing
        fields = (
            "uuid",
            "product_uuid",
            "external_listing_id",
            "external_url",
            "state",
            "sync_status",
            "last_error",
            "last_synced_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields


class EtsyDraftListingSerializer(serializers.Serializer):
    connection_uuid = serializers.UUIDField()
    product_uuid = serializers.UUIDField()
    shop_id = serializers.IntegerField(min_value=1, required=False)
    taxonomy_id = serializers.IntegerField(min_value=1)
    who_made = serializers.ChoiceField(
        choices=("i_did", "collective", "someone_else")
    )
    when_made = serializers.CharField(max_length=40)
    is_supply = serializers.BooleanField(default=False)
    shipping_profile_id = serializers.IntegerField(min_value=1, required=False)
