from django.conf import settings
from django.db import models

from apps.products.models import Product
from apps.tenants.models import Tenant


def default_monthly_credits():
    return settings.AI_DEFAULT_MONTHLY_CREDITS


class AICreditBalance(models.Model):
    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        related_name="ai_credit_balance",
    )
    monthly_limit = models.PositiveIntegerField(default=default_monthly_credits)
    used_credits = models.PositiveIntegerField(default=0)
    cycle_started_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI credit balance"
        verbose_name_plural = "AI credit balances"

    @property
    def remaining_credits(self):
        return max(self.monthly_limit - self.used_credits, 0)

    def __str__(self):
        return f"{self.tenant}: {self.remaining_credits} credits remaining"


class AIUsageEvent(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name="ai_usage_events",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ai_usage_events",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_usage_events",
    )
    operation = models.CharField(max_length=80)
    provider = models.CharField(max_length=40, default="anthropic")
    model = models.CharField(max_length=120, blank=True)
    credits = models.PositiveSmallIntegerField(default=1)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "created_at"])]

    def __str__(self):
        return f"{self.tenant} - {self.operation} - {self.status}"
