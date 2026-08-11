from django.urls import path

from .views import AIQuotaView, GenerateProductContentView


urlpatterns = [
    path("quota/", AIQuotaView.as_view(), name="ai-quota"),
    path(
        "generate-product-content/",
        GenerateProductContentView.as_view(),
        name="generate-product-content",
    ),
]
