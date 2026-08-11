from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tenants.models import Membership, Tenant
from .models import Subscription


User = get_user_model()


class BillingTests(APITestCase):
    def test_new_tenant_receives_fourteen_day_trial(self):
        user = User.objects.create_user(
            username="seller",
            email="seller@example.com",
            password="password-123",
        )
        tenant = Tenant.objects.create(name="Acme", owner=user)
        Membership.objects.create(
            tenant=tenant,
            user=user,
            role=Membership.Role.OWNER,
        )
        subscription = Subscription.objects.get(tenant=tenant)

        self.assertEqual(subscription.plan, Subscription.Plan.TRIAL)
        self.assertTrue(subscription.has_access)

        self.client.force_authenticate(user)
        response = self.client.get(
            reverse("current-subscription"),
            HTTP_X_TENANT_ID=str(tenant.uuid),
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["has_access"])
