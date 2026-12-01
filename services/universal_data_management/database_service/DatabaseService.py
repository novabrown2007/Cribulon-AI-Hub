
import sqlite3
from pathlib import Path


class DatabaseService:

    def __init__(self, database_path="database_service/platform.db"):
        self.database_path = Path(database_path)
        self.connection = None

        self._create_directory()
        self.connect()

    def _create_directory(self):
        """Create the database directory if it doesn't exist."""

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    def connect(self):
        """Establish a connection to the SQLite database."""

        if self.connection is not None:
            return self.connection

        try:
            self.connection = sqlite3.connect(
                self.database_path,
                timeout=30
            )

            # Return rows that can be accessed by column name.
            self.connection.row_factory = sqlite3.Row

            # Enable foreign key enforcement.
            self.connection.execute("PRAGMA foreign_keys = ON")

            # Configure database locking behavior.
            self.connection.execute("PRAGMA busy_timeout = 30000")

            return self.connection

        except sqlite3.Error:
            self.connection = None
            raise

    def get_connection(self):
        """Return the active database connection."""

        if self.connection is None:
            return self.connect()

        return self.connection

    def close(self):
        """Close the active database connection."""

        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def reconnect(self):
        """Close and re-establish the database connection."""

        self.close()
        return self.connect()

    def is_connected(self):
        """Check whether the database connection is usable."""

        if self.connection is None:
            return False

        try:
            self.connection.execute("SELECT 1")
            return True

        except sqlite3.Error:
            return False

    def get_database_path(self):
        """Return the database file location."""

        return str(self.database_path)

    def __enter__(self):
        """Allow DatabaseService to be used with a with statement."""

        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """Close the connection when leaving the context."""

        self.close()
