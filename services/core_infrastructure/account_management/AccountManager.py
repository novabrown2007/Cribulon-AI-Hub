class AccountManager:
    """Public management interface for Account Management."""

    def __init__(self, account_service):
        if account_service is None:
            raise ValueError(
                "An AccountService instance is required."
            )

        self.account_service = account_service

    def create_account(
        self,
        identity_id,
        account_type="personal",
        metadata=None
    ):
        return self.account_service.create_account(
            identity_id,
            account_type,
            metadata
        )

    def get_account(self, account_id):
        return self.account_service.get_account(account_id)

    def get_account_by_identity(self, identity_id):
        return self.account_service.get_account_by_identity(
            identity_id
        )

    def update_account(
        self,
        account_id,
        account_type=None,
        metadata=None
    ):
        return self.account_service.update_account(
            account_id,
            account_type,
            metadata
        )

    def suspend_account(self, account_id):
        return self.account_service.suspend_account(account_id)

    def reactivate_account(self, account_id):
        return self.account_service.reactivate_account(account_id)

    def close_account(self, account_id):
        return self.account_service.close_account(account_id)

    def delete_account(self, account_id):
        return self.account_service.delete_account(account_id)

    def account_exists(self, account_id):
        return self.account_service.account_exists(account_id)

    def identity_has_account(self, identity_id):
        return self.account_service.identity_has_account(
            identity_id
        )

    def list_accounts(self, status=None):
        return self.account_service.list_accounts(status)