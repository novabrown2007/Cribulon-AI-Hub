
import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager
)

from .IdentityService import IdentityService
from .IdentityManager import IdentityManager
from .IdentityCLI import IdentityCLI

from .storage.CredentialStore import CredentialStore

from .security.KeyProvider import KeyProvider
from .security.EncryptionProvider import EncryptionProvider

from .IdentityExceptions import (
    IdentityNotFoundError,
    IdentityValidationError,
    CredentialNotFoundError,
    CredentialCreationError,
    CredentialIntegrityError,
    KeyProviderError,
    IdentityConfigurationError
)


class IdentityTests(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()

        self.directory = Path(
            self.temporary_directory.name
        )

        database_path = self.directory / "test.db"
        vault_path = self.directory / "credentials.vault"

        self.database = DatabaseService(
            database_path=str(database_path)
        )

        self.database_manager = DatabaseManager(
            self.database
        )

        self.key = KeyProvider.generate_key()

        self.environment = patch.dict(
            os.environ,
            {"TEST_CREDENTIALS_KEY": self.key}
        )

        self.environment.start()

        self.key_provider = KeyProvider(
            "TEST_CREDENTIALS_KEY"
        )

        self.encryption_provider = EncryptionProvider(
            self.key_provider
        )

        self.credential_store = CredentialStore(
            vault_path,
            self.encryption_provider
        )

        self.identity_service = IdentityService(
            self.database_manager,
            self.credential_store
        )

        self.identity_manager = IdentityManager(
            self.identity_service
        )

    def tearDown(self):
        self.environment.stop()
        self.database.close()
        self.temporary_directory.cleanup()

    def test_create_identity(self):
        identity = self.identity_manager.create_identity(
            "Nova"
        )

        self.assertEqual(identity["display_name"], "Nova")
        self.assertTrue(identity["is_active"])

    def test_identity_id_is_uuid4(self):
        import uuid

        identity = self.identity_manager.create_identity(
            "UUID Test"
        )

        parsed = uuid.UUID(identity["identity_id"])

        self.assertEqual(parsed.version, 4)

    def test_get_identity(self):
        identity = self.identity_manager.create_identity(
            "Test User"
        )

        retrieved = self.identity_manager.get_identity(
            identity["identity_id"]
        )

        self.assertEqual(
            retrieved["identity_id"],
            identity["identity_id"]
        )

    def test_update_identity(self):
        identity = self.identity_manager.create_identity(
            "Original"
        )

        updated = self.identity_manager.update_identity(
            identity["identity_id"],
            display_name="Updated"
        )

        self.assertEqual(
            updated["display_name"],
            "Updated"
        )

    def test_deactivate_identity(self):
        identity = self.identity_manager.create_identity(
            "Test User"
        )

        updated = self.identity_manager.deactivate_identity(
            identity["identity_id"]
        )

        self.assertFalse(updated["is_active"])

    def test_reactivate_identity(self):
        identity = self.identity_manager.create_identity(
            "Test User"
        )

        self.identity_manager.deactivate_identity(
            identity["identity_id"]
        )

        updated = self.identity_manager.reactivate_identity(
            identity["identity_id"]
        )

        self.assertTrue(updated["is_active"])

    def test_identity_exists(self):
        identity = self.identity_manager.create_identity(
            "Test User"
        )

        self.assertTrue(
            self.identity_manager.identity_exists(
                identity["identity_id"]
            )
        )

    def test_list_identities(self):
        self.identity_manager.create_identity("First")
        self.identity_manager.create_identity("Second")

        identities = self.identity_manager.list_identities()

        self.assertEqual(len(identities), 2)

    def test_list_active_identities(self):
        first = self.identity_manager.create_identity("First")
        self.identity_manager.create_identity("Second")

        self.identity_manager.deactivate_identity(
            first["identity_id"]
        )

        identities = self.identity_manager.list_identities(
            include_inactive=False
        )

        self.assertEqual(len(identities), 1)

    def test_invalid_identity_id(self):
        with self.assertRaises(IdentityValidationError):
            self.identity_manager.get_identity("invalid-id")

    def test_missing_identity(self):
        with self.assertRaises(IdentityNotFoundError):
            self.identity_manager.get_identity(
                "550e8400-e29b-41d4-a716-446655440000"
            )

    def test_delete_identity(self):
        identity = self.identity_manager.create_identity(
            "Delete Me"
        )

        self.identity_manager.delete_identity(
            identity["identity_id"]
        )

        self.assertFalse(
            self.identity_manager.identity_exists(
                identity["identity_id"]
            )
        )

    def test_credential_store_and_retrieve(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example-api-key",
            "secret-value",
            credential_type="api_key"
        )

        credential = store.retrieve_credential(
            identity["identity_id"],
            "example-api-key"
        )

        self.assertEqual(
            credential["credential_value"],
            "secret-value"
        )

    def test_credential_update(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "old-value"
        )

        store.update_credential(
            identity["identity_id"],
            "example",
            credential_value="new-value"
        )

        credential = store.retrieve_credential(
            identity["identity_id"],
            "example"
        )

        self.assertEqual(
            credential["credential_value"],
            "new-value"
        )

    def test_credential_delete(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "secret"
        )

        store.delete_credential(
            identity["identity_id"],
            "example"
        )

        with self.assertRaises(CredentialNotFoundError):
            store.retrieve_credential(
                identity["identity_id"],
                "example"
            )

    def test_credential_list_does_not_expose_values(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "secret-value"
        )

        credentials = store.list_credentials(
            identity["identity_id"]
        )

        self.assertEqual(len(credentials), 1)
        self.assertNotIn(
            "credential_value",
            credentials[0]
        )

    def test_credential_vault_is_encrypted(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "very-secret-value"
        )

        encrypted_data = store.file_path.read_bytes()

        self.assertNotIn(
            b"very-secret-value",
            encrypted_data
        )

        self.assertTrue(
            encrypted_data.startswith(
                CredentialStore.FILE_HEADER
            )
        )

    def test_credential_duplicate_rejected(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "first"
        )

        with self.assertRaises(CredentialCreationError):
            store.store_credential(
                identity["identity_id"],
                "example",
                "second"
            )

    def test_credential_integrity_verification(self):
        identity = self.identity_manager.create_identity(
            "Credential User"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "secret"
        )

        encrypted_data = bytearray(
            store.file_path.read_bytes()
        )

        encrypted_data[-1] ^= 1

        store.file_path.write_bytes(encrypted_data)

        with self.assertRaises(CredentialIntegrityError):
            store.retrieve_credential(
                identity["identity_id"],
                "example"
            )

    def test_missing_encryption_key(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(KeyProviderError):
                self.key_provider.get_key()

    def test_identity_deletion_removes_credentials(self):
        identity = self.identity_manager.create_identity(
            "Delete Me"
        )

        store = self.identity_manager.get_credential_store()

        store.store_credential(
            identity["identity_id"],
            "example",
            "secret"
        )

        self.identity_manager.delete_identity(
            identity["identity_id"]
        )

        self.assertEqual(
            store.list_credentials(identity["identity_id"]),
            []
        )

    def test_identity_service_without_credential_store(self):
        service = IdentityService(
            self.database_manager
        )

        identity = service.create_identity(
            "Independent Identity"
        )

        self.assertIsNotNone(
            service.get_identity(identity["identity_id"])
        )

        with self.assertRaises(IdentityConfigurationError):
            service.get_credential_store()

    def test_manager_rejects_invalid_service(self):
        with self.assertRaises(IdentityConfigurationError):
            IdentityManager(None)

    def test_cli_initialization(self):
        cli = IdentityCLI(self.identity_manager)

        self.assertIsNotNone(cli)

    def test_identity_metadata(self):
        identity = self.identity_manager.create_identity(
            "Metadata User",
            metadata={"department": "engineering"}
        )

        self.assertEqual(
            identity["metadata"]["department"],
            "engineering"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
