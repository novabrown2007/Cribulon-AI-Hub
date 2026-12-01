
from argon2 import PasswordHasher as Argon2PasswordHasher
from argon2.exceptions import (
    VerifyMismatchError,
    VerificationError,
    InvalidHashError
)


class PasswordHasher:
    """
    Secure password hashing and verification using Argon2id.
    """

    def __init__(self):
        self.hasher = Argon2PasswordHasher(
            time_cost=3,
            memory_cost=65536,
            parallelism=4,
            hash_len=32,
            salt_len=16
        )

    @staticmethod
    def validate_password(password):
        if not isinstance(password, str):
            return False

        if len(password) < 12:
            return False

        if len(password) > 1024:
            return False

        return True

    def hash_password(self, password):
        if not self.validate_password(password):
            raise ValueError(
                "Password must contain between 12 and 1024 characters."
            )

        return self.hasher.hash(password)

    def verify_password(self, password, password_hash):
        try:
            return self.hasher.verify(password_hash, password)
        except (
            VerifyMismatchError,
            VerificationError,
            InvalidHashError
        ):
            return False

    def needs_rehash(self, password_hash):
        return self.hasher.check_needs_rehash(password_hash)
