from datetime import datetime, timezone

from ..AccountExceptions import (
    AccountLifecycleError,
    AccountNotFoundError
)


class AccountLifecycleManager:
    """Controls account status and lifecycle transitions."""

    VALID_STATUSES = (
        "active",
        "suspended",
        "closed"
    )

    def __init__(self, repository):
        if repository is None:
            raise ValueError("An AccountRepository instance is required.")

        self.repository = repository

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _get_account(self, account_id):
        account = self.repository.get(account_id)

        if account is None:
            raise AccountNotFoundError(
                f"Account '{account_id}' was not found."
            )

        return account

    def suspend_account(self, account_id):
        account = self._get_account(account_id)

        if account["status"] == "closed":
            raise AccountLifecycleError(
                "A closed account cannot be suspended."
            )

        if account["status"] == "suspended":
            raise AccountLifecycleError(
                "The account is already suspended."
            )

        return self.repository.update_status(
            account_id,
            "suspended",
            self._now()
        )

    def reactivate_account(self, account_id):
        account = self._get_account(account_id)

        if account["status"] == "closed":
            raise AccountLifecycleError(
                "A closed account cannot be reactivated."
            )

        if account["status"] == "active":
            raise AccountLifecycleError(
                "The account is already active."
            )

        return self.repository.update_status(
            account_id,
            "active",
            self._now()
        )

    def close_account(self, account_id):
        account = self._get_account(account_id)

        if account["status"] == "closed":
            raise AccountLifecycleError(
                "The account is already closed."
            )

        return self.repository.update_status(
            account_id,
            "closed",
            self._now()
        )