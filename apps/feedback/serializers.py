from rest_framework import serializers

from .models import Feedback


class FeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = Feedback
        fields = (
            "uuid",
            "category",
            "message",
            "rating",
            "context",
            "status",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("uuid", "status", "created_at", "updated_at")

    def validate_rating(self, value):
        if value is not None and not 1 <= value <= 5:
            raise serializers.ValidationError("Rating must be between 1 and 5.")
        return value

    def validate_context(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError("Context must be a JSON object.")
        return value
