from django.contrib import admin

from .models import Feedback


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = (
        "category",
        "tenant",
        "user",
        "rating",
        "status",
        "created_at",
    )
    list_filter = ("category", "status", "rating", "created_at")
    search_fields = ("message", "tenant__name", "user__username")
    readonly_fields = ("uuid", "tenant", "user", "created_at", "updated_at")
