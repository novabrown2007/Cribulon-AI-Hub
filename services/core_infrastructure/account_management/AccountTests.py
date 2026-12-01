
import os
import tempfile
import unittest

from services.core_infrastructure.account_management.AccountService import AccountService
from services.core_infrastructure.account_management.AccountManager import AccountManager
from services.core_infrastructure.account_management.AccountExceptions import (
    AccountCreationError,
    AccountNotFoundError,
    AccountUpdateError,
    AccountValidationError,
    AccountIdentityError,
    AccountLifecycleError,
    DuplicateAccountError
)

from services.core_infrastructure.database_service.DatabaseService import DatabaseService
from services.core_infrastructure.database_service.DatabaseManager import DatabaseManager

from services.core_infrastructure.identity_management.IdentityService import IdentityService


class AccountTests(unittest.TestCase):
    """Tests for the Account Management system."""

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.database_path = os.path.join(
            self.temp_directory.name,
            "account_tests.db"
        )

        self.database_service = DatabaseService(
            database_path=self.database_path
        )
        self.database_manager = DatabaseManager(
            self.database_service
        )

        self.identity_service = IdentityService(
            self.database_manager
        )

        self.account_service = AccountService(
            self.database_manager,
            self.identity_service
        )

        self.account_manager = AccountManager(
            self.account_service
        )

        self.alice_id = self._create_identity("Alice")
        self.bob_id = self._create_identity("Bob")

    def tearDown(self):
        close = getattr(self.database_service, "close", None)

        if callable(close):
            close()

        self.temp_directory.cleanup()

    def _create_identity(self, display_name):
        identity = self.identity_service.create_identity(
            display_name=display_name
        )

        if isinstance(identity, dict):
            return identity["identity_id"]

        return identity.identity_id

    def _create_account(self, identity_id=None, **kwargs):
        if identity_id is None:
            identity_id = self.alice_id

        return self.account_manager.create_account(
            identity_id=identity_id,
            **kwargs
        )

    def test_create_account(self):
        account = self._create_account()

        self.assertIsNotNone(account)
        self.assertEqual(account["identity_id"], self.alice_id)
        self.assertEqual(account["account_type"], "personal")
        self.assertEqual(account["status"], "active")
        self.assertIsNotNone(account["account_id"])

    def test_create_account_with_custom_type(self):
        account = self._create_account(
            account_type="business"
        )

        self.assertEqual(account["account_type"], "business")

    def test_create_account_with_metadata(self):
        metadata = {
            "theme": "dark",
            "language": "en"
        }

        account = self._create_account(
            metadata=metadata
        )

        self.assertEqual(account["metadata"], metadata)

    def test_account_id_is_uuid4(self):
        import uuid

        account = self._create_account()
        parsed_id = uuid.UUID(account["account_id"])

        self.assertEqual(parsed_id.version, 4)

    def test_duplicate_account_for_identity_rejected(self):
        self._create_account()

        with self.assertRaises(DuplicateAccountError):
            self._create_account()

    def test_create_account_for_second_identity(self):
        account = self._create_account(
            identity_id=self.bob_id
        )

        self.assertEqual(account["identity_id"], self.bob_id)

    def test_get_account(self):
        created = self._create_account()

        retrieved = self.account_manager.get_account(
            created["account_id"]
        )

        self.assertEqual(
            retrieved["account_id"],
            created["account_id"]
        )

    def test_get_account_by_identity(self):
        created = self._create_account()

        retrieved = self.account_manager.get_account_by_identity(
            self.alice_id
        )

        self.assertEqual(
            retrieved["account_id"],
            created["account_id"]
        )

    def test_get_missing_account(self):
        with self.assertRaises(AccountNotFoundError):
            self.account_manager.get_account(
                "00000000-0000-4000-8000-000000000000"
            )

    def test_get_account_for_identity_without_account(self):
        with self.assertRaises(AccountNotFoundError):
            self.account_manager.get_account_by_identity(
                self.bob_id
            )

    def test_update_account_type(self):
        account = self._create_account()

        updated = self.account_manager.update_account(
            account["account_id"],
            account_type="business"
        )

        self.assertEqual(updated["account_type"], "business")

    def test_update_account_metadata(self):
        account = self._create_account()

        updated = self.account_manager.update_account(
            account["account_id"],
            metadata={"theme": "light"}
        )

        self.assertEqual(
            updated["metadata"],
            {"theme": "light"}
        )

    def test_update_account_multiple_fields(self):
        account = self._create_account()

        updated = self.account_manager.update_account(
            account["account_id"],
            account_type="organization",
            metadata={"region": "north"}
        )

        self.assertEqual(
            updated["account_type"],
            "organization"
        )
        self.assertEqual(
            updated["metadata"],
            {"region": "north"}
        )

    def test_update_without_changes_rejected(self):
        account = self._create_account()

        with self.assertRaises(AccountUpdateError):
            self.account_manager.update_account(
                account["account_id"]
            )

    def test_invalid_account_type_rejected(self):
        with self.assertRaises(AccountValidationError):
            self._create_account(account_type=" ")

    def test_non_dictionary_metadata_rejected(self):
        with self.assertRaises(AccountValidationError):
            self._create_account(metadata="invalid")

    def test_non_json_metadata_rejected(self):
        with self.assertRaises(AccountValidationError):
            self._create_account(
                metadata={"invalid": object()}
            )

    def test_missing_identity_rejected(self):
        with self.assertRaises(AccountIdentityError):
            self._create_account(
                identity_id="00000000-0000-4000-8000-000000000000"
            )

    def test_inactive_identity_rejected(self):
        self.identity_service.deactivate_identity(
            self.bob_id
        )

        with self.assertRaises(AccountIdentityError):
            self._create_account(
                identity_id=self.bob_id
            )

    def test_suspend_account(self):
        account = self._create_account()

        suspended = self.account_manager.suspend_account(
            account["account_id"]
        )

        self.assertEqual(suspended["status"], "suspended")

    def test_reactivate_account(self):
        account = self._create_account()

        self.account_manager.suspend_account(
            account["account_id"]
        )

        reactivated = self.account_manager.reactivate_account(
            account["account_id"]
        )

        self.assertEqual(reactivated["status"], "active")

    def test_close_active_account(self):
        account = self._create_account()

        closed = self.account_manager.close_account(
            account["account_id"]
        )

        self.assertEqual(closed["status"], "closed")

    def test_close_suspended_account(self):
        account = self._create_account()

        self.account_manager.suspend_account(
            account["account_id"]
        )

        closed = self.account_manager.close_account(
            account["account_id"]
        )

        self.assertEqual(closed["status"], "closed")

    def test_cannot_suspend_already_suspended_account(self):
        account = self._create_account()

        self.account_manager.suspend_account(
            account["account_id"]
        )

        with self.assertRaises(AccountLifecycleError):
            self.account_manager.suspend_account(
                account["account_id"]
            )

    def test_cannot_reactivate_already_active_account(self):
        account = self._create_account()

        with self.assertRaises(AccountLifecycleError):
            self.account_manager.reactivate_account(
                account["account_id"]
            )

    def test_cannot_reactivate_closed_account(self):
        account = self._create_account()

        self.account_manager.close_account(
            account["account_id"]
        )

        with self.assertRaises(AccountLifecycleError):
            self.account_manager.reactivate_account(
                account["account_id"]
            )

    def test_cannot_suspend_closed_account(self):
        account = self._create_account()

        self.account_manager.close_account(
            account["account_id"]
        )

        with self.assertRaises(AccountLifecycleError):
            self.account_manager.suspend_account(
                account["account_id"]
            )

    def test_cannot_close_already_closed_account(self):
        account = self._create_account()

        self.account_manager.close_account(
            account["account_id"]
        )

        with self.assertRaises(AccountLifecycleError):
            self.account_manager.close_account(
                account["account_id"]
            )

    def test_delete_account(self):
        account = self._create_account()

        result = self.account_manager.delete_account(
            account["account_id"]
        )

        self.assertTrue(result)

        with self.assertRaises(AccountNotFoundError):
            self.account_manager.get_account(
                account["account_id"]
            )

    def test_delete_missing_account(self):
        with self.assertRaises(AccountNotFoundError):
            self.account_manager.delete_account(
                "00000000-0000-4000-8000-000000000000"
            )

    def test_account_exists(self):
        account = self._create_account()

        self.assertTrue(
            self.account_manager.account_exists(
                account["account_id"]
            )
        )

    def test_missing_account_does_not_exist(self):
        self.assertFalse(
            self.account_manager.account_exists(
                "00000000-0000-4000-8000-000000000000"
            )
        )

    def test_identity_has_account(self):
        self._create_account()

        self.assertTrue(
            self.account_manager.identity_has_account(
                self.alice_id
            )
        )

    def test_identity_without_account(self):
        self.assertFalse(
            self.account_manager.identity_has_account(
                self.bob_id
            )
        )

    def test_list_accounts(self):
        self._create_account()

        self._create_account(
            identity_id=self.bob_id
        )

        accounts = self.account_manager.list_accounts()

        self.assertEqual(len(accounts), 2)

    def test_list_accounts_by_status(self):
        first = self._create_account()

        self._create_account(
            identity_id=self.bob_id
        )

        self.account_manager.suspend_account(
            first["account_id"]
        )

        active_accounts = self.account_manager.list_accounts(
            status="active"
        )

        suspended_accounts = self.account_manager.list_accounts(
            status="suspended"
        )

        self.assertEqual(len(active_accounts), 1)
        self.assertEqual(len(suspended_accounts), 1)

    def test_invalid_status_filter_rejected(self):
        with self.assertRaises(AccountValidationError):
            self.account_manager.list_accounts(
                status="pending"
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
