from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tenants.models import Membership, Tenant
from .models import Feedback


User = get_user_model()


class FeedbackAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="seller",
            email="seller@example.com",
            password="password-123",
        )
        self.tenant = Tenant.objects.create(name="Acme", owner=self.user)
        Membership.objects.create(
            tenant=self.tenant,
            user=self.user,
            role=Membership.Role.OWNER,
        )
        self.client.force_authenticate(self.user)

    def test_authenticated_member_can_submit_feedback(self):
        response = self.client.post(
            reverse("feedback-list"),
            {
                "category": "ai_quality",
                "message": "The generated title is too long.",
                "rating": 3,
                "context": {"screen": "product-editor"},
            },
            format="json",
            HTTP_X_TENANT_ID=str(self.tenant.uuid),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        feedback = Feedback.objects.get()
        self.assertEqual(feedback.user, self.user)
        self.assertEqual(feedback.tenant, self.tenant)
