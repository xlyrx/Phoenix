from rest_framework import serializers

from .models import Membership, Tenant


class TenantSerializer(serializers.ModelSerializer):
    slug = serializers.SlugField(required=False, allow_blank=True)
    owner_username = serializers.CharField(
        source="owner.username",
        read_only=True,
    )

    class Meta:
        model = Tenant
        fields = (
            "uuid",
            "name",
            "slug",
            "owner",
            "owner_username",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "uuid",
            "owner",
            "owner_username",
            "created_at",
            "updated_at",
        )


class MembershipSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(
        source="tenant.name",
        read_only=True,
    )
    user_username = serializers.CharField(
        source="user.username",
        read_only=True,
    )

    class Meta:
        model = Membership
        fields = (
            "id",
            "tenant",
            "tenant_name",
            "user",
            "user_username",
            "role",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "tenant_name",
            "user_username",
            "created_at",
            "updated_at",
        )


class TenantContextSerializer(serializers.Serializer):
    tenant = TenantSerializer(read_only=True)
    membership = MembershipSerializer(read_only=True)
    role = serializers.CharField(read_only=True)
