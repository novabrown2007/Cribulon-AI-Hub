
import json

from .AuthorizationExceptions import AuthorizationError


class AuthorizationCLI:
    """Interactive CLI for the Authorization Service."""

    def __init__(self, authorization_manager):
        self.manager = authorization_manager

    def start(self):
        while True:
            print("\n=== Authorization Service ===")
            print("1. Create group")
            print("2. List groups")
            print("3. Add identity to group")
            print("4. Add group to another group")
            print("5. List group members")
            print("6. Create permission")
            print("7. Grant permission")
            print("8. Revoke permission")
            print("9. Create inheritance")
            print("10. List inherited relationships")
            print("11. Check permission")
            print("12. Explain permission")
            print("13. List effective permissions")
            print("14. Deactivate group")
            print("15. Reactivate group")
            print("16. Delete group")
            print("0. Back")

            choice = input("\nSelect an option: ").strip()

            try:
                if choice == "1":
                    self._create_group()
                elif choice == "2":
                    self._list_groups()
                elif choice == "3":
                    self._add_identity()
                elif choice == "4":
                    self._add_group()
                elif choice == "5":
                    self._list_members()
                elif choice == "6":
                    self._create_permission()
                elif choice == "7":
                    self._grant()
                elif choice == "8":
                    self._revoke()
                elif choice == "9":
                    self._inherit()
                elif choice == "10":
                    self._list_inheritance()
                elif choice == "11":
                    self._check()
                elif choice == "12":
                    self._explain()
                elif choice == "13":
                    self._effective()
                elif choice == "14":
                    self.manager.deactivate_group(
                        input("Group UUID: ").strip()
                    )
                    print("Group deactivated.")
                elif choice == "15":
                    self.manager.reactivate_group(
                        input("Group UUID: ").strip()
                    )
                    print("Group reactivated.")
                elif choice == "16":
                    self.manager.delete_group(
                        input("Group UUID: ").strip()
                    )
                    print("Group deleted.")
                elif choice == "0" or choice.lower() in (
                    "back", "home", "exit", "quit", "stop"
                ):
                    return
                else:
                    print("Invalid selection.")

            except AuthorizationError as exc:
                print(f"\nAuthorization error: {exc}")
            except Exception as exc:
                print(f"\nUnexpected error: {exc}")

    def _create_group(self):
        name = input("Group name: ").strip()
        description = input("Description: ").strip()

        group_id = self.manager.create_group(name, description)
        print("Created group:", group_id)

    def _list_groups(self):
        for group in self.manager.list_groups():
            print(
                self._read(group, "group_id"),
                "-",
                self._read(group, "name")
            )

    def _add_identity(self):
        identity_id = input("Identity UUID: ").strip()
        group_id = input("Group UUID: ").strip()

        self.manager.add_identity_to_group(identity_id, group_id)
        print("Identity added to group.")

    def _add_group(self):
        child = input("Child group UUID: ").strip()
        parent = input("Parent group UUID: ").strip()

        self.manager.add_group_to_group(child, parent)
        print("Group added to parent group.")

    def _list_members(self):
        group_id = input("Group UUID: ").strip()

        for member in self.manager.list_group_members(group_id):
            print(
                self._read(member, "member_type"),
                self._read(member, "member_id")
            )

    def _create_permission(self):
        name = input("Permission name: ").strip()
        description = input("Description: ").strip()

        permission_id = self.manager.create_permission(
            name, description
        )

        print("Created permission:", permission_id)

    def _grant(self):
        target_type = input("Target type (identity/group): ").strip()
        target_id = input("Target UUID: ").strip()
        permission = input("Permission name: ").strip()
        effect = input("Effect (allow/deny): ").strip().lower()
        resource = input("Resource (leave blank for all): ").strip() or None

        self.manager.service.permissions.grant(
            target_type,
            target_id,
            permission,
            effect,
            resource
        )

        print("Permission assigned.")

    def _revoke(self):
        target_type = input("Target type (identity/group): ").strip()
        target_id = input("Target UUID: ").strip()
        permission = input("Permission name: ").strip()
        effect = input("Effect (allow/deny): ").strip().lower()
        resource = input("Resource (leave blank for all): ").strip() or None

        self.manager.service.permissions.revoke(
            target_type,
            target_id,
            permission,
            effect,
            resource
        )

        print("Permission revoked.")

    def _inherit(self):
        source_type = input("Source type (identity/group): ").strip()
        source_id = input("Source UUID: ").strip()
        parent_type = input("Inherit from type (identity/group): ").strip()
        parent_id = input("Parent UUID: ").strip()

        self.manager.service.inherit_from(
            source_type, source_id, parent_type, parent_id
        )

        print("Inheritance relationship created.")

    def _list_inheritance(self):
        source_type = input("Source type: ").strip()
        source_id = input("Source UUID: ").strip()

        for relationship in self.manager.list_inherited_from(
            source_type, source_id
        ):
            print(
                "Inherits from:",
                self._read(relationship, "parent_type"),
                self._read(relationship, "parent_id")
            )

    def _check(self):
        identity_id = input("Identity UUID: ").strip()
        permission = input("Permission: ").strip()
        resource = input("Resource (optional): ").strip() or None

        allowed = self.manager.check_permission(
            identity_id, permission, resource
        )

        print("ALLOW" if allowed else "DENY")

    def _explain(self):
        identity_id = input("Identity UUID: ").strip()
        permission = input("Permission: ").strip()
        resource = input("Resource (optional): ").strip() or None

        result = self.manager.explain_permission(
            identity_id, permission, resource
        )

        print(json.dumps(result, indent=4))

    def _effective(self):
        identity_id = input("Identity UUID: ").strip()

        result = self.manager.get_effective_permissions(identity_id)
        print(json.dumps(result, indent=4))

    @staticmethod
    def _read(record, field):
        try:
            return record[field]
        except (KeyError, IndexError, TypeError):
            return getattr(record, field, None)
