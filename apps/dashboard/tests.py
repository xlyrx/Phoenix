from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Product
from apps.billing.models import Subscription
from apps.tenants.models import Membership, Tenant


User = get_user_model()


class DashboardTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="password-123",
            first_name="Ada",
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
            title="Ceramic Mug",
            sku="MUG-1",
            price="24.90",
        )
        self.other_product = Product.objects.create(
            tenant=self.other_tenant,
            created_by=self.other_owner,
            title="Private Product",
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        self.assertIn(reverse("dashboard:login"), response.url)

    def test_dashboard_renders_tenant_data(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Good to see you, Ada")
        self.assertContains(response, "Ceramic Mug")
        self.assertNotContains(response, "Private Product")

    def test_owner_can_create_product_from_dashboard(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("dashboard:product-create"),
            {
                "title": "Wool Scarf",
                "status": Product.Status.DRAFT,
                "sku": "SCARF-1",
                "category": "Accessories",
                "description": "A soft wool scarf.",
                "price": "39.00",
                "currency": "usd",
                "quantity": 5,
                "brand": "",
                "primary_color": "Grey",
                "secondary_color": "",
                "size": "One size",
                "materials_input": "wool, cotton",
                "tags_input": "scarf, winter gift",
                "keywords_input": "wool scarf, handmade scarf",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_302_FOUND)
        product = Product.objects.get(sku="SCARF-1")
        self.assertEqual(product.tenant, self.tenant)
        self.assertEqual(product.materials, ["wool", "cotton"])
        self.assertEqual(product.currency, "USD")

    def test_viewer_cannot_open_product_create_page(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("dashboard:product-create"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_product_edit_is_tenant_scoped(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse(
                "dashboard:product-edit",
                kwargs={"uuid": self.other_product.uuid},
            )
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class SignupTests(APITestCase):
    def test_signup_creates_user_workspace_membership_and_trial(self):
        response = self.client.post(
            reverse("dashboard:signup"),
            {
                "first_name": "Mina",
                "shop_name": "Mina Studio",
                "email": "Mina@Example.com",
                "password1": "Strong-start-2026!",
                "password2": "Strong-start-2026!",
            },
        )

        self.assertRedirects(response, reverse("dashboard:home"))
        user = User.objects.get(email="mina@example.com")
        tenant = Tenant.objects.get(owner=user)
        membership = Membership.objects.get(user=user, tenant=tenant)
        self.assertEqual(tenant.name, "Mina Studio")
        self.assertEqual(membership.role, Membership.Role.OWNER)
        self.assertTrue(Subscription.objects.filter(tenant=tenant).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    def test_signup_rejects_duplicate_email(self):
        User.objects.create_user(
            username="existing",
            email="seller@example.com",
            password="password-123",
        )
        response = self.client.post(
            reverse("dashboard:signup"),
            {
                "first_name": "Second",
                "shop_name": "Second Shop",
                "email": "SELLER@example.com",
                "password1": "Strong-start-2026!",
                "password2": "Strong-start-2026!",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "already exists")
        self.assertEqual(Tenant.objects.count(), 0)

    def test_registered_user_can_sign_in_with_email(self):
        user = User.objects.create_user(
            username="generated-seller-name",
            email="seller@example.com",
            password="Strong-start-2026!",
        )

        response = self.client.post(
            reverse("dashboard:login"),
            {
                "username": "SELLER@example.com",
                "password": "Strong-start-2026!",
            },
        )

        self.assertRedirects(response, reverse("dashboard:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)
