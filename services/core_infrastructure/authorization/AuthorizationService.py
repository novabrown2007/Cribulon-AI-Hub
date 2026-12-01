
import uuid
from collections import deque

from .AuthorizationExceptions import (
    AuthorizationError,
    AuthorizationIdentityError
)

from .storage.AuthorizationRepository import AuthorizationRepository
from .groups.GroupManager import GroupManager
from .permissions.PermissionManager import PermissionManager
from .inheritance.InheritanceManager import InheritanceManager


class AuthorizationService:
    """
    Universal authorization service.

    This service defines and evaluates permissions.
    It does not authenticate users or enforce access itself.
    """

    def __init__(self, database_manager, identity_service):
        if not callable(getattr(identity_service, "get_identity", None)):
            raise AuthorizationIdentityError(
                "Identity service must provide get_identity(identity_id)."
            )

        self.repository = AuthorizationRepository(database_manager)

        self.groups = GroupManager(
            self.repository,
            identity_service
        )

        self.permissions = PermissionManager(
            self.repository,
            self.groups
        )

        self.inheritance = InheritanceManager(
            self.repository,
            self.groups
        )

        self.identity_service = identity_service

    @staticmethod
    def _read(record, field):
        if record is None:
            return None

        try:
            return record[field]
        except (KeyError, IndexError, TypeError):
            return getattr(record, field, None)

    def _validate_identity(self, identity_id):
        try:
            parsed = uuid.UUID(str(identity_id))
            valid = (
                parsed.version == 4
                and str(parsed) == str(identity_id)
            )
        except (ValueError, TypeError, AttributeError):
            valid = False

        if not valid:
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

    def _group_is_active(self, group_id):
        group = self.repository.get_group(group_id)

        return (
            group is not None
            and bool(self._read(group, "is_active"))
        )

    def _collect_permission_sources(self, identity_id):
        """
        Return every active identity/group whose grants apply.

        Membership:
            A group contains an identity or another group.

        Inheritance:
            A node explicitly inherits from another node.

        Both relationships are directional.
        """

        pending = deque([("identity", identity_id)])
        visited = set()

        while pending:
            node_type, node_id = pending.popleft()
            node = (node_type, node_id)

            if node in visited:
                continue

            visited.add(node)

            # Inactive groups cannot contribute permissions.
            if node_type == "group":
                if not self._group_is_active(node_id):
                    continue

            # Inherited identities must also exist and be active.
            # The original identity was already validated by the
            # public permission-checking methods.
            elif node_type == "identity" and node_id != identity_id:
                try:
                    inherited_identity = (
                        self.identity_service.get_identity(node_id)
                    )
                except Exception:
                    inherited_identity = None

                if (
                    inherited_identity is None
                    or not self._read(inherited_identity, "is_active")
                ):
                    continue

            yield node_type, node_id

            # -------------------------------------------------
            # Explicit inheritance
            # -------------------------------------------------
            # A source receives permissions from its parent.
            # Permissions do not flow in the reverse direction.

            for relationship in self.repository.list_inheritance(
                node_type, node_id
            ):
                parent_type = self._read(
                    relationship, "parent_type"
                )

                parent_id = self._read(
                    relationship, "parent_id"
                )

                pending.append((parent_type, parent_id))

            # -------------------------------------------------
            # Group membership
            # -------------------------------------------------
            # An identity or nested group receives permissions
            # from every active group that contains it.

            if node_type == "identity":
                memberships = self.repository.list_identity_groups(
                    node_id
                )
            else:
                memberships = (
                    self.repository.list_groups_containing_group(
                        node_id
                    )
                )

            for group in memberships:
                pending.append((
                    "group",
                    self._read(group, "group_id")
                ))

    def _permission_matches(self, granted_name, requested_name):
        return (
            granted_name == requested_name
            or granted_name == "*"
        )

    @staticmethod
    def _resource_matches(granted_resource, requested_resource):
        if granted_resource is None or granted_resource == "*":
            return True

        return granted_resource == requested_resource

    def check_permission(
        self, identity_id, permission_name, resource=None
    ):
        """
        Return True if allowed, False if denied.

        Any applicable Deny overrides all applicable Allows.
        """

        self._validate_identity(identity_id)

        if (
            not isinstance(permission_name, str)
            or not permission_name.strip()
        ):
            raise AuthorizationError(
                "Permission name must not be empty."
            )

        permission_name = permission_name.strip()

        if resource is not None:
            if not isinstance(resource, str) or not resource.strip():
                raise AuthorizationError(
                    "Resource must be a non-empty string or None."
                )

            resource = resource.strip()

        sources = list(
            self._collect_permission_sources(identity_id)
        )

        applicable_effects = set()

        for target_type, target_id in sources:
            grants = self.repository.list_grants(
                target_type,
                target_id
            )

            for grant in grants:
                granted_name = self._read(
                    grant, "permission_name"
                )

                granted_resource = self._read(
                    grant, "resource"
                )

                if not self._permission_matches(
                    granted_name, permission_name
                ):
                    continue

                if not self._resource_matches(
                    granted_resource, resource
                ):
                    continue

                applicable_effects.add(
                    self._read(grant, "effect")
                )

        if "deny" in applicable_effects:
            return False

        return "allow" in applicable_effects

    def explain_permission(
        self, identity_id, permission_name, resource=None
    ):
        """
        Return an inspectable explanation of the decision.
        """

        self._validate_identity(identity_id)

        if (
            not isinstance(permission_name, str)
            or not permission_name.strip()
        ):
            raise AuthorizationError(
                "Permission name must not be empty."
            )

        permission_name = permission_name.strip()

        if resource is not None:
            if not isinstance(resource, str) or not resource.strip():
                raise AuthorizationError(
                    "Resource must be a non-empty string or None."
                )

            resource = resource.strip()

        sources = list(
            self._collect_permission_sources(identity_id)
        )

        matching_grants = []

        for target_type, target_id in sources:
            for grant in self.repository.list_grants(
                target_type, target_id
            ):
                granted_name = self._read(
                    grant, "permission_name"
                )

                granted_resource = self._read(
                    grant, "resource"
                )

                if not self._permission_matches(
                    granted_name, permission_name
                ):
                    continue

                if not self._resource_matches(
                    granted_resource, resource
                ):
                    continue

                matching_grants.append({
                    "source_type": target_type,
                    "source_id": target_id,
                    "permission": granted_name,
                    "effect": self._read(grant, "effect"),
                    "resource": granted_resource
                })

        effects = {
            grant["effect"] for grant in matching_grants
        }

        if "deny" in effects:
            decision = "deny"
        elif "allow" in effects:
            decision = "allow"
        else:
            decision = "deny"

        return {
            "identity_id": identity_id,
            "permission": permission_name,
            "resource": resource,
            "decision": decision,
            "allowed": decision == "allow",
            "sources": [
                {"type": node_type, "id": node_id}
                for node_type, node_id in sources
            ],
            "matching_grants": matching_grants
        }

    def get_effective_permissions(self, identity_id):
        """
        Return effective permission decisions for an identity.

        This is an unscoped summary. Resource-specific permissions
        should be evaluated with check_permission() and a resource.
        """

        self._validate_identity(identity_id)

        sources = list(
            self._collect_permission_sources(identity_id)
        )

        permission_names = set()

        for target_type, target_id in sources:
            grants = self.repository.list_grants(
                target_type, target_id
            )

            for grant in grants:
                permission_names.add(
                    self._read(grant, "permission_name")
                )

        results = {}

        for name in sorted(permission_names):
            if name == "*":
                continue

            results[name] = self.check_permission(
                identity_id, name
            )

        return results

    # ---------------------------------------------------------
    # Convenience access to the independent managers
    # ---------------------------------------------------------

    def create_group(self, name, description="", metadata=None):
        return self.groups.create_group(
            name, description, metadata
        )

    def create_permission(self, name, description=""):
        return self.permissions.create_permission(
            name, description
        )

    def grant_permission(
        self,
        target_type,
        target_id,
        permission_name,
        effect="allow",
        resource=None
    ):
        return self.permissions.grant(
            target_type,
            target_id,
            permission_name,
            effect,
            resource
        )

    def inherit_from(
        self, source_type, source_id, parent_type, parent_id
    ):
        return self.inheritance.add_inheritance(
            source_type, source_id, parent_type, parent_id
        )
