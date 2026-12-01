
import re
import sqlite3

from .DatabaseExceptions import (
    DatabaseServiceError,
    DatabaseQueryError,
    DatabaseTableError,
    DatabaseTransactionError
)


class DatabaseManager:

    def __init__(self, database_service):
        self.database_service = database_service
        self.connection = database_service.get_connection()

    # --------------------------------------------------
    # INTERNAL HELPERS
    # --------------------------------------------------

    def _validate_identifier(self, identifier):
        """Validate SQL table and column names."""

        if not isinstance(identifier, str):
            raise DatabaseTableError(
                "SQL identifier must be a string."
            )

        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", identifier):
            raise DatabaseTableError(
                f"Invalid SQL identifier: {identifier}"
            )

        return identifier

    def _get_connection(self):
        """Retrieve the active database connection."""

        self.connection = self.database_service.get_connection()
        return self.connection

    def _execute_internal(self, query, parameters=()):
        """Execute SQL and wrap SQLite errors."""

        try:
            connection = self._get_connection()
            return connection.execute(query, parameters)

        except sqlite3.Error as error:
            raise DatabaseQueryError(str(error)) from error

    def _normalize_columns(self, columns):
        """Accept either a dictionary or a list of column definitions."""

        if isinstance(columns, dict):
            definitions = columns.items()

        elif isinstance(columns, (list, tuple)):
            definitions = []

            for definition in columns:
                if not isinstance(definition, str):
                    raise DatabaseTableError(
                        "Column definitions must be strings."
                    )

                parts = definition.strip().split(maxsplit=1)

                if len(parts) != 2:
                    raise DatabaseTableError(
                        f"Invalid column definition: {definition}"
                    )

                definitions.append((parts[0], parts[1]))

        else:
            raise DatabaseTableError(
                "Columns must be provided as a dictionary or list."
            )

        if not definitions:
            raise DatabaseTableError(
                "A table must contain at least one column."
            )

        normalized = []
        seen_names = set()

        for column_name, definition in definitions:
            self._validate_identifier(column_name)

            if column_name.lower() in seen_names:
                raise DatabaseTableError(
                    f"Duplicate column name: {column_name}"
                )

            seen_names.add(column_name.lower())

            if not isinstance(definition, str) or not definition.strip():
                raise DatabaseTableError(
                    f"Invalid definition for column: {column_name}"
                )

            normalized.append(
                f'"{column_name}" {definition.strip()}'
            )

        return normalized

    # --------------------------------------------------
    # TABLE MANAGEMENT
    # --------------------------------------------------

    def create_table(self, table_name, columns):
        """Create a single database table."""

        self._validate_identifier(table_name)

        if self.table_exists(table_name):
            raise DatabaseTableError(
                f"Table already exists: {table_name}"
            )

        definitions = self._normalize_columns(columns)

        connection = self._get_connection()
        transaction_was_active = connection.in_transaction

        try:
            query = (
                f'CREATE TABLE "{table_name}" '
                f'({", ".join(definitions)})'
            )

            self._execute_internal(query)

            if not transaction_was_active:
                connection.commit()

            return True

        except DatabaseServiceError:
            if not transaction_was_active:
                connection.rollback()
            raise

    def create_tables(self, tables):
        """Create multiple tables in one transaction."""

        if not isinstance(tables, dict) or not tables:
            raise DatabaseTableError(
                "At least one table definition is required."
            )

        connection = self._get_connection()

        if connection.in_transaction:
            raise DatabaseTransactionError(
                "Cannot create multiple tables while another transaction is active."
            )

        try:
            connection.execute("BEGIN")

            for table_name, columns in tables.items():
                self.create_table_without_commit(
                    table_name,
                    columns
                )

            connection.commit()
            return True

        except Exception as error:
            connection.rollback()

            if isinstance(error, DatabaseServiceError):
                raise

            raise DatabaseTableError(str(error)) from error

    def create_table_without_commit(self, table_name, columns):
        """Create a table without committing the current transaction."""

        self._validate_identifier(table_name)

        if self.table_exists(table_name):
            raise DatabaseTableError(
                f"Table already exists: {table_name}"
            )

        definitions = self._normalize_columns(columns)

        query = (
            f'CREATE TABLE "{table_name}" '
            f'({", ".join(definitions)})'
        )

        self._execute_internal(query)

        return True

    def drop_table(self, table_name):
        """Delete a database table."""

        self._validate_identifier(table_name)

        connection = self._get_connection()
        transaction_was_active = connection.in_transaction

        try:
            self._execute_internal(
                f'DROP TABLE IF EXISTS "{table_name}"'
            )

            if not transaction_was_active:
                connection.commit()

            return True

        except DatabaseServiceError:
            if not transaction_was_active:
                connection.rollback()
            raise

    def drop_tables(self, table_names):
        """Delete multiple tables in one transaction."""

        if not isinstance(table_names, (list, tuple)) or not table_names:
            raise DatabaseTableError(
                "A list of table names is required."
            )

        connection = self._get_connection()

        if connection.in_transaction:
            raise DatabaseTransactionError(
                "Cannot drop multiple tables while another transaction is active."
            )

        try:
            connection.execute("BEGIN")

            for table_name in table_names:
                self._validate_identifier(table_name)

                connection.execute(
                    f'DROP TABLE IF EXISTS "{table_name}"'
                )

            connection.commit()
            return True

        except Exception as error:
            connection.rollback()

            if isinstance(error, DatabaseServiceError):
                raise

            raise DatabaseTableError(str(error)) from error

    def table_exists(self, table_name):
        """Check whether a table exists."""

        self._validate_identifier(table_name)

        result = self.fetch_one(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = ?
            AND name = ?
            """,
            ("table", table_name)
        )

        return result is not None

    def get_tables(self):
        """Return all user-created database tables."""

        results = self.fetch_all(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = ?
            AND name NOT LIKE ?
            ORDER BY name
            """,
            ("table", "sqlite_%")
        )

        return [row["name"] for row in results]

    def get_columns(self, table_name):
        """Return information about a table's columns."""

        self._validate_identifier(table_name)

        if not self.table_exists(table_name):
            raise DatabaseTableError(
                f"Table does not exist: {table_name}"
            )

        results = self.fetch_all(
            f'PRAGMA table_info("{table_name}")'
        )

        return [dict(row) for row in results]

    # --------------------------------------------------
    # QUERY EXECUTION
    # --------------------------------------------------

    def execute(self, query, parameters=()):
        """Execute SQL while respecting active transactions."""

        connection = self._get_connection()
        transaction_was_active = connection.in_transaction

        try:
            cursor = self._execute_internal(query, parameters)

            if not transaction_was_active:
                connection.commit()

            return cursor

        except DatabaseServiceError:
            if not transaction_was_active:
                connection.rollback()
            raise

    def execute_many(self, query, parameter_sets):
        """Execute a SQL statement with multiple parameter sets."""

        connection = self._get_connection()
        transaction_was_active = connection.in_transaction

        try:
            if not transaction_was_active:
                connection.execute("BEGIN")

            cursor = connection.executemany(
                query,
                parameter_sets
            )

            if not transaction_was_active:
                connection.commit()

            return cursor

        except sqlite3.Error as error:
            if not transaction_was_active:
                connection.rollback()

            raise DatabaseQueryError(str(error)) from error

        except Exception:
            if not transaction_was_active:
                connection.rollback()
            raise

    def fetch_one(self, query, parameters=()):
        """Retrieve one database record."""

        cursor = self._execute_internal(query, parameters)
        return cursor.fetchone()

    def fetch_all(self, query, parameters=()):
        """Retrieve all matching database records."""

        cursor = self._execute_internal(query, parameters)
        return cursor.fetchall()

    # --------------------------------------------------
    # TRANSACTION MANAGEMENT
    # --------------------------------------------------

    def begin_transaction(self):
        """Begin a database transaction."""

        try:
            connection = self._get_connection()

            if connection.in_transaction:
                raise DatabaseTransactionError(
                    "A transaction is already active."
                )

            connection.execute("BEGIN")
            return True

        except sqlite3.Error as error:
            raise DatabaseTransactionError(str(error)) from error

    def commit(self):
        """Commit the current transaction."""

        try:
            connection = self._get_connection()
            connection.commit()
            return True

        except sqlite3.Error as error:
            raise DatabaseTransactionError(str(error)) from error

    def rollback(self):
        """Roll back the current transaction."""

        try:
            connection = self._get_connection()
            connection.rollback()
            return True

        except sqlite3.Error as error:
            raise DatabaseTransactionError(str(error)) from error
