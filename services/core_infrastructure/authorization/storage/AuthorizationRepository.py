
from ..AuthorizationExceptions import AuthorizationRepositoryError


class AuthorizationRepository:
    """
    SQLite persistence for groups, memberships, permissions,
    permission assignments, and inheritance relationships.
    """

    def __init__(self, database_manager):
        self.database_manager = database_manager
        self._initialize_tables()

    def _execute(self, query, parameters=()):
        try:
            return self.database_manager.execute(query, parameters)
        except Exception as exc:
            raise AuthorizationRepositoryError(
                "Authorization database operation failed."
            ) from exc

    def _fetch_one(self, query, parameters=()):
        try:
            return self.database_manager.fetch_one(query, parameters)
        except Exception as exc:
            raise AuthorizationRepositoryError(
                "Authorization database read failed."
            ) from exc

    def _fetch_all(self, query, parameters=()):
        try:
            return self.database_manager.fetch_all(query, parameters)
        except Exception as exc:
            raise AuthorizationRepositoryError(
                "Authorization database read failed."
            ) from exc

    def _initialize_tables(self):
        self._execute("""
            CREATE TABLE IF NOT EXISTS authorization_groups (
                group_id TEXT PRIMARY KEY,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                metadata TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
            )
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authorization_group_memberships (
                membership_id TEXT PRIMARY KEY,
                group_id TEXT NOT NULL,
                member_type TEXT NOT NULL,
                member_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(group_id, member_type, member_id),
                CHECK(member_type IN ('identity', 'group')),
                CHECK(group_id != member_id)
            )
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_membership_group
            ON authorization_group_memberships(group_id)
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_membership_member
            ON authorization_group_memberships(member_type, member_id)
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authorization_permissions (
                permission_id TEXT PRIMARY KEY,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authorization_permission_grants (
                grant_id TEXT PRIMARY KEY,
                target_type TEXT NOT NULL,
                target_id TEXT NOT NULL,
                permission_id TEXT NOT NULL,
                effect TEXT NOT NULL,
                resource TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(
                    target_type,
                    target_id,
                    permission_id,
                    effect,
                    resource
                ),
                CHECK(target_type IN ('identity', 'group')),
                CHECK(effect IN ('allow', 'deny')),
                FOREIGN KEY(permission_id)
                    REFERENCES authorization_permissions(permission_id)
                    ON DELETE CASCADE
            )
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_grants_target
            ON authorization_permission_grants(target_type, target_id)
        """)

        self._execute("""
            CREATE TABLE IF NOT EXISTS authorization_inheritance (
                inheritance_id TEXT PRIMARY KEY,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL,
                parent_type TEXT NOT NULL,
                parent_id TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(source_type, source_id, parent_type, parent_id),
                CHECK(source_type IN ('identity', 'group')),
                CHECK(parent_type IN ('identity', 'group')),
                CHECK(
                    NOT (
                        source_type = parent_type
                        AND source_id = parent_id
                    )
                )
            )
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_inheritance_source
            ON authorization_inheritance(source_type, source_id)
        """)

        self._execute("""
            CREATE INDEX IF NOT EXISTS idx_auth_inheritance_parent
            ON authorization_inheritance(parent_type, parent_id)
        """)

    # ---------------------------------------------------------
    # Groups
    # ---------------------------------------------------------

    def create_group(
        self, group_id, name, description, metadata, timestamp
    ):
        self._execute("""
            INSERT INTO authorization_groups (
                group_id, name, description, metadata,
                created_at, updated_at, is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, 1)
        """, (
            group_id, name, description, metadata,
            timestamp, timestamp
        ))

    def get_group(self, group_id):
        return self._fetch_one("""
            SELECT * FROM authorization_groups
            WHERE group_id = ?
        """, (group_id,))

    def get_group_by_name(self, name):
        return self._fetch_one("""
            SELECT * FROM authorization_groups
            WHERE name = ?
        """, (name,))

    def list_groups(self, include_inactive=False):
        if include_inactive:
            return self._fetch_all("""
                SELECT * FROM authorization_groups
                ORDER BY name
            """)

        return self._fetch_all("""
            SELECT * FROM authorization_groups
            WHERE is_active = 1
            ORDER BY name
        """)

    def update_group(
        self, group_id, name, description, metadata, timestamp
    ):
        self._execute("""
            UPDATE authorization_groups
            SET name = ?,
                description = ?,
                metadata = ?,
                updated_at = ?
            WHERE group_id = ?
        """, (name, description, metadata, timestamp, group_id))

    def set_group_active(self, group_id, is_active, timestamp):
        self._execute("""
            UPDATE authorization_groups
            SET is_active = ?, updated_at = ?
            WHERE group_id = ?
        """, (int(is_active), timestamp, group_id))

    def delete_group(self, group_id):
        self._execute("""
            DELETE FROM authorization_groups
            WHERE group_id = ?
        """, (group_id,))

        self._execute("""
            DELETE FROM authorization_group_memberships
            WHERE group_id = ?
               OR (member_type = 'group' AND member_id = ?)
        """, (group_id, group_id))

        self._execute("""
            DELETE FROM authorization_permission_grants
            WHERE target_type = 'group' AND target_id = ?
        """, (group_id,))

        self._execute("""
            DELETE FROM authorization_inheritance
            WHERE (source_type = 'group' AND source_id = ?)
               OR (parent_type = 'group' AND parent_id = ?)
        """, (group_id, group_id))

    # ---------------------------------------------------------
    # Group memberships
    # ---------------------------------------------------------

    def add_membership(
        self, membership_id, group_id, member_type, member_id, timestamp
    ):
        self._execute("""
            INSERT INTO authorization_group_memberships (
                membership_id, group_id, member_type,
                member_id, created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            membership_id, group_id, member_type, member_id, timestamp
        ))

    def remove_membership(self, group_id, member_type, member_id):
        self._execute("""
            DELETE FROM authorization_group_memberships
            WHERE group_id = ?
              AND member_type = ?
              AND member_id = ?
        """, (group_id, member_type, member_id))

    def get_membership(self, group_id, member_type, member_id):
        return self._fetch_one("""
            SELECT * FROM authorization_group_memberships
            WHERE group_id = ?
              AND member_type = ?
              AND member_id = ?
        """, (group_id, member_type, member_id))

    def list_group_members(self, group_id):
        return self._fetch_all("""
            SELECT * FROM authorization_group_memberships
            WHERE group_id = ?
            ORDER BY member_type, member_id
        """, (group_id,))

    def list_identity_groups(self, identity_id):
        return self._fetch_all("""
            SELECT g.*
            FROM authorization_groups g
            JOIN authorization_group_memberships m
              ON m.group_id = g.group_id
            WHERE m.member_type = 'identity'
              AND m.member_id = ?
              AND g.is_active = 1
            ORDER BY g.name
        """, (identity_id,))

    def list_groups_containing_group(self, group_id):
        """
        Return active groups that contain the specified group.

        This supports nested group membership. If group A is a
        member of group B, permissions assigned to B also apply
        to members of A.
        """
        return self._fetch_all("""
            SELECT g.*
            FROM authorization_groups g
            JOIN authorization_group_memberships m
              ON m.group_id = g.group_id
            WHERE m.member_type = 'group'
              AND m.member_id = ?
              AND g.is_active = 1
            ORDER BY g.name
        """, (group_id,))

    # ---------------------------------------------------------
    # Permission definitions
    # ---------------------------------------------------------

    def create_permission(
        self, permission_id, name, description, timestamp
    ):
        self._execute("""
            INSERT INTO authorization_permissions (
                permission_id, name, description, created_at
            )
            VALUES (?, ?, ?, ?)
        """, (permission_id, name, description, timestamp))

    def get_permission(self, permission_id):
        return self._fetch_one("""
            SELECT * FROM authorization_permissions
            WHERE permission_id = ?
        """, (permission_id,))

    def get_permission_by_name(self, name):
        return self._fetch_one("""
            SELECT * FROM authorization_permissions
            WHERE name = ?
        """, (name,))

    def list_permissions(self):
        return self._fetch_all("""
            SELECT * FROM authorization_permissions
            ORDER BY name
        """)

    def delete_permission(self, permission_id):
        self._execute("""
            DELETE FROM authorization_permissions
            WHERE permission_id = ?
        """, (permission_id,))

    # ---------------------------------------------------------
    # Permission grants
    # ---------------------------------------------------------

    def create_grant(
        self,
        grant_id,
        target_type,
        target_id,
        permission_id,
        effect,
        resource,
        timestamp
    ):
        self._execute("""
            INSERT INTO authorization_permission_grants (
                grant_id, target_type, target_id, permission_id,
                effect, resource, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            grant_id, target_type, target_id, permission_id,
            effect, resource, timestamp
        ))

    def get_grant(
        self, target_type, target_id, permission_id, effect, resource
    ):
        return self._fetch_one("""
            SELECT * FROM authorization_permission_grants
            WHERE target_type = ?
              AND target_id = ?
              AND permission_id = ?
              AND effect = ?
              AND resource IS ?
        """, (
            target_type, target_id, permission_id, effect, resource
        ))

    def list_grants(self, target_type, target_id):
        return self._fetch_all("""
            SELECT g.*, p.name AS permission_name
            FROM authorization_permission_grants g
            JOIN authorization_permissions p
              ON p.permission_id = g.permission_id
            WHERE g.target_type = ?
              AND g.target_id = ?
            ORDER BY p.name
        """, (target_type, target_id))

    def remove_grant(
        self, target_type, target_id, permission_id, effect, resource
    ):
        self._execute("""
            DELETE FROM authorization_permission_grants
            WHERE target_type = ?
              AND target_id = ?
              AND permission_id = ?
              AND effect = ?
              AND resource IS ?
        """, (
            target_type, target_id, permission_id, effect, resource
        ))

    # ---------------------------------------------------------
    # Explicit inheritance
    # ---------------------------------------------------------

    def add_inheritance(
        self,
        inheritance_id,
        source_type,
        source_id,
        parent_type,
        parent_id,
        timestamp
    ):
        self._execute("""
            INSERT INTO authorization_inheritance (
                inheritance_id, source_type, source_id,
                parent_type, parent_id, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            inheritance_id, source_type, source_id,
            parent_type, parent_id, timestamp
        ))

    def remove_inheritance(
        self, source_type, source_id, parent_type, parent_id
    ):
        self._execute("""
            DELETE FROM authorization_inheritance
            WHERE source_type = ?
              AND source_id = ?
              AND parent_type = ?
              AND parent_id = ?
        """, (source_type, source_id, parent_type, parent_id))

    def get_inheritance(
        self, source_type, source_id, parent_type, parent_id
    ):
        return self._fetch_one("""
            SELECT * FROM authorization_inheritance
            WHERE source_type = ?
              AND source_id = ?
              AND parent_type = ?
              AND parent_id = ?
        """, (source_type, source_id, parent_type, parent_id))

    def list_inheritance(self, source_type, source_id):
        return self._fetch_all("""
            SELECT * FROM authorization_inheritance
            WHERE source_type = ? AND source_id = ?
            ORDER BY parent_type, parent_id
        """, (source_type, source_id))

    def list_all_inheritance(self):
        return self._fetch_all("""
            SELECT * FROM authorization_inheritance
        """)
