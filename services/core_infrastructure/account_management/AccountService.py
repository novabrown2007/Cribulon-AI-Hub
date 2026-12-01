import json
from datetime import datetime, timezone

from .storage.AccountRepository import AccountRepository
from .lifecycle.AccountLifecycleManager import AccountLifecycleManager

from .AccountExceptions import (
    AccountCreationError,
    AccountNotFoundError,
    AccountUpdateError,
    AccountValidationError,
    AccountIdentityError,
    AccountConfigurationError,
    DuplicateAccountError
)


class AccountService:
    """Public business-logic service for account management."""

    def __init__(self, database_manager, identity_service):
        if database_manager is None:
            raise AccountConfigurationError(
                "A DatabaseManager instance is required."
            )

        if identity_service is None:
            raise AccountConfigurationError(
                "An IdentityService instance is required."
            )

        self.database_manager = database_manager
        self.identity_service = identity_service

        self.repository = AccountRepository(database_manager)

        self.lifecycle_manager = AccountLifecycleManager(
            self.repository
        )

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _read(record, field):
        if record is None:
            return None

        try:
            return record[field]
        except (KeyError, IndexError, TypeError):
            return getattr(record, field, None)

    @staticmethod
    def _validate_non_empty_string(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise AccountValidationError(
                f"{field_name} must be a non-empty string."
            )

        return value.strip()

    @staticmethod
    def _validate_metadata(metadata):
        if metadata is None:
            return {}

        if not isinstance(metadata, dict):
            raise AccountValidationError(
                "Account metadata must be a dictionary."
            )

        try:
            json.dumps(metadata)
        except (TypeError, ValueError) as exc:
            raise AccountValidationError(
                "Account metadata must contain JSON-serializable values."
            ) from exc

        return metadata

    def _validate_identity(self, identity_id):
        identity_id = self._validate_non_empty_string(
            identity_id,
            "Identity ID"
        )

        try:
            identity = self.identity_service.get_identity(identity_id)
        except Exception as exc:
            raise AccountIdentityError(
                f"Could not retrieve identity '{identity_id}'."
            ) from exc

        if identity is None:
            raise AccountIdentityError(
                f"Identity '{identity_id}' does not exist."
            )

        if not self._read(identity, "is_active"):
            raise AccountIdentityError(
                f"Identity '{identity_id}' is inactive."
            )

        return identity

    def create_account(
        self,
        identity_id,
        account_type="personal",
        metadata=None
    ):
        identity_id = self._validate_non_empty_string(
            identity_id,
            "Identity ID"
        )

        account_type = self._validate_non_empty_string(
            account_type,
            "Account type"
        )

        metadata = self._validate_metadata(metadata)

        self._validate_identity(identity_id)

        if self.repository.identity_has_account(identity_id):
            raise DuplicateAccountError(
                "This identity already has an account."
            )

        try:
            return self.repository.create(
                identity_id=identity_id,
                account_type=account_type,
                created_at=self._now(),
                metadata=metadata
            )

        except DuplicateAccountError:
            raise

        except Exception as exc:
            raise AccountCreationError(
                "Could not create the account."
            ) from exc

    def get_account(self, account_id):
        account_id = self._validate_non_empty_string(
            account_id,
            "Account ID"
        )

        account = self.repository.get(account_id)

        if account is None:
            raise AccountNotFoundError(
                f"Account '{account_id}' was not found."
            )

        return account

    def get_account_by_identity(self, identity_id):
        identity_id = self._validate_non_empty_string(
            identity_id,
            "Identity ID"
        )

        account = self.repository.get_by_identity(identity_id)

        if account is None:
            raise AccountNotFoundError(
                f"No account exists for identity '{identity_id}'."
            )

        return account

    def update_account(
        self,
        account_id,
        account_type=None,
        metadata=None
    ):
        self.get_account(account_id)

        updates = {}

        if account_type is not None:
            updates["account_type"] = self._validate_non_empty_string(
                account_type,
                "Account type"
            )

        if metadata is not None:
            updates["metadata"] = self._validate_metadata(metadata)

        if not updates:
            raise AccountUpdateError(
                "No account changes were provided."
            )

        updates["updated_at"] = self._now()

        try:
            return self.repository.update(
                account_id,
                updates
            )

        except AccountNotFoundError:
            raise

        except Exception as exc:
            raise AccountUpdateError(
                f"Could not update account '{account_id}'."
            ) from exc

    def suspend_account(self, account_id):
        return self.lifecycle_manager.suspend_account(account_id)

    def reactivate_account(self, account_id):
        return self.lifecycle_manager.reactivate_account(account_id)

    def close_account(self, account_id):
        return self.lifecycle_manager.close_account(account_id)

    def delete_account(self, account_id):
        self.get_account(account_id)

        try:
            return self.repository.delete(account_id)

        except AccountNotFoundError:
            raise

        except Exception as exc:
            raise AccountUpdateError(
                f"Could not delete account '{account_id}'."
            ) from exc

    def account_exists(self, account_id):
        account_id = self._validate_non_empty_string(
            account_id,
            "Account ID"
        )

        return self.repository.exists(account_id)

    def identity_has_account(self, identity_id):
        identity_id = self._validate_non_empty_string(
            identity_id,
            "Identity ID"
        )

        return self.repository.identity_has_account(identity_id)

    def list_accounts(self, status=None):
        if status is not None:
            status = self._validate_non_empty_string(
                status,
                "Account status"
            ).lower()

            if status not in AccountLifecycleManager.VALID_STATUSES:
                raise AccountValidationError(
                    "Status must be active, suspended, or closed."
                )

        return self.repository.list_all(status=status)