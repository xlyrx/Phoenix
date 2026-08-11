from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import Product
from apps.tenants.models import Membership, Tenant
from .models import ChannelConnection, ChannelListing, OAuthAttempt


User = get_user_model()


class EtsyChannelTests(APITestCase):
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
        self.product = Product.objects.create(
            tenant=self.tenant,
            created_by=self.user,
            title="Ceramic Mug",
            description="Handmade mug",
            price="24.00",
            quantity=3,
            tags=["ceramic", "mug"],
        )
        self.client.force_authenticate(self.user)

    def headers(self):
        return {"HTTP_X_TENANT_ID": str(self.tenant.uuid)}

    @override_settings(
        ETSY_API_KEY="test-key",
        ETSY_REDIRECT_URI="https://phoenix.example/api/channels/etsy/callback/",
    )
    def test_oauth_start_creates_pkce_attempt(self):
        response = self.client.post(reverse("etsy-connect"), **self.headers())

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        query = parse_qs(urlparse(response.data["authorize_url"]).query)
        self.assertEqual(query["client_id"], ["test-key"])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertTrue(query["state"][0])
        self.assertEqual(OAuthAttempt.objects.count(), 1)

    @patch("apps.channels.views.EtsyClient")
    def test_creates_etsy_draft_and_listing_mapping(self, client_cls):
        connection = ChannelConnection.objects.create(
            tenant=self.tenant,
            created_by=self.user,
            provider=ChannelConnection.Provider.ETSY,
            status=ChannelConnection.Status.CONNECTED,
            shop_id="12345",
        )
        client_cls.return_value.create_draft_listing.return_value = {
            "listing_id": 98765,
            "state": "draft",
            "url": "https://etsy.example/listing/98765",
        }

        response = self.client.post(
            reverse("etsy-draft-listing"),
            {
                "connection_uuid": str(connection.uuid),
                "product_uuid": str(self.product.uuid),
                "taxonomy_id": 123,
                "who_made": "i_did",
                "when_made": "2020_2026",
            },
            format="json",
            **self.headers(),
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        listing = ChannelListing.objects.get()
        self.assertEqual(listing.external_listing_id, "98765")
        self.assertEqual(listing.product, self.product)
