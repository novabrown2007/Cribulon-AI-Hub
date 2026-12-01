
import hashlib
import secrets


class SessionTokenProvider:
    """
    Generates cryptographically secure tokens and hashes them
    before they are stored in the database.
    """

    @staticmethod
    def generate_token():
        return secrets.token_urlsafe(48)

    @staticmethod
    def hash_token(token):
        if not isinstance(token, str) or not token:
            raise ValueError("Token must be a non-empty string.")

        return hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()
