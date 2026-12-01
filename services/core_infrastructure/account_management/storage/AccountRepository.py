
import json
import sqlite3
import uuid

from ..AccountExceptions import (
    AccountNotFoundError,
    AccountRepositoryError,
    DuplicateAccountError
)


class AccountRepository:
    """Handles persistent storage for account records."""

    def __init__(self, database_manager):
        if database_manager is None:
            raise AccountRepositoryError(
                "A DatabaseManager instance is required."
            )

        self.database_manager = database_manager
        self._create_table()

    def _create_table(self):
        try:
            self.database_manager.execute("""
                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    identity_id TEXT NOT NULL UNIQUE,
                    account_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    CHECK (
                        status IN (
                            'active',
                            'suspended',
                            'closed'
                        )
                    )
                )
            """)
        except Exception as exc:
            raise AccountRepositoryError(
                "Could not create the accounts table."
            ) from exc

    @staticmethod
    def _serialize_metadata(metadata):
        return json.dumps(
            metadata if metadata is not None else {},
            ensure_ascii=False,
            sort_keys=True
        )

    @staticmethod
    def _deserialize_record(record):
        if record is None:
            return None

        result = dict(record)

        try:
            result["metadata"] = json.loads(
                result.get("metadata", "{}")
            )
        except (TypeError, json.JSONDecodeError):
            result["metadata"] = {}

        return result

    @staticmethod
    def generate_account_id():
        return str(uuid.uuid4())

    def create(self, identity_id, account_type, created_at, metadata=None):
        account_id = self.generate_account_id()

        try:
            self.database_manager.execute(
                """
                INSERT INTO accounts (
                    account_id,
                    identity_id,
                    account_type,
                    status,
                    created_at,
                    updated_at,
                    metadata
                )
                VALUES (?, ?, ?, 'active', ?, ?, ?)
                """,
                (
                    account_id,
                    identity_id,
                    account_type,
                    created_at,
                    created_at,
                    self._serialize_metadata(metadata)
                )
            )

            return self.get(account_id)

        except sqlite3.IntegrityError as exc:
            if "identity_id" in str(exc).lower() or "unique" in str(exc).lower():
                raise DuplicateAccountError(
                    "An account already exists for this identity."
                ) from exc

            raise AccountRepositoryError(
                "The account could not be created because of a database constraint."
            ) from exc

        except AccountRepositoryError:
            raise

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not create the account."
            ) from exc

    def get(self, account_id):
        try:
            record = self.database_manager.fetch_one(
                """
                SELECT *
                FROM accounts
                WHERE account_id = ?
                """,
                (account_id,)
            )

            return self._deserialize_record(record)

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not retrieve the account."
            ) from exc

    def get_by_identity(self, identity_id):
        try:
            record = self.database_manager.fetch_one(
                """
                SELECT *
                FROM accounts
                WHERE identity_id = ?
                """,
                (identity_id,)
            )

            return self._deserialize_record(record)

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not retrieve the account for this identity."
            ) from exc

    def update(self, account_id, updates):
        if not updates:
            return self.get(account_id)

        allowed_fields = {
            "account_type",
            "metadata",
            "updated_at"
        }

        if not set(updates).issubset(allowed_fields):
            raise AccountRepositoryError(
                "One or more account fields cannot be updated."
            )

        values = dict(updates)

        if "metadata" in values:
            values["metadata"] = self._serialize_metadata(
                values["metadata"]
            )

        assignments = ", ".join(
            f"{field} = ?" for field in values
        )

        parameters = list(values.values())
        parameters.append(account_id)

        try:
            cursor = self.database_manager.execute(
                f"""
                UPDATE accounts
                SET {assignments}
                WHERE account_id = ?
                """,
                tuple(parameters)
            )

            if getattr(cursor, "rowcount", 1) == 0:
                raise AccountNotFoundError(
                    f"Account '{account_id}' was not found."
                )

            return self.get(account_id)

        except AccountNotFoundError:
            raise

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not update the account."
            ) from exc

    def update_status(self, account_id, status, updated_at):
        try:
            cursor = self.database_manager.execute(
                """
                UPDATE accounts
                SET status = ?, updated_at = ?
                WHERE account_id = ?
                """,
                (status, updated_at, account_id)
            )

            if getattr(cursor, "rowcount", 1) == 0:
                raise AccountNotFoundError(
                    f"Account '{account_id}' was not found."
                )

            return self.get(account_id)

        except AccountNotFoundError:
            raise

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not update the account status."
            ) from exc

    def delete(self, account_id):
        try:
            cursor = self.database_manager.execute(
                """
                DELETE FROM accounts
                WHERE account_id = ?
                """,
                (account_id,)
            )

            if getattr(cursor, "rowcount", 1) == 0:
                raise AccountNotFoundError(
                    f"Account '{account_id}' was not found."
                )

            return True

        except AccountNotFoundError:
            raise

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not delete the account."
            ) from exc

    def exists(self, account_id):
        try:
            record = self.database_manager.fetch_one(
                """
                SELECT 1
                FROM accounts
                WHERE account_id = ?
                """,
                (account_id,)
            )

            return record is not None

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not check whether the account exists."
            ) from exc

    def identity_has_account(self, identity_id):
        try:
            record = self.database_manager.fetch_one(
                """
                SELECT 1
                FROM accounts
                WHERE identity_id = ?
                """,
                (identity_id,)
            )

            return record is not None

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not check whether the identity has an account."
            ) from exc

    def list_all(self, status=None):
        try:
            if status is None:
                records = self.database_manager.fetch_all(
                    """
                    SELECT *
                    FROM accounts
                    ORDER BY created_at, account_id
                    """
                )
            else:
                records = self.database_manager.fetch_all(
                    """
                    SELECT *
                    FROM accounts
                    WHERE status = ?
                    ORDER BY created_at, account_id
                    """,
                    (status,)
                )

            return [
                self._deserialize_record(record)
                for record in records
            ]

        except Exception as exc:
            raise AccountRepositoryError(
                "Could not list accounts."
            ) from exc
