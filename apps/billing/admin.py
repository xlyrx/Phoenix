from django.contrib import admin

from .models import Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "tenant",
        "plan",
        "status",
        "trial_ends_at",
        "current_period_ends_at",
    )
    list_filter = ("plan", "status", "cancel_at_period_end")
    search_fields = ("tenant__name", "provider_customer_id")
    readonly_fields = ("created_at", "updated_at")
