import base64
import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode

import httpx
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .crypto import decrypt_secret, encrypt_secret
from .models import ChannelConnection, OAuthAttempt


ETSY_AUTHORIZE_URL = "https://www.etsy.com/oauth/connect"
ETSY_TOKEN_URL = "https://api.etsy.com/v3/public/oauth/token"
ETSY_API_BASE_URL = "https://api.etsy.com/v3/application"
ETSY_DEFAULT_SCOPES = (
    "shops_r",
    "listings_r",
    "listings_w",
    "transactions_r",
)


class EtsyConfigurationError(Exception):
    pass


class EtsyAPIError(Exception):
    pass


def _validate_configuration():
    if not settings.ETSY_API_KEY or not settings.ETSY_REDIRECT_URI:
        raise EtsyConfigurationError(
            "ETSY_API_KEY and ETSY_REDIRECT_URI must be configured."
        )


def _code_challenge(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def begin_oauth(*, tenant, user):
    _validate_configuration()
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    scopes = list(ETSY_DEFAULT_SCOPES)
    OAuthAttempt.objects.create(
        tenant=tenant,
        user=user,
        provider=ChannelConnection.Provider.ETSY,
        state_digest=hashlib.sha256(state.encode()).hexdigest(),
        encrypted_code_verifier=encrypt_secret(verifier),
        scopes=scopes,
        redirect_uri=settings.ETSY_REDIRECT_URI,
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.ETSY_API_KEY,
            "redirect_uri": settings.ETSY_REDIRECT_URI,
            "scope": " ".join(scopes),
            "state": state,
            "code_challenge": _code_challenge(verifier),
            "code_challenge_method": "S256",
        }
    )
    return f"{ETSY_AUTHORIZE_URL}?{query}"


@transaction.atomic
def exchange_oauth_code(*, state, code, client=None):
    state_digest = hashlib.sha256(state.encode()).hexdigest()
    try:
        attempt = OAuthAttempt.objects.select_for_update().get(
            state_digest=state_digest,
            provider=ChannelConnection.Provider.ETSY,
            used_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
    except OAuthAttempt.DoesNotExist as exc:
        raise EtsyAPIError("The OAuth state is invalid or expired.") from exc

    http_client = client or httpx.Client(timeout=20)
    response = http_client.post(
        ETSY_TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "client_id": settings.ETSY_API_KEY,
            "redirect_uri": attempt.redirect_uri,
            "code": code,
            "code_verifier": decrypt_secret(attempt.encrypted_code_verifier),
        },
    )
    if response.status_code >= 400:
        raise EtsyAPIError("Etsy rejected the OAuth token exchange.")
    token_data = response.json()
    access_token = token_data["access_token"]
    external_user_id = access_token.split(".", 1)[0]
    connection = ChannelConnection.objects.create(
        tenant=attempt.tenant,
        created_by=attempt.user,
        provider=ChannelConnection.Provider.ETSY,
        status=ChannelConnection.Status.CONNECTED,
        external_user_id=external_user_id,
        scopes=attempt.scopes,
        encrypted_access_token=encrypt_secret(access_token),
        encrypted_refresh_token=encrypt_secret(token_data["refresh_token"]),
        token_expires_at=timezone.now()
        + timedelta(seconds=token_data.get("expires_in", 3600)),
    )
    attempt.used_at = timezone.now()
    attempt.save(update_fields=("used_at",))
    return connection


class EtsyClient:
    def __init__(self, connection, client=None):
        self.connection = connection
        self.client = client or httpx.Client(timeout=20)

    def _api_key(self):
        if settings.ETSY_SHARED_SECRET:
            return f"{settings.ETSY_API_KEY}:{settings.ETSY_SHARED_SECRET}"
        return settings.ETSY_API_KEY

    def _access_token(self):
        if (
            self.connection.token_expires_at
            and self.connection.token_expires_at
            <= timezone.now() + timedelta(minutes=5)
        ):
            self._refresh_token()
        return decrypt_secret(self.connection.encrypted_access_token)

    def _refresh_token(self):
        response = self.client.post(
            ETSY_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "client_id": settings.ETSY_API_KEY,
                "refresh_token": decrypt_secret(
                    self.connection.encrypted_refresh_token
                ),
            },
        )
        if response.status_code >= 400:
            raise EtsyAPIError("Etsy token refresh failed.")
        data = response.json()
        self.connection.encrypted_access_token = encrypt_secret(
            data["access_token"]
        )
        self.connection.encrypted_refresh_token = encrypt_secret(
            data["refresh_token"]
        )
        self.connection.token_expires_at = timezone.now() + timedelta(
            seconds=data.get("expires_in", 3600)
        )
        self.connection.save(
            update_fields=(
                "encrypted_access_token",
                "encrypted_refresh_token",
                "token_expires_at",
                "updated_at",
            )
        )

    def create_draft_listing(self, *, shop_id, payload):
        response = self.client.post(
            f"{ETSY_API_BASE_URL}/shops/{shop_id}/listings",
            headers={
                "x-api-key": self._api_key(),
                "Authorization": f"Bearer {self._access_token()}",
            },
            data=payload,
        )
        if response.status_code >= 400:
            raise EtsyAPIError(
                f"Etsy draft listing creation failed ({response.status_code})."
            )
        return response.json()
