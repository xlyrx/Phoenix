from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase


User = get_user_model()


class RegistrationTests(APITestCase):
    def test_registers_user_and_hashes_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "phoenix-seller",
                "email": "Seller@Example.com",
                "password": "a-secure-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username="phoenix-seller")
        self.assertEqual(user.email, "seller@example.com")
        self.assertTrue(user.check_password("a-secure-password"))

    def test_rejects_case_insensitive_duplicate_email(self):
        User.objects.create_user(
            username="first",
            email="seller@example.com",
            password="a-secure-password",
        )

        response = self.client.post(
            reverse("register"),
            {
                "username": "second",
                "email": "SELLER@example.com",
                "password": "a-secure-password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rejects_common_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "weak-user",
                "email": "weak@example.com",
                "password": "password",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
