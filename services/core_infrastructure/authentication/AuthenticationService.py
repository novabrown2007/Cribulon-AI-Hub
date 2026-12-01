
import uuid
from datetime import datetime, timedelta, timezone

from .AuthenticationExceptions import (
    AuthenticationAlreadyRegisteredError,
    AuthenticationNotRegisteredError,
    AuthenticationFailedError,
    AuthenticationAccountLockedError,
    AuthenticationIdentityError,
    AuthenticationSessionError,
    AuthenticationTokenError,
    AuthenticationPasswordError
)

from .security.PasswordHasher import PasswordHasher
from .security.SessionTokenProvider import SessionTokenProvider
from .storage.AuthenticationRepository import AuthenticationRepository


class AuthenticationService:
    """
    Universal password authentication and session management.

    Identity creation and permission checks belong to other services.
    """

    def __init__(
        self,
        database_manager,
        identity_service,
        session_lifetime_hours=24,
        max_failed_attempts=5,
        lockout_minutes=15,
        reset_token_lifetime_minutes=30
    ):
        if session_lifetime_hours <= 0:
            raise ValueError("Session lifetime must be positive.")

        if max_failed_attempts <= 0:
            raise ValueError("Maximum failed attempts must be positive.")

        if lockout_minutes <= 0:
            raise ValueError("Lockout duration must be positive.")

        if reset_token_lifetime_minutes <= 0:
            raise ValueError("Reset-token lifetime must be positive.")

        if not callable(getattr(identity_service, "get_identity", None)):
            raise AuthenticationIdentityError(
                "Identity service must provide get_identity(identity_id)."
            )

        self.repository = AuthenticationRepository(database_manager)
        self.identity_service = identity_service
        self.password_hasher = PasswordHasher()
        self.token_provider = SessionTokenProvider()

        self.session_lifetime = timedelta(hours=session_lifetime_hours)
        self.max_failed_attempts = max_failed_attempts
        self.lockout_duration = timedelta(minutes=lockout_minutes)
        self.reset_token_lifetime = timedelta(
            minutes=reset_token_lifetime_minutes
        )

    @staticmethod
    def _now():
        return datetime.now(timezone.utc)

    @staticmethod
    def _timestamp(value):
        return value.isoformat()

    @staticmethod
    def _read(record, field):
        if record is None:
            return None

        try:
            return record[field]
        except (KeyError, IndexError, TypeError):
            return getattr(record, field, None)

    def _validate_identity(self, identity_id):
        try:
            identity = self.identity_service.get_identity(identity_id)
        except Exception as exc:
            raise AuthenticationIdentityError(
                "Unable to retrieve the requested identity."
            ) from exc

        if identity is None:
            raise AuthenticationIdentityError(
                "The requested identity does not exist."
            )

        if not self._read(identity, "is_active"):
            raise AuthenticationIdentityError(
                "The requested identity is inactive."
            )

        return identity

    def _get_credentials(self, identity_id):
        credentials = self.repository.get_credentials(identity_id)

        if credentials is None:
            raise AuthenticationNotRegisteredError(
                "This identity has no registered password."
            )

        return credentials

    @staticmethod
    def _parse_timestamp(value):
        if not value:
            return None

        parsed = datetime.fromisoformat(value)

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed

    def register_password(self, identity_id, password):
        self._validate_identity(identity_id)

        if not self.password_hasher.validate_password(password):
            raise AuthenticationPasswordError(
                "Password must contain between 12 and 1024 characters."
            )

        if self.repository.get_credentials(identity_id) is not None:
            raise AuthenticationAlreadyRegisteredError(
                "This identity already has a registered password."
            )

        password_hash = self.password_hasher.hash_password(password)
        timestamp = self._timestamp(self._now())

        self.repository.create_credentials(
            identity_id,
            password_hash,
            timestamp
        )

        return True

    def authenticate(self, identity_id, password):
        self._validate_identity(identity_id)

        credentials = self._get_credentials(identity_id)
        now = self._now()

        locked_until = self._parse_timestamp(
            self._read(credentials, "locked_until")
        )

        if locked_until and locked_until > now:
            raise AuthenticationAccountLockedError(
                "Too many failed attempts. Try again later."
            )

        if locked_until and locked_until <= now:
            self.repository.reset_failed_attempts(
                identity_id,
                self._timestamp(now)
            )

            failed_attempts = 0
        else:
            failed_attempts = self._read(
                credentials,
                "failed_attempts"
            ) or 0

        password_hash = self._read(credentials, "password_hash")

        if not self.password_hasher.verify_password(
            password,
            password_hash
        ):
            failed_attempts += 1

            new_locked_until = None

            if failed_attempts >= self.max_failed_attempts:
                new_locked_until = self._timestamp(
                    now + self.lockout_duration
                )

            self.repository.record_failed_attempt(
                identity_id,
                failed_attempts,
                new_locked_until,
                self._timestamp(now)
            )

            if new_locked_until:
                raise AuthenticationAccountLockedError(
                    "Too many failed attempts. Account temporarily locked."
                )

            raise AuthenticationFailedError(
                "Invalid identity or password."
            )

        self.repository.reset_failed_attempts(
            identity_id,
            self._timestamp(now)
        )

        if self.password_hasher.needs_rehash(password_hash):
            self.repository.update_password(
                identity_id,
                self.password_hasher.hash_password(password),
                self._timestamp(now)
            )

        session_id = str(uuid.uuid4())
        session_token = self.token_provider.generate_token()
        token_hash = self.token_provider.hash_token(session_token)

        expires_at = now + self.session_lifetime

        self.repository.create_session(
            session_id,
            identity_id,
            token_hash,
            self._timestamp(now),
            self._timestamp(expires_at)
        )

        return {
            "session_id": session_id,
            "session_token": session_token,
            "identity_id": identity_id,
            "created_at": self._timestamp(now),
            "expires_at": self._timestamp(expires_at)
        }

    def validate_session(self, session_token):
        if not isinstance(session_token, str) or not session_token:
            raise AuthenticationSessionError(
                "A valid session token is required."
            )

        token_hash = self.token_provider.hash_token(session_token)

        session = self.repository.get_session_by_token_hash(token_hash)

        if session is None:
            raise AuthenticationSessionError(
                "Session does not exist."
            )

        if self._read(session, "revoked_at") is not None:
            raise AuthenticationSessionError(
                "Session has been revoked."
            )

        now = self._now()
        expires_at = self._parse_timestamp(
            self._read(session, "expires_at")
        )

        if expires_at is None or expires_at <= now:
            raise AuthenticationSessionError(
                "Session has expired."
            )

        identity_id = self._read(session, "identity_id")
        self._validate_identity(identity_id)

        self.repository.update_session_activity(
            self._read(session, "session_id"),
            self._timestamp(now)
        )

        return {
            "session_id": self._read(session, "session_id"),
            "identity_id": identity_id,
            "created_at": self._read(session, "created_at"),
            "expires_at": self._read(session, "expires_at"),
            "last_activity_at": self._timestamp(now)
        }

    def logout(self, session_token):
        if not isinstance(session_token, str) or not session_token:
            raise AuthenticationSessionError(
                "A valid session token is required."
            )

        token_hash = self.token_provider.hash_token(session_token)
        session = self.repository.get_session_by_token_hash(token_hash)

        if session is None:
            raise AuthenticationSessionError(
                "Session does not exist."
            )

        self.repository.revoke_session(
            self._read(session, "session_id"),
            self._timestamp(self._now())
        )

        return True

    def revoke_all_sessions(self, identity_id):
        self._validate_identity(identity_id)

        self.repository.revoke_all_sessions(
            identity_id,
            self._timestamp(self._now())
        )

        return True

    def list_sessions(self, identity_id):
        self._validate_identity(identity_id)

        return [
            dict(row)
            for row in self.repository.list_sessions(identity_id)
        ]

    def change_password(self, identity_id, current_password, new_password):
        self._validate_identity(identity_id)

        credentials = self._get_credentials(identity_id)
        password_hash = self._read(credentials, "password_hash")

        if not self.password_hasher.verify_password(
            current_password,
            password_hash
        ):
            raise AuthenticationFailedError(
                "Current password is incorrect."
            )

        if not self.password_hasher.validate_password(new_password):
            raise AuthenticationPasswordError(
                "Password must contain between 12 and 1024 characters."
            )

        if current_password == new_password:
            raise AuthenticationPasswordError(
                "New password must differ from the current password."
            )

        now = self._timestamp(self._now())

        self.repository.update_password(
            identity_id,
            self.password_hasher.hash_password(new_password),
            now
        )

        self.repository.invalidate_password_resets(identity_id, now)
        self.repository.revoke_all_sessions(identity_id, now)

        return True

    def create_password_reset_token(self, identity_id):
        self._validate_identity(identity_id)
        self._get_credentials(identity_id)

        now = self._now()
        reset_id = str(uuid.uuid4())
        token = self.token_provider.generate_token()
        token_hash = self.token_provider.hash_token(token)

        self.repository.invalidate_password_resets(
            identity_id,
            self._timestamp(now)
        )

        self.repository.create_password_reset(
            reset_id,
            identity_id,
            token_hash,
            self._timestamp(now),
            self._timestamp(now + self.reset_token_lifetime)
        )

        # The caller is responsible for securely delivering this token.
        return token

    def reset_password(self, reset_token, new_password):
        if not self.password_hasher.validate_password(new_password):
            raise AuthenticationPasswordError(
                "Password must contain between 12 and 1024 characters."
            )

        if not isinstance(reset_token, str) or not reset_token:
            raise AuthenticationTokenError(
                "A valid reset token is required."
            )

        token_hash = self.token_provider.hash_token(reset_token)
        reset_record = self.repository.get_password_reset(token_hash)

        if reset_record is None:
            raise AuthenticationTokenError(
                "Reset token is invalid."
            )

        if self._read(reset_record, "used_at") is not None:
            raise AuthenticationTokenError(
                "Reset token has already been used."
            )

        now = self._now()
        expires_at = self._parse_timestamp(
            self._read(reset_record, "expires_at")
        )

        if expires_at is None or expires_at <= now:
            raise AuthenticationTokenError(
                "Reset token has expired."
            )

        identity_id = self._read(reset_record, "identity_id")
        self._validate_identity(identity_id)

        timestamp = self._timestamp(now)

        self.repository.update_password(
            identity_id,
            self.password_hasher.hash_password(new_password),
            timestamp
        )

        self.repository.mark_password_reset_used(
            self._read(reset_record, "reset_id"),
            timestamp
        )

        self.repository.invalidate_password_resets(
            identity_id,
            timestamp
        )

        self.repository.revoke_all_sessions(identity_id, timestamp)

        return True

    def is_registered(self, identity_id):
        return self.repository.get_credentials(identity_id) is not None
