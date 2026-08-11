from rest_framework import serializers


class GenerateProductContentSerializer(serializers.Serializer):
    product_uuid = serializers.UUIDField()
    language = serializers.CharField(max_length=40, default="English")
    tone = serializers.ChoiceField(
        choices=("professional", "friendly", "minimal", "luxury"),
        default="professional",
    )
