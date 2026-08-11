from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tenants.models import Membership, Tenant
from .models import Product


User = get_user_model()


class ProductAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="password-123",
        )
        self.viewer = User.objects.create_user(
            username="viewer",
            email="viewer@example.com",
            password="password-123",
        )
        self.other_owner = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="password-123",
        )
        self.tenant = Tenant.objects.create(name="Acme", owner=self.owner)
        self.other_tenant = Tenant.objects.create(
            name="Other", owner=self.other_owner
        )
        Membership.objects.create(
            tenant=self.tenant,
            user=self.owner,
            role=Membership.Role.OWNER,
        )
        Membership.objects.create(
            tenant=self.tenant,
            user=self.viewer,
            role=Membership.Role.VIEWER,
        )
        Membership.objects.create(
            tenant=self.other_tenant,
            user=self.other_owner,
            role=Membership.Role.OWNER,
        )
        self.product = Product.objects.create(
            tenant=self.tenant,
            created_by=self.owner,
            title="Handmade Bowl",
            sku="BOWL-1",
        )
        Product.objects.create(
            tenant=self.other_tenant,
            created_by=self.other_owner,
            title="Private Product",
        )

    def headers(self, tenant=None):
        return {"HTTP_X_TENANT_ID": str((tenant or self.tenant).uuid)}

    def test_list_is_tenant_scoped(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("product-list"), **self.headers())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Handmade Bowl")

    def test_viewer_cannot_create_product(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            reverse("product-list"),
            {"title": "Forbidden Product"},
            format="json",
            **self.headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_create_product(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("product-list"),
            {
                "title": "New Product",
                "materials": ["wood"],
                "currency": "usd",
            },
            format="json",
            **self.headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Product.objects.get(uuid=response.data["uuid"])
        self.assertEqual(created.tenant, self.tenant)
        self.assertEqual(created.created_by, self.owner)
        self.assertEqual(created.currency, "USD")

    def test_cannot_attach_image_to_another_tenant_product(self):
        other_product = Product.objects.get(title="Private Product")
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("product-image-list"),
            {
                "product": str(other_product.uuid),
                "url": "https://example.com/image.jpg",
            },
            format="json",
            **self.headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
