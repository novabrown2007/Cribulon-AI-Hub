
import uuid
from datetime import datetime, timezone

from ..AuthorizationExceptions import (
    AuthorizationPermissionError,
    AuthorizationPermissionNotFoundError,
    AuthorizationInvalidTargetError
)


class PermissionManager:
    """Defines permissions and assigns Allow/Deny grants."""

    def __init__(self, repository, group_manager):
        self.repository = repository
        self.group_manager = group_manager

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

    def _validate_permission_name(self, name):
        if not isinstance(name, str) or not name.strip():
            raise AuthorizationPermissionError(
                "Permission name must not be empty."
            )

        if len(name.strip()) > 200:
            raise AuthorizationPermissionError(
                "Permission name is too long."
            )

        return name.strip()

    def create_permission(self, name, description=""):
        name = self._validate_permission_name(name)

        if not isinstance(description, str):
            raise AuthorizationPermissionError(
                "Permission description must be a string."
            )

        if self.repository.get_permission_by_name(name):
            raise AuthorizationPermissionError(
                "Permission already exists."
            )

        permission_id = str(uuid.uuid4())

        self.repository.create_permission(
            permission_id,
            name,
            description,
            self._now()
        )

        return permission_id

    def get_permission(self, permission_id):
        permission = self.repository.get_permission(permission_id)

        if permission is None:
            raise AuthorizationPermissionNotFoundError(
                "Permission does not exist."
            )

        return permission

    def get_permission_by_name(self, name):
        return self.repository.get_permission_by_name(name)

    def list_permissions(self):
        return self.repository.list_permissions()

    def delete_permission(self, permission_id):
        self.get_permission(permission_id)
        self.repository.delete_permission(permission_id)
        return True

    def _validate_target(self, target_type, target_id):
        if target_type not in ("identity", "group"):
            raise AuthorizationInvalidTargetError(
                "Target type must be 'identity' or 'group'."
            )

        self.group_manager._validate_target(target_type, target_id)

    def grant(
        self,
        target_type,
        target_id,
        permission_name,
        effect="allow",
        resource=None
    ):
        self._validate_target(target_type, target_id)

        if effect not in ("allow", "deny"):
            raise AuthorizationPermissionError(
                "Effect must be 'allow' or 'deny'."
            )

        permission_name = self._validate_permission_name(
            permission_name
        )

        permission = self.repository.get_permission_by_name(
            permission_name
        )

        if permission is None:
            raise AuthorizationPermissionNotFoundError(
                f"Permission '{permission_name}' is not defined."
            )

        if resource is not None:
            if not isinstance(resource, str) or not resource.strip():
                raise AuthorizationPermissionError(
                    "Resource must be a non-empty string or None."
                )
            resource = resource.strip()

        permission_id = self._read(permission, "permission_id")

        if self.repository.get_grant(
            target_type,
            target_id,
            permission_id,
            effect,
            resource
        ):
            raise AuthorizationPermissionError(
                "This permission grant already exists."
            )

        self.repository.create_grant(
            str(uuid.uuid4()),
            target_type,
            target_id,
            permission_id,
            effect,
            resource,
            self._now()
        )

        return True

    def grant_to_identity(
        self, identity_id, permission_name, effect="allow", resource=None
    ):
        return self.grant(
            "identity", identity_id, permission_name, effect, resource
        )

    def grant_to_group(
        self, group_id, permission_name, effect="allow", resource=None
    ):
        return self.grant(
            "group", group_id, permission_name, effect, resource
        )

    def revoke(
        self,
        target_type,
        target_id,
        permission_name,
        effect="allow",
        resource=None
    ):
        self._validate_target(target_type, target_id)

        permission = self.repository.get_permission_by_name(
            self._validate_permission_name(permission_name)
        )

        if permission is None:
            raise AuthorizationPermissionNotFoundError(
                "Permission is not defined."
            )

        permission_id = self._read(permission, "permission_id")

        if self.repository.get_grant(
            target_type, target_id, permission_id, effect, resource
        ) is None:
            raise AuthorizationPermissionError(
                "Permission grant does not exist."
            )

        self.repository.remove_grant(
            target_type, target_id, permission_id, effect, resource
        )

        return True

    def revoke_from_identity(
        self, identity_id, permission_name, effect="allow", resource=None
    ):
        return self.revoke(
            "identity", identity_id, permission_name, effect, resource
        )

    def revoke_from_group(
        self, group_id, permission_name, effect="allow", resource=None
    ):
        return self.revoke(
            "group", group_id, permission_name, effect, resource
        )

    def list_grants(self, target_type, target_id):
        self._validate_target(target_type, target_id)
        return self.repository.list_grants(target_type, target_id)
