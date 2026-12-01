
import json
import uuid
from datetime import datetime, timezone

from ..AuthorizationExceptions import (
    AuthorizationGroupError,
    AuthorizationGroupNotFoundError,
    AuthorizationIdentityError,
    AuthorizationMembershipError
)


class GroupManager:
    """Manages authorization groups and their membership."""

    def __init__(self, repository, identity_service):
        self.repository = repository
        self.identity_service = identity_service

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
    def _valid_uuid(value):
        try:
            parsed = uuid.UUID(str(value))
            return parsed.version == 4 and str(parsed) == str(value)
        except (ValueError, TypeError, AttributeError):
            return False

    def _validate_identity(self, identity_id):
        if not self._valid_uuid(identity_id):
            raise AuthorizationIdentityError(
                "Identity ID must be a canonical UUID4."
            )

        try:
            identity = self.identity_service.get_identity(identity_id)
        except Exception as exc:
            raise AuthorizationIdentityError(
                "Unable to retrieve identity."
            ) from exc

        if identity is None:
            raise AuthorizationIdentityError(
                "Identity does not exist."
            )

        if not self._read(identity, "is_active"):
            raise AuthorizationIdentityError(
                "Identity is inactive."
            )

        return identity

    def _validate_group(self, group_id, require_active=True):
        if not self._valid_uuid(group_id):
            raise AuthorizationGroupNotFoundError(
                "Group ID must be a canonical UUID4."
            )

        group = self.repository.get_group(group_id)

        if group is None:
            raise AuthorizationGroupNotFoundError(
                "Group does not exist."
            )

        if require_active and not self._read(group, "is_active"):
            raise AuthorizationGroupError("Group is inactive.")

        return group

    def _validate_target(self, target_type, target_id):
        if target_type == "identity":
            self._validate_identity(target_id)
        elif target_type == "group":
            self._validate_group(target_id)
        else:
            raise AuthorizationMembershipError(
                "Target type must be 'identity' or 'group'."
            )

    def create_group(self, name, description="", metadata=None):
        if not isinstance(name, str) or not name.strip():
            raise AuthorizationGroupError(
                "Group name must not be empty."
            )

        if not isinstance(description, str):
            raise AuthorizationGroupError(
                "Group description must be a string."
            )

        if metadata is None:
            metadata = {}

        if not isinstance(metadata, dict):
            raise AuthorizationGroupError(
                "Group metadata must be a dictionary."
            )

        group_id = str(uuid.uuid4())
        timestamp = self._now()

        self.repository.create_group(
            group_id,
            name.strip(),
            description,
            json.dumps(metadata),
            timestamp
        )

        return group_id

    def get_group(self, group_id):
        return self._validate_group(group_id, require_active=False)

    def get_group_by_name(self, name):
        if not isinstance(name, str):
            raise AuthorizationGroupError("Group name must be a string.")

        return self.repository.get_group_by_name(name.strip())

    def list_groups(self, include_inactive=False):
        return self.repository.list_groups(include_inactive)

    def update_group(
        self, group_id, name=None, description=None, metadata=None
    ):
        group = self._validate_group(group_id, require_active=False)

        current_name = self._read(group, "name")
        current_description = self._read(group, "description") or ""
        current_metadata = self._read(group, "metadata") or "{}"

        if name is not None:
            if not isinstance(name, str) or not name.strip():
                raise AuthorizationGroupError(
                    "Group name must not be empty."
                )
            current_name = name.strip()

        if description is not None:
            if not isinstance(description, str):
                raise AuthorizationGroupError(
                    "Description must be a string."
                )
            current_description = description

        if metadata is not None:
            if not isinstance(metadata, dict):
                raise AuthorizationGroupError(
                    "Metadata must be a dictionary."
                )
            current_metadata = json.dumps(metadata)

        self.repository.update_group(
            group_id,
            current_name,
            current_description,
            current_metadata,
            self._now()
        )

        return True

    def deactivate_group(self, group_id):
        self._validate_group(group_id, require_active=False)
        self.repository.set_group_active(
            group_id, False, self._now()
        )
        return True

    def reactivate_group(self, group_id):
        self._validate_group(group_id, require_active=False)
        self.repository.set_group_active(
            group_id, True, self._now()
        )
        return True

    def delete_group(self, group_id):
        self._validate_group(group_id, require_active=False)
        self.repository.delete_group(group_id)
        return True

    def add_member(self, group_id, member_type, member_id):
        self._validate_group(group_id)
        self._validate_target(member_type, member_id)

        if member_type == "group" and group_id == member_id:
            raise AuthorizationMembershipError(
                "A group cannot contain itself."
            )

        existing = self.repository.get_membership(
            group_id, member_type, member_id
        )

        if existing is not None:
            raise AuthorizationMembershipError(
                "This member is already in the group."
            )

        # Nested group membership is directional:
        # the member group becomes part of the containing group.
        if member_type == "group":
            pending = [member_id]
            visited = set()

            while pending:
                current = pending.pop()

                if current == group_id:
                    raise AuthorizationMembershipError(
                        "This membership would create a group cycle."
                    )

                if current in visited:
                    continue

                visited.add(current)

                rows = self.repository.list_group_members(current)

                for row in rows:
                    if self._read(row, "member_type") == "group":
                        pending.append(self._read(row, "member_id"))

        self.repository.add_membership(
            str(uuid.uuid4()),
            group_id,
            member_type,
            member_id,
            self._now()
        )

        return True

    def add_identity(self, group_id, identity_id):
        return self.add_member(group_id, "identity", identity_id)

    def add_group(self, parent_group_id, child_group_id):
        return self.add_member(
            parent_group_id, "group", child_group_id
        )

    def remove_member(self, group_id, member_type, member_id):
        self._validate_group(group_id, require_active=False)

        if self.repository.get_membership(
            group_id, member_type, member_id
        ) is None:
            raise AuthorizationMembershipError(
                "Membership does not exist."
            )

        self.repository.remove_membership(
            group_id, member_type, member_id
        )

        return True

    def remove_identity(self, group_id, identity_id):
        return self.remove_member(group_id, "identity", identity_id)

    def remove_group(self, parent_group_id, child_group_id):
        return self.remove_member(
            parent_group_id, "group", child_group_id
        )

    def list_members(self, group_id):
        self._validate_group(group_id, require_active=False)
        return self.repository.list_group_members(group_id)

    def list_identity_groups(self, identity_id):
        self._validate_identity(identity_id)
        return self.repository.list_identity_groups(identity_id)
