from datetime import timedelta

from django.db import models
from django.utils import timezone

from apps.tenants.models import Tenant


def default_trial_end():
    return timezone.now() + timedelta(days=14)


class Subscription(models.Model):
    class Plan(models.TextChoices):
        TRIAL = "trial", "Trial"
        STARTER = "starter", "Starter"
        PROFESSIONAL = "professional", "Professional"
        BUSINESS = "business", "Business"

    class Status(models.TextChoices):
        TRIALING = "trialing", "Trialing"
        ACTIVE = "active", "Active"
        PAST_DUE = "past_due", "Past due"
        CANCELED = "canceled", "Canceled"

    tenant = models.OneToOneField(
        Tenant,
        on_delete=models.CASCADE,
        related_name="subscription",
    )
    plan = models.CharField(
        max_length=30,
        choices=Plan.choices,
        default=Plan.TRIAL,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TRIALING,
    )
    trial_ends_at = models.DateTimeField(default=default_trial_end)
    current_period_ends_at = models.DateTimeField(null=True, blank=True)
    provider = models.CharField(max_length=30, blank=True)
    provider_customer_id = models.CharField(max_length=255, blank=True)
    provider_subscription_id = models.CharField(max_length=255, blank=True)
    cancel_at_period_end = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["tenant__name"]

    @property
    def has_access(self):
        if self.status == self.Status.ACTIVE:
            return True
        return (
            self.status == self.Status.TRIALING
            and self.trial_ends_at > timezone.now()
        )

    def __str__(self):
        return f"{self.tenant} - {self.plan} ({self.status})"
