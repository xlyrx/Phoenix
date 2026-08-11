from django.contrib import admin

from .models import Membership, Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "is_active",
        "created_at",
    )

    list_filter = (
        "is_active",
        "created_at",
    )

    search_fields = (
        "name",
        "slug",
        "owner__username",
        "owner__email",
    )

    prepopulated_fields = {
        "slug": ("name",),
    }


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "tenant",
        "role",
        "is_active",
        "created_at",
    )

    list_filter = (
        "role",
        "is_active",
        "created_at",
    )

    search_fields = (
        "user__username",
        "user__email",
        "tenant__name",
        "tenant__slug",
    )

    raw_id_fields = (
        "user",
        "tenant",
    )
