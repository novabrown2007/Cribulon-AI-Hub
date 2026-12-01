
import uuid
from datetime import datetime, timezone

from ..AuthorizationExceptions import (
    AuthorizationInheritanceError,
    AuthorizationCircularInheritanceError,
    AuthorizationIdentityError,
    AuthorizationGroupNotFoundError
)


class InheritanceManager:
    """Manages explicit, directional permission inheritance."""

    VALID_TYPES = ("identity", "group")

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

    def _validate_node(self, node_type, node_id):
        if node_type not in self.VALID_TYPES:
            raise AuthorizationInheritanceError(
                "Node type must be 'identity' or 'group'."
            )

        self.group_manager._validate_target(node_type, node_id)

    def _get_parents(self, node_type, node_id):
        rows = self.repository.list_inheritance(node_type, node_id)

        return [
            (
                self._read(row, "parent_type"),
                self._read(row, "parent_id")
            )
            for row in rows
        ]

    def _would_create_cycle(
        self, source_type, source_id, parent_type, parent_id
    ):
        # Adding source -> parent creates a cycle if parent
        # already reaches source by following inheritance edges.
        pending = [(parent_type, parent_id)]
        visited = set()
        source = (source_type, source_id)

        while pending:
            current = pending.pop()

            if current == source:
                return True

            if current in visited:
                continue

            visited.add(current)

            pending.extend(
                self._get_parents(current[0], current[1])
            )

        return False

    def add_inheritance(
        self, source_type, source_id, parent_type, parent_id
    ):
        self._validate_node(source_type, source_id)
        self._validate_node(parent_type, parent_id)

        if (source_type, source_id) == (parent_type, parent_id):
            raise AuthorizationCircularInheritanceError(
                "An entity cannot inherit from itself."
            )

        if self.repository.get_inheritance(
            source_type, source_id, parent_type, parent_id
        ):
            raise AuthorizationInheritanceError(
                "This inheritance relationship already exists."
            )

        if self._would_create_cycle(
            source_type, source_id, parent_type, parent_id
        ):
            raise AuthorizationCircularInheritanceError(
                "This relationship would create circular inheritance."
            )

        self.repository.add_inheritance(
            str(uuid.uuid4()),
            source_type,
            source_id,
            parent_type,
            parent_id,
            self._now()
        )

        return True

    def identity_inherits_from_identity(self, identity_id, parent_identity_id):
        return self.add_inheritance(
            "identity", identity_id, "identity", parent_identity_id
        )

    def identity_inherits_from_group(self, identity_id, group_id):
        return self.add_inheritance(
            "identity", identity_id, "group", group_id
        )

    def group_inherits_from_identity(self, group_id, identity_id):
        return self.add_inheritance(
            "group", group_id, "identity", identity_id
        )

    def group_inherits_from_group(self, group_id, parent_group_id):
        return self.add_inheritance(
            "group", group_id, "group", parent_group_id
        )

    def remove_inheritance(
        self, source_type, source_id, parent_type, parent_id
    ):
        self._validate_node(source_type, source_id)
        self._validate_node(parent_type, parent_id)

        if self.repository.get_inheritance(
            source_type, source_id, parent_type, parent_id
        ) is None:
            raise AuthorizationInheritanceError(
                "Inheritance relationship does not exist."
            )

        self.repository.remove_inheritance(
            source_type, source_id, parent_type, parent_id
        )

        return True

    def list_inherited_from(self, source_type, source_id):
        self._validate_node(source_type, source_id)

        return self.repository.list_inheritance(
            source_type, source_id
        )

    def list_all_relationships(self):
        return self.repository.list_all_inheritance()
