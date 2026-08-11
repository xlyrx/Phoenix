from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Product
from apps.tenants.models import Membership, Tenant
from .models import AICreditBalance, AIUsageEvent


User = get_user_model()


class AIContentTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="password-123",
        )
        self.tenant = Tenant.objects.create(name="Acme", owner=self.user)
        Membership.objects.create(
            tenant=self.tenant,
            user=self.user,
            role=Membership.Role.OWNER,
        )
        self.product = Product.objects.create(
            tenant=self.tenant,
            created_by=self.user,
            title="Ceramic Mug",
            materials=["ceramic"],
        )
        self.client.force_authenticate(self.user)

    def headers(self):
        return {"HTTP_X_TENANT_ID": str(self.tenant.uuid)}

    @patch("apps.ai.views.AIContentGenerator")
    def test_generation_updates_product_and_consumes_credit(self, generator_cls):
        generator_cls.return_value.generate.return_value = {
            "content": {
                "title": "Handmade Ceramic Mug",
                "description": "A handmade ceramic mug.",
                "keywords": ["ceramic mug"],
                "tags": ["handmade"],
                "seo_title": "Handmade Ceramic Mug",
                "seo_description": "Shop a handmade ceramic mug.",
            },
            "model": "test-model",
            "input_tokens": 100,
            "output_tokens": 80,
        }

        response = self.client.post(
            reverse("generate-product-content"),
            {"product_uuid": str(self.product.uuid)},
            format="json",
            **self.headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.product.refresh_from_db()
        self.assertEqual(self.product.title, "Handmade Ceramic Mug")
        balance = AICreditBalance.objects.get(tenant=self.tenant)
        self.assertEqual(balance.used_credits, 1)
        event = AIUsageEvent.objects.get(tenant=self.tenant)
        self.assertEqual(event.status, AIUsageEvent.Status.SUCCEEDED)

    def test_missing_provider_key_refunds_credit(self):
        response = self.client.post(
            reverse("generate-product-content"),
            {"product_uuid": str(self.product.uuid)},
            format="json",
            **self.headers(),
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_503_SERVICE_UNAVAILABLE,
        )
        balance = AICreditBalance.objects.get(tenant=self.tenant)
        self.assertEqual(balance.used_credits, 0)
        event = AIUsageEvent.objects.get(tenant=self.tenant)
        self.assertEqual(event.status, AIUsageEvent.Status.FAILED)
