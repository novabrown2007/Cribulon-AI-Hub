
import json
import uuid

from datetime import datetime, timezone

from ..IdentityExceptions import (
    IdentityRepositoryError,
    IdentityNotFoundError
)


class IdentityRepository:
    TABLE_NAME = "identities"

    def __init__(self, database_manager):
        if database_manager is None:
            raise ValueError("Database manager is required.")

        self.database = database_manager
        self._initialize_table()

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _serialize(row):
        if row is None:
            return None

        return {
            "identity_id": row["identity_id"],
            "display_name": row["display_name"],
            "identity_type": row["identity_type"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "is_active": bool(row["is_active"]),
            "metadata": json.loads(row["metadata"])
        }

    def _initialize_table(self):
        try:
            self.database.execute("""
                CREATE TABLE IF NOT EXISTS identities (
                    identity_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    identity_type TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1,
                    metadata TEXT NOT NULL DEFAULT '{}'
                )
            """)

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not initialize identity storage."
            ) from exc

    def create(self, identity):
        try:
            self.database.execute(
                """
                INSERT INTO identities (
                    identity_id,
                    display_name,
                    identity_type,
                    created_at,
                    updated_at,
                    is_active,
                    metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    identity["identity_id"],
                    identity["display_name"],
                    identity["identity_type"],
                    identity["created_at"],
                    identity["updated_at"],
                    int(identity["is_active"]),
                    json.dumps(identity["metadata"])
                )
            )

            return self.get(identity["identity_id"])

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not create identity record."
            ) from exc

    def get(self, identity_id):
        try:
            row = self.database.fetch_one(
                """
                SELECT *
                FROM identities
                WHERE identity_id = ?
                """,
                (identity_id,)
            )

            if row is None:
                raise IdentityNotFoundError(
                    "Identity does not exist."
                )

            return self._serialize(row)

        except IdentityNotFoundError:
            raise

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not retrieve identity."
            ) from exc

    def update(self, identity_id, updates):
        allowed_fields = {
            "display_name",
            "identity_type",
            "is_active",
            "metadata"
        }

        if not updates or not set(updates).issubset(allowed_fields):
            raise IdentityRepositoryError(
                "Invalid identity update fields."
            )

        try:
            assignments = []
            parameters = []

            for field, value in updates.items():
                if field == "metadata":
                    value = json.dumps(value)

                elif field == "is_active":
                    value = int(value)

                assignments.append(f"{field} = ?")
                parameters.append(value)

            assignments.append("updated_at = ?")
            parameters.append(self._now())
            parameters.append(identity_id)

            self.database.execute(
                f"""
                UPDATE identities
                SET {", ".join(assignments)}
                WHERE identity_id = ?
                """,
                tuple(parameters)
            )

            return self.get(identity_id)

        except IdentityNotFoundError:
            raise

        except IdentityRepositoryError:
            raise

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not update identity."
            ) from exc

    def delete(self, identity_id):
        try:
            self.database.execute(
                """
                DELETE FROM identities
                WHERE identity_id = ?
                """,
                (identity_id,)
            )

            return True

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not delete identity."
            ) from exc

    def exists(self, identity_id):
        try:
            row = self.database.fetch_one(
                """
                SELECT 1
                FROM identities
                WHERE identity_id = ?
                """,
                (identity_id,)
            )

            return row is not None

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not check identity existence."
            ) from exc

    def list_all(self, include_inactive=True):
        try:
            if include_inactive:
                rows = self.database.fetch_all(
                    "SELECT * FROM identities ORDER BY created_at"
                )
            else:
                rows = self.database.fetch_all(
                    """
                    SELECT *
                    FROM identities
                    WHERE is_active = 1
                    ORDER BY created_at
                    """
                )

            return [
                self._serialize(row)
                for row in rows
            ]

        except Exception as exc:
            raise IdentityRepositoryError(
                "Could not list identities."
            ) from exc

    @staticmethod
    def generate_identity_id():
        return str(uuid.uuid4())
