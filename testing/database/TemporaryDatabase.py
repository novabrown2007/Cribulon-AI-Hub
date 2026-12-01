
import sqlite3
from pathlib import Path

from ..exceptions.TestExceptions import TemporaryDatabaseError


class TemporaryDatabase:
    """Creates and manages an isolated temporary SQLite database."""

    def __init__(self, database_path):
        self.database_path = Path(database_path).resolve()

        self._connection = None
        self._created = False
        self._closed = False

    @property
    def path(self):
        return self.database_path

    @property
    def is_created(self):
        return self._created

    @property
    def is_connected(self):
        return self._connection is not None

    @property
    def connection(self):
        if self._connection is None:
            return self.connect()

        return self._connection

    def create(self):
        if self._closed:
            raise TemporaryDatabaseError(
                "A cleaned-up database cannot be recreated."
            )

        if self._created:
            return self

        try:
            self.database_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            connection = sqlite3.connect(
                str(self.database_path)
            )

            connection.execute("PRAGMA foreign_keys = ON")
            connection.close()

            self._created = True

            return self

        except Exception as exc:
            raise TemporaryDatabaseError(
                "Could not create the temporary database."
            ) from exc

    def connect(self):
        if self._closed:
            raise TemporaryDatabaseError(
                "Cannot connect to a cleaned-up database."
            )

        if not self._created:
            self.create()

        if self._connection is not None:
            return self._connection

        try:
            self._connection = sqlite3.connect(
                str(self.database_path)
            )

            self._connection.row_factory = sqlite3.Row

            self._connection.execute(
                "PRAGMA foreign_keys = ON"
            )

            return self._connection

        except Exception as exc:
            raise TemporaryDatabaseError(
                "Could not connect to the temporary database."
            ) from exc

    def execute(self, query, parameters=()):
        try:
            return self.connection.execute(
                query,
                parameters
            )

        except Exception as exc:
            raise TemporaryDatabaseError(
                "Could not execute the database query."
            ) from exc

    def fetch_one(self, query, parameters=()):
        return self.execute(
            query,
            parameters
        ).fetchone()

    def fetch_all(self, query, parameters=()):
        return self.execute(
            query,
            parameters
        ).fetchall()

    def commit(self):
        try:
            self.connection.commit()

        except Exception as exc:
            raise TemporaryDatabaseError(
                "Could not commit the database transaction."
            ) from exc

    def rollback(self):
        try:
            self.connection.rollback()

        except Exception as exc:
            raise TemporaryDatabaseError(
                "Could not roll back the database transaction."
            ) from exc

    def close_connection(self):
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def cleanup(self):
        if self._closed:
            return

        errors = []

        try:
            self.close_connection()
        except Exception as exc:
            errors.append(exc)

        try:
            if self.database_path.exists():
                self.database_path.unlink()

        except Exception as exc:
            errors.append(exc)

        self._closed = True

        if errors:
            raise ExceptionGroup(
                "Temporary database cleanup failed.",
                errors
            )

    def close(self):
        self.cleanup()

    def __enter__(self):
        self.create()
        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.cleanup()
        return False
