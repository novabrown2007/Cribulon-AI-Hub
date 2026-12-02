import unittest
import tempfile
import uuid

from pathlib import Path

from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager
)

from .AuthorizationService import AuthorizationService
from .AuthorizationManager import AuthorizationManager

from .AuthorizationExceptions import (
    AuthorizationIdentityError,
    AuthorizationGroupError,
    AuthorizationMembershipError,
    AuthorizationPermissionError,
    AuthorizationPermissionNotFoundError,
    AuthorizationInheritanceError,
    AuthorizationCircularInheritanceError
)


class MockIdentityService:
    def __init__(self):
        self.identities = {}

    def add_identity(self, identity_id=None, is_active=True):
        identity_id = identity_id or str(uuid.uuid4())

        self.identities[identity_id] = {
            "identity_id": identity_id,
            "display_name": "Test Identity",
            "identity_type": "user",
            "is_active": is_active
        }

        return identity_id

    def get_identity(self, identity_id):
        return self.identities.get(identity_id)


class AuthorizationTests(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()

        database_path = str(
            Path(self.temp_directory.name) / "authorization_test.db"
        )

        self.database = DatabaseService(
            database_path=database_path
        )

        self.database_manager = DatabaseManager(self.database)

        self.identity_service = MockIdentityService()

        self.alice = self.identity_service.add_identity()
        self.bob = self.identity_service.add_identity()
        self.charlie = self.identity_service.add_identity()

        self.authorization_service = AuthorizationService(
            self.database_manager,
            self.identity_service
        )

        self.manager = AuthorizationManager(
            self.authorization_service
        )

        self.permission = "documents.read"
        self.manager.create_permission(
            self.permission,
            "Read documents"
        )

    def tearDown(self):
        self.database.close()
        self.temp_directory.cleanup()

    def create_group(self, name):
        return self.manager.create_group(name)

    def test_create_group(self):
        group_id = self.create_group("Administrators")

        group = self.manager.get_group(group_id)

        self.assertEqual(group["name"], "Administrators")
        self.assertEqual(group["group_id"], group_id)

    def test_duplicate_group_name(self):
        self.create_group("Administrators")

        with self.assertRaises(Exception):
            self.create_group("Administrators")

    def test_add_identity_to_group(self):
        group_id = self.create_group("Editors")

        self.manager.add_identity_to_group(
            self.alice,
            group_id
        )

        members = self.manager.list_group_members(group_id)

        self.assertEqual(len(members), 1)
        self.assertEqual(members[0]["member_id"], self.alice)

    def test_remove_identity_from_group(self):
        group_id = self.create_group("Editors")

        self.manager.add_identity_to_group(self.alice, group_id)
        self.manager.remove_identity_from_group(self.alice, group_id)

        self.assertEqual(
            len(self.manager.list_group_members(group_id)),
            0
        )

    def test_nested_group_membership(self):
        parent = self.create_group("All Staff")
        child = self.create_group("Editors")

        self.manager.add_group_to_group(child, parent)
        self.manager.add_identity_to_group(self.alice, child)

        self.manager.grant_to_group(
            parent, self.permission
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_group_membership_cycle_rejected(self):
        first = self.create_group("First")
        second = self.create_group("Second")

        self.manager.add_group_to_group(second, first)

        with self.assertRaises(AuthorizationMembershipError):
            self.manager.add_group_to_group(first, second)

    def test_direct_identity_permission(self):
        self.manager.grant_to_identity(
            self.alice, self.permission
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_group_permission(self):
        group_id = self.create_group("Readers")

        self.manager.add_identity_to_group(
            self.alice, group_id
        )

        self.manager.grant_to_group(
            group_id, self.permission
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_identity_inherits_from_identity(self):
        self.manager.grant_to_identity(
            self.bob, self.permission
        )

        self.manager.identity_inherits_from_identity(
            self.alice, self.bob
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_identity_inherits_from_group(self):
        group_id = self.create_group("Readers")

        self.manager.grant_to_group(
            group_id, self.permission
        )

        self.manager.identity_inherits_from_group(
            self.alice, group_id
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_group_inherits_from_identity(self):
        group_id = self.create_group("Readers")

        self.manager.add_identity_to_group(
            self.alice, group_id
        )

        self.manager.grant_to_identity(
            self.bob, self.permission
        )

        self.manager.group_inherits_from_identity(
            group_id, self.bob
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_group_inherits_from_group(self):
        child = self.create_group("Editors")
        parent = self.create_group("Staff")

        self.manager.add_identity_to_group(
            self.alice, child
        )

        self.manager.grant_to_group(
            parent, self.permission
        )

        self.manager.group_inherits_from_group(
            child, parent
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_inheritance_is_directional(self):
        self.manager.grant_to_identity(
            self.bob, self.permission
        )

        self.manager.identity_inherits_from_identity(
            self.alice, self.bob
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

        reverse_permission = "documents.write"

        self.manager.create_permission(
            reverse_permission,
            "Write documents"
        )

        self.manager.grant_to_identity(
            self.alice,
            reverse_permission
        )

        self.assertFalse(
            self.manager.check_permission(
                self.bob,
                reverse_permission
            )
        )

    def test_transitive_inheritance(self):
        self.manager.grant_to_identity(
            self.charlie, self.permission
        )

        self.manager.identity_inherits_from_identity(
            self.bob, self.charlie
        )

        self.manager.identity_inherits_from_identity(
            self.alice, self.bob
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_circular_inheritance_rejected(self):
        self.manager.identity_inherits_from_identity(
            self.alice, self.bob
        )

        self.manager.identity_inherits_from_identity(
            self.bob, self.charlie
        )

        with self.assertRaises(
            AuthorizationCircularInheritanceError
        ):
            self.manager.identity_inherits_from_identity(
                self.charlie, self.alice
            )

    def test_self_inheritance_rejected(self):
        with self.assertRaises(
            AuthorizationCircularInheritanceError
        ):
            self.manager.identity_inherits_from_identity(
                self.alice, self.alice
            )

    def test_deny_overrides_allow(self):
        group_id = self.create_group("Readers")

        self.manager.add_identity_to_group(
            self.alice, group_id
        )

        self.manager.grant_to_group(
            group_id, self.permission, "allow"
        )

        self.manager.grant_to_identity(
            self.alice, self.permission, "deny"
        )

        self.assertFalse(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_resource_specific_permission(self):
        self.manager.grant_to_identity(
            self.alice,
            self.permission,
            resource="document-123"
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice,
                self.permission,
                "document-123"
            )
        )

        self.assertFalse(
            self.manager.check_permission(
                self.alice,
                self.permission,
                "document-456"
            )
        )

    def test_global_permission_applies_to_resources(self):
        self.manager.grant_to_identity(
            self.alice,
            self.permission
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice,
                self.permission,
                "document-456"
            )
        )

    def test_wildcard_permission(self):
        self.manager.create_permission("*", "All permissions")

        self.manager.grant_to_identity(
            self.alice, "*"
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, "documents.delete"
            )
        )

    def test_remove_inheritance(self):
        self.manager.grant_to_identity(
            self.bob, self.permission
        )

        self.manager.identity_inherits_from_identity(
            self.alice, self.bob
        )

        self.assertTrue(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

        self.manager.remove_inheritance(
            "identity",
            self.alice,
            "identity",
            self.bob
        )

        self.assertFalse(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_deactivated_group_grants_no_permissions(self):
        group_id = self.create_group("Readers")

        self.manager.add_identity_to_group(
            self.alice, group_id
        )

        self.manager.grant_to_group(
            group_id, self.permission
        )

        self.manager.deactivate_group(group_id)

        self.assertFalse(
            self.manager.check_permission(
                self.alice, self.permission
            )
        )

    def test_deactivated_identity_cannot_be_authorized(self):
        self.identity_service.identities[
            self.alice
        ]["is_active"] = False

        with self.assertRaises(AuthorizationIdentityError):
            self.manager.check_permission(
                self.alice, self.permission
            )

    def test_permission_explanation(self):
        self.manager.grant_to_identity(
            self.alice, self.permission
        )

        explanation = self.manager.explain_permission(
            self.alice, self.permission
        )

        self.assertTrue(explanation["allowed"])
        self.assertEqual(explanation["decision"], "allow")
        self.assertEqual(len(explanation["matching_grants"]), 1)

    def test_effective_permissions(self):
        self.manager.grant_to_identity(
            self.alice, self.permission
        )

        result = self.manager.get_effective_permissions(
            self.alice
        )

        self.assertTrue(result[self.permission])

    def test_unknown_identity(self):
        with self.assertRaises(AuthorizationIdentityError):
            self.manager.check_permission(
                str(uuid.uuid4()), self.permission
            )

    def test_permission_must_be_defined(self):
        with self.assertRaises(
            AuthorizationPermissionNotFoundError
        ):
            self.manager.grant_to_identity(
                self.alice, "undefined.permission"
            )

    def test_duplicate_grant(self):
        self.manager.grant_to_identity(
            self.alice, self.permission
        )

        with self.assertRaises(AuthorizationPermissionError):
            self.manager.grant_to_identity(
                self.alice, self.permission
            )

    def test_group_deletion_removes_memberships(self):
        group_id = self.create_group("Temporary")

        self.manager.add_identity_to_group(
            self.alice, group_id
        )

        self.manager.delete_group(group_id)

        self.assertEqual(
            len(self.manager.list_identity_groups(self.alice)),
            0
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
