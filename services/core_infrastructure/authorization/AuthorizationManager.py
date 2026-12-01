
from .AuthorizationService import AuthorizationService


class AuthorizationManager:
    """Public interface for the Authorization Service."""

    def __init__(self, authorization_service):
        if not isinstance(authorization_service, AuthorizationService):
            raise TypeError(
                "authorization_service must be an AuthorizationService."
            )

        self.service = authorization_service

    # Groups

    def create_group(self, name, description="", metadata=None):
        return self.service.groups.create_group(
            name, description, metadata
        )

    def get_group(self, group_id):
        return self.service.groups.get_group(group_id)

    def list_groups(self, include_inactive=False):
        return self.service.groups.list_groups(include_inactive)

    def update_group(self, group_id, name=None, description=None, metadata=None):
        return self.service.groups.update_group(
            group_id, name, description, metadata
        )

    def deactivate_group(self, group_id):
        return self.service.groups.deactivate_group(group_id)

    def reactivate_group(self, group_id):
        return self.service.groups.reactivate_group(group_id)

    def delete_group(self, group_id):
        return self.service.groups.delete_group(group_id)

    # Membership

    def add_identity_to_group(self, identity_id, group_id):
        return self.service.groups.add_identity(group_id, identity_id)

    def remove_identity_from_group(self, identity_id, group_id):
        return self.service.groups.remove_identity(group_id, identity_id)

    def add_group_to_group(self, child_group_id, parent_group_id):
        return self.service.groups.add_group(
            parent_group_id, child_group_id
        )

    def remove_group_from_group(self, child_group_id, parent_group_id):
        return self.service.groups.remove_group(
            parent_group_id, child_group_id
        )

    def list_group_members(self, group_id):
        return self.service.groups.list_members(group_id)

    def list_identity_groups(self, identity_id):
        return self.service.groups.list_identity_groups(identity_id)

    # Permission definitions

    def create_permission(self, name, description=""):
        return self.service.permissions.create_permission(
            name, description
        )

    def get_permission(self, permission_id):
        return self.service.permissions.get_permission(permission_id)

    def get_permission_by_name(self, name):
        return self.service.permissions.get_permission_by_name(name)

    def list_permissions(self):
        return self.service.permissions.list_permissions()

    def delete_permission(self, permission_id):
        return self.service.permissions.delete_permission(permission_id)

    # Permission assignments

    def grant_to_identity(
        self, identity_id, permission_name,
        effect="allow", resource=None
    ):
        return self.service.permissions.grant_to_identity(
            identity_id, permission_name, effect, resource
        )

    def grant_to_group(
        self, group_id, permission_name,
        effect="allow", resource=None
    ):
        return self.service.permissions.grant_to_group(
            group_id, permission_name, effect, resource
        )

    def revoke_from_identity(
        self, identity_id, permission_name,
        effect="allow", resource=None
    ):
        return self.service.permissions.revoke_from_identity(
            identity_id, permission_name, effect, resource
        )

    def revoke_from_group(
        self, group_id, permission_name,
        effect="allow", resource=None
    ):
        return self.service.permissions.revoke_from_group(
            group_id, permission_name, effect, resource
        )

    def list_grants(self, target_type, target_id):
        return self.service.permissions.list_grants(
            target_type, target_id
        )

    # Inheritance

    def identity_inherits_from_identity(self, identity_id, parent_identity_id):
        return self.service.inheritance.identity_inherits_from_identity(
            identity_id, parent_identity_id
        )

    def identity_inherits_from_group(self, identity_id, group_id):
        return self.service.inheritance.identity_inherits_from_group(
            identity_id, group_id
        )

    def group_inherits_from_identity(self, group_id, identity_id):
        return self.service.inheritance.group_inherits_from_identity(
            group_id, identity_id
        )

    def group_inherits_from_group(self, group_id, parent_group_id):
        return self.service.inheritance.group_inherits_from_group(
            group_id, parent_group_id
        )

    def remove_inheritance(
        self, source_type, source_id, parent_type, parent_id
    ):
        return self.service.inheritance.remove_inheritance(
            source_type, source_id, parent_type, parent_id
        )

    def list_inherited_from(self, source_type, source_id):
        return self.service.inheritance.list_inherited_from(
            source_type, source_id
        )

    # Authorization evaluation

    def check_permission(self, identity_id, permission_name, resource=None):
        return self.service.check_permission(
            identity_id, permission_name, resource
        )

    def explain_permission(self, identity_id, permission_name, resource=None):
        return self.service.explain_permission(
            identity_id, permission_name, resource
        )

    def get_effective_permissions(self, identity_id):
        return self.service.get_effective_permissions(identity_id)
