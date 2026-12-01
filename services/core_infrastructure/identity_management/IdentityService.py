
import uuid

from datetime import datetime, timezone

from .storage.IdentityRepository import IdentityRepository
from .IdentityExceptions import (
    IdentityCreationError,
    IdentityNotFoundError,
    IdentityUpdateError,
    IdentityDeletionError,
    IdentityValidationError,
    IdentityConfigurationError
)


class IdentityService:
    """
    Universal identity management service.

    Authentication and authorization are deliberately
    outside this service's responsibilities.
    """

    def __init__(
        self,
        database_manager,
        credential_store=None
    ):
        if database_manager is None:
            raise IdentityConfigurationError(
                "Database manager is required."
            )

        self.repository = IdentityRepository(
            database_manager
        )

        self.credential_store = credential_store

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_text(value, field_name, max_length=200):
        if not isinstance(value, str) or not value.strip():
            raise IdentityValidationError(
                f"{field_name} must be a non-empty string."
            )

        value = value.strip()

        if len(value) > max_length:
            raise IdentityValidationError(
                f"{field_name} exceeds the maximum length."
            )

        return value

    @staticmethod
    def _validate_metadata(metadata):
        if metadata is None:
            return {}

        if not isinstance(metadata, dict):
            raise IdentityValidationError(
                "Metadata must be a dictionary."
            )

        return metadata

    @staticmethod
    def validate_identity_id(identity_id):
        try:
            parsed = uuid.UUID(identity_id)

            if parsed.version != 4:
                raise ValueError

            if str(parsed) != identity_id:
                raise ValueError

            return identity_id

        except (ValueError, TypeError, AttributeError):
            raise IdentityValidationError(
                "Identity ID must be a valid canonical UUID4."
            )

    def create_identity(
        self,
        display_name,
        identity_type="user",
        metadata=None
    ):
        display_name = self._validate_text(
            display_name,
            "Display name"
        )

        identity_type = self._validate_text(
            identity_type,
            "Identity type",
            100
        )

        metadata = self._validate_metadata(metadata)

        identity_id = str(uuid.uuid4())
        timestamp = self._now()

        identity = {
            "identity_id": identity_id,
            "display_name": display_name,
            "identity_type": identity_type,
            "created_at": timestamp,
            "updated_at": timestamp,
            "is_active": True,
            "metadata": metadata
        }

        try:
            return self.repository.create(identity)

        except Exception as exc:
            raise IdentityCreationError(
                "Could not create identity."
            ) from exc

    def get_identity(self, identity_id):
        identity_id = self.validate_identity_id(
            identity_id
        )

        return self.repository.get(identity_id)

    def update_identity(
        self,
        identity_id,
        display_name=None,
        identity_type=None,
        metadata=None
    ):
        identity_id = self.validate_identity_id(
            identity_id
        )

        updates = {}

        if display_name is not None:
            updates["display_name"] = self._validate_text(
                display_name,
                "Display name"
            )

        if identity_type is not None:
            updates["identity_type"] = self._validate_text(
                identity_type,
                "Identity type",
                100
            )

        if metadata is not None:
            updates["metadata"] = self._validate_metadata(
                metadata
            )

        if not updates:
            raise IdentityValidationError(
                "At least one field must be supplied."
            )

        try:
            return self.repository.update(
                identity_id,
                updates
            )

        except IdentityNotFoundError:
            raise

        except Exception as exc:
            raise IdentityUpdateError(
                "Could not update identity."
            ) from exc

    def deactivate_identity(self, identity_id):
        identity_id = self.validate_identity_id(
            identity_id
        )

        try:
            return self.repository.update(
                identity_id,
                {"is_active": False}
            )

        except IdentityNotFoundError:
            raise

        except Exception as exc:
            raise IdentityUpdateError(
                "Could not deactivate identity."
            ) from exc

    def reactivate_identity(self, identity_id):
        identity_id = self.validate_identity_id(
            identity_id
        )

        try:
            return self.repository.update(
                identity_id,
                {"is_active": True}
            )

        except IdentityNotFoundError:
            raise

        except Exception as exc:
            raise IdentityUpdateError(
                "Could not reactivate identity."
            ) from exc

    def delete_identity(self, identity_id):
        """
        Permanently delete an identity and its associated
        credentials, if a credential store is configured.
        """

        identity_id = self.validate_identity_id(
            identity_id
        )

        try:
            self.repository.get(identity_id)

            if self.credential_store is not None:
                self.credential_store.delete_identity_credentials(
                    identity_id
                )

            self.repository.delete(identity_id)

            return True

        except IdentityNotFoundError:
            raise

        except Exception as exc:
            raise IdentityDeletionError(
                "Could not delete identity."
            ) from exc

    def identity_exists(self, identity_id):
        identity_id = self.validate_identity_id(
            identity_id
        )

        return self.repository.exists(identity_id)

    def list_identities(self, include_inactive=True):
        return self.repository.list_all(
            include_inactive=include_inactive
        )

    def get_credential_store(self):
        """
        Return the credential store interface for authorized
        higher-level modules such as the future Password Manager.
        """

        if self.credential_store is None:
            raise IdentityConfigurationError(
                "Credential store is not configured."
            )

        return self.credential_store
