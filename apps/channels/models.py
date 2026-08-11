import uuid

from django.conf import settings
from django.db import models

from apps.products.models import Product
from apps.tenants.models import Tenant


class ChannelConnection(models.Model):
    class Provider(models.TextChoices):
        ETSY = "etsy", "Etsy"
        AMAZON = "amazon", "Amazon"
        EBAY = "ebay", "eBay"
        TRENDYOL = "trendyol", "Trendyol"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONNECTED = "connected", "Connected"
        ERROR = "error", "Error"
        DISCONNECTED = "disconnected", "Disconnected"

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="channel_connections",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="channel_connections",
    )
    provider = models.CharField(max_length=30, choices=Provider.choices)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    external_user_id = models.CharField(max_length=120, blank=True)
    shop_id = models.CharField(max_length=120, blank=True)
    shop_name = models.CharField(max_length=255, blank=True)
    scopes = models.JSONField(default=list, blank=True)
    encrypted_access_token = models.TextField(blank=True)
    encrypted_refresh_token = models.TextField(blank=True)
    token_expires_at = models.DateTimeField(null=True, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["provider", "shop_name", "created_at"]
        indexes = [models.Index(fields=["tenant", "provider", "status"])]

    def __str__(self):
        return self.shop_name or f"{self.tenant} {self.provider}"


class OAuthAttempt(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    provider = models.CharField(max_length=30, choices=ChannelConnection.Provider.choices)
    state_digest = models.CharField(max_length=64, unique=True)
    encrypted_code_verifier = models.TextField()
    scopes = models.JSONField(default=list)
    redirect_uri = models.URLField(max_length=1000)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ChannelListing(models.Model):
    class SyncStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SYNCED = "synced", "Synced"
        ERROR = "error", "Error"

    id = models.BigAutoField(primary_key=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    connection = models.ForeignKey(
        ChannelConnection,
        on_delete=models.CASCADE,
        related_name="listings",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="channel_listings",
    )
    external_listing_id = models.CharField(max_length=120)
    external_url = models.URLField(max_length=1000, blank=True)
    state = models.CharField(max_length=30, default="draft")
    sync_status = models.CharField(
        max_length=20,
        choices=SyncStatus.choices,
        default=SyncStatus.PENDING,
    )
    last_error = models.TextField(blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["connection", "product"],
                name="one_listing_per_connection_product",
            ),
        ]

    def __str__(self):
        return f"{self.connection.provider}: {self.product.title}"
