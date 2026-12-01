
import unittest
import tempfile

from pathlib import Path

from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager
)

from .AuthenticationService import AuthenticationService
from .AuthenticationManager import AuthenticationManager

from .AuthenticationExceptions import (
    AuthenticationAlreadyRegisteredError,
    AuthenticationNotRegisteredError,
    AuthenticationFailedError,
    AuthenticationAccountLockedError,
    AuthenticationSessionError,
    AuthenticationTokenError,
    AuthenticationPasswordError
)


class MockIdentityService:
    def __init__(self):
        self.identities = {}

    def add_identity(self, identity_id, is_active=True):
        self.identities[identity_id] = {
            "identity_id": identity_id,
            "display_name": "Test Identity",
            "identity_type": "user",
            "is_active": is_active
        }

    def get_identity(self, identity_id):
        return self.identities.get(identity_id)


class AuthenticationTests(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()

        database_path = str(
            Path(self.temp_directory.name) / "authentication_test.db"
        )

        self.database = DatabaseService(
            database_path=database_path
        )

        self.database_manager = DatabaseManager(self.database)

        self.identity_service = MockIdentityService()

        self.identity_id = "test-identity-001"
        self.identity_service.add_identity(self.identity_id)

        self.authentication_service = AuthenticationService(
            database_manager=self.database_manager,
            identity_service=self.identity_service,
            session_lifetime_hours=1,
            max_failed_attempts=3,
            lockout_minutes=1
        )

        self.manager = AuthenticationManager(
            self.authentication_service
        )

        self.password = "TestPassword!2026"

    def tearDown(self):
        self.database.close()
        self.temp_directory.cleanup()

    def register(self):
        return self.manager.register_password(
            self.identity_id,
            self.password
        )

    def test_register_password(self):
        result = self.register()
        self.assertTrue(result)

    def test_password_registration_is_persistent(self):
        self.register()

        credentials = self.authentication_service.repository.get_credentials(
            self.identity_id
        )

        self.assertIsNotNone(credentials)
        self.assertNotEqual(
            credentials["password_hash"],
            self.password
        )

    def test_duplicate_registration(self):
        self.register()

        with self.assertRaises(AuthenticationAlreadyRegisteredError):
            self.register()

    def test_password_too_short(self):
        with self.assertRaises(AuthenticationPasswordError):
            self.manager.register_password(
                self.identity_id,
                "short"
            )

    def test_authenticate_successfully(self):
        self.register()

        result = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        self.assertIn("session_id", result)
        self.assertIn("session_token", result)
        self.assertIn("expires_at", result)

    def test_authenticate_wrong_password(self):
        self.register()

        with self.assertRaises(AuthenticationFailedError):
            self.manager.authenticate(
                self.identity_id,
                "IncorrectPassword!2026"
            )

    def test_account_lockout(self):
        self.register()

        for _ in range(2):
            with self.assertRaises(AuthenticationFailedError):
                self.manager.authenticate(
                    self.identity_id,
                    "IncorrectPassword!2026"
                )

        with self.assertRaises(AuthenticationAccountLockedError):
            self.manager.authenticate(
                self.identity_id,
                "IncorrectPassword!2026"
            )

        with self.assertRaises(AuthenticationAccountLockedError):
            self.manager.authenticate(
                self.identity_id,
                self.password
            )

    def test_validate_session(self):
        self.register()

        login = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        session = self.manager.validate_session(
            login["session_token"]
        )

        self.assertEqual(
            session["identity_id"],
            self.identity_id
        )

    def test_logout(self):
        self.register()

        login = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        self.manager.logout(login["session_token"])

        with self.assertRaises(AuthenticationSessionError):
            self.manager.validate_session(
                login["session_token"]
            )

    def test_revoke_all_sessions(self):
        self.register()

        first = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        second = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        self.manager.revoke_all_sessions(self.identity_id)

        for login in (first, second):
            with self.assertRaises(AuthenticationSessionError):
                self.manager.validate_session(
                    login["session_token"]
                )

    def test_change_password(self):
        self.register()

        new_password = "AnotherPassword!2026"

        self.manager.change_password(
            self.identity_id,
            self.password,
            new_password
        )

        login = self.manager.authenticate(
            self.identity_id,
            new_password
        )

        self.assertIsNotNone(login["session_token"])

    def test_change_password_revokes_sessions(self):
        self.register()

        login = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        self.manager.change_password(
            self.identity_id,
            self.password,
            "AnotherPassword!2026"
        )

        with self.assertRaises(AuthenticationSessionError):
            self.manager.validate_session(
                login["session_token"]
            )

    def test_password_reset(self):
        self.register()

        token = self.manager.create_password_reset_token(
            self.identity_id
        )

        new_password = "ResetPassword!2026"

        self.manager.reset_password(
            token,
            new_password
        )

        login = self.manager.authenticate(
            self.identity_id,
            new_password
        )

        self.assertIsNotNone(login["session_token"])

    def test_password_reset_token_cannot_be_reused(self):
        self.register()

        token = self.manager.create_password_reset_token(
            self.identity_id
        )

        self.manager.reset_password(
            token,
            "ResetPassword!2026"
        )

        with self.assertRaises(AuthenticationTokenError):
            self.manager.reset_password(
                token,
                "AnotherPassword!2026"
            )

    def test_inactive_identity_cannot_authenticate(self):
        self.register()

        self.identity_service.identities[
            self.identity_id
        ]["is_active"] = False

        with self.assertRaises(Exception):
            self.manager.authenticate(
                self.identity_id,
                self.password
            )

    def test_unregistered_identity(self):
        with self.assertRaises(AuthenticationNotRegisteredError):
            self.manager.authenticate(
                self.identity_id,
                self.password
            )

    def test_unknown_identity(self):
        with self.assertRaises(Exception):
            self.manager.register_password(
                "unknown-identity",
                self.password
            )

    def test_session_token_is_not_stored_in_plaintext(self):
        self.register()

        login = self.manager.authenticate(
            self.identity_id,
            self.password
        )

        session = self.authentication_service.repository.get_session_by_token_hash(
            self.authentication_service.token_provider.hash_token(
                login["session_token"]
            )
        )

        self.assertIsNotNone(session)
        self.assertNotEqual(
            session["token_hash"],
            login["session_token"]
        )

    def test_registration_status(self):
        self.assertFalse(
            self.manager.is_registered(self.identity_id)
        )

        self.register()

        self.assertTrue(
            self.manager.is_registered(self.identity_id)
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
