
import os
import base64
import secrets
from pathlib import Path

from dotenv import load_dotenv

from ..IdentityExceptions import KeyProviderError


# Load the project's root .env file.
PROJECT_ROOT = Path(__file__).resolve().parents[4]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)


class KeyProvider:
    """
    Loads and validates encryption keys from environment variables.
    """

    def __init__(self, environment_variable="CRIBULON_CREDENTIALS_KEY"):
        if not isinstance(environment_variable, str) or not environment_variable.strip():
            raise KeyProviderError(
                "Environment variable name must be a non-empty string."
            )

        self.environment_variable = environment_variable

    @staticmethod
    def generate_key():
        """Generate a cryptographically secure 256-bit encryption key."""
        key = secrets.token_bytes(32)
        return base64.b64encode(key).decode("utf-8")

    def get_key(self):
        """Retrieve and validate the configured encryption key."""
        encoded_key = os.getenv(self.environment_variable)

        if not encoded_key:
            raise KeyProviderError(
                f"Encryption key environment variable "
                f"'{self.environment_variable}' is not set."
            )

        try:
            key = base64.b64decode(encoded_key, validate=True)
        except Exception as exc:
            raise KeyProviderError(
                "Encryption key is not valid Base64."
            ) from exc

        if len(key) != 32:
            raise KeyProviderError(
                "Encryption key must be exactly 32 bytes."
            )

        return key
