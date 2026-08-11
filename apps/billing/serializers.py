from rest_framework import serializers

from .models import Subscription


class SubscriptionSerializer(serializers.ModelSerializer):
    has_access = serializers.BooleanField(read_only=True)

    class Meta:
        model = Subscription
        fields = (
            "plan",
            "status",
            "has_access",
            "trial_ends_at",
            "current_period_ends_at",
            "cancel_at_period_end",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields
