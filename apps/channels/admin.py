from django.contrib import admin

from .models import ChannelConnection, ChannelListing, OAuthAttempt


@admin.register(ChannelConnection)
class ChannelConnectionAdmin(admin.ModelAdmin):
    list_display = (
        "provider",
        "tenant",
        "shop_name",
        "shop_id",
        "status",
        "last_synced_at",
    )
    list_filter = ("provider", "status")
    search_fields = ("tenant__name", "shop_name", "shop_id")
    readonly_fields = (
        "encrypted_access_token",
        "encrypted_refresh_token",
        "created_at",
        "updated_at",
    )


@admin.register(ChannelListing)
class ChannelListingAdmin(admin.ModelAdmin):
    list_display = (
        "product",
        "connection",
        "state",
        "sync_status",
        "last_synced_at",
    )
    list_filter = ("state", "sync_status", "connection__provider")
    search_fields = ("product__title", "external_listing_id")


@admin.register(OAuthAttempt)
class OAuthAttemptAdmin(admin.ModelAdmin):
    list_display = ("provider", "tenant", "user", "expires_at", "used_at")
    readonly_fields = (
        "state_digest",
        "encrypted_code_verifier",
        "created_at",
    )
