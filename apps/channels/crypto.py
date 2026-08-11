import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class CredentialDecryptionError(Exception):
    pass


def _fernet():
    configured_key = settings.CHANNEL_CREDENTIAL_ENCRYPTION_KEY
    if configured_key:
        key = configured_key.encode()
    else:
        key = base64.urlsafe_b64encode(
            hashlib.sha256(settings.SECRET_KEY.encode()).digest()
        )
    return Fernet(key)


def encrypt_secret(value):
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value):
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise CredentialDecryptionError(
            "Stored channel credentials could not be decrypted."
        ) from exc
