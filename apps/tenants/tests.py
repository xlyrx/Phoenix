from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Membership, Tenant


User = get_user_model()


class TenantPermissionTests(APITestCase):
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
        self.tenant = Tenant.objects.create(name="Acme", owner=self.owner)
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

    def test_viewer_cannot_change_tenant(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.patch(
            reverse("tenant-detail", kwargs={"uuid": self.tenant.uuid}),
            {"name": "Compromised"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.tenant.refresh_from_db()
        self.assertEqual(self.tenant.name, "Acme")

    def test_owner_can_change_tenant(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            reverse("tenant-detail", kwargs={"uuid": self.tenant.uuid}),
            {"name": "Acme Studio"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_generated_slugs_are_unique(self):
        second = Tenant.objects.create(name="Acme", owner=self.owner)
        self.assertEqual(self.tenant.slug, "acme")
        self.assertEqual(second.slug, "acme-2")
