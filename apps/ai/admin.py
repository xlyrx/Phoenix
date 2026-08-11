from django.contrib import admin

from .models import AICreditBalance, AIUsageEvent


@admin.register(AICreditBalance)
class AICreditBalanceAdmin(admin.ModelAdmin):
    list_display = ("tenant", "monthly_limit", "used_credits", "updated_at")
    search_fields = ("tenant__name",)


@admin.register(AIUsageEvent)
class AIUsageEventAdmin(admin.ModelAdmin):
    list_display = (
        "tenant",
        "operation",
        "model",
        "status",
        "credits",
        "created_at",
    )
    list_filter = ("status", "operation", "provider")
    search_fields = ("tenant__name", "user__username", "product__title")
    readonly_fields = ("created_at",)
