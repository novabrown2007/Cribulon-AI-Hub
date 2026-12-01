
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from ..IdentityExceptions import (
    CredentialEncryptionError,
    CredentialIntegrityError
)


class EncryptionProvider:
    """
    Authenticated AES-256-GCM encryption provider.
    """

    NONCE_LENGTH = 12

    def __init__(self, key_provider):
        self.key_provider = key_provider

    def encrypt(self, plaintext):
        if not isinstance(plaintext, bytes):
            raise CredentialEncryptionError(
                "Plaintext must be bytes."
            )

        try:
            key = self.key_provider.get_key()
            nonce = secrets.token_bytes(self.NONCE_LENGTH)

            encrypted = AESGCM(key).encrypt(
                nonce,
                plaintext,
                None
            )

            return nonce, encrypted

        except CredentialEncryptionError:
            raise

        except Exception as exc:
            raise CredentialEncryptionError(
                "Credential encryption failed."
            ) from exc

    def decrypt(self, nonce, ciphertext):
        try:
            key = self.key_provider.get_key()

            return AESGCM(key).decrypt(
                nonce,
                ciphertext,
                None
            )

        except Exception as exc:
            raise CredentialIntegrityError(
                "Credential decryption or integrity verification failed."
            ) from exc
