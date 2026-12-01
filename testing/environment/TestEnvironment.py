
import tempfile
from pathlib import Path

from ..environment.ResourceManager import ResourceManager
from ..database.TemporaryDatabase import TemporaryDatabase
from ..exceptions.TestExceptions import TestEnvironmentError


class TestEnvironment:
    """Creates and manages an isolated environment for a test."""

    def __init__(
        self,
        directory_prefix="cribulon_tests_",
        database_filename="test_database.db"
    ):
        self.directory_prefix = directory_prefix
        self.database_filename = database_filename

        self._temporary_directory = None
        self._root_path = None
        self._resource_manager = ResourceManager()
        self._databases = []
        self._closed = False

    @property
    def root_path(self):
        self._ensure_started()
        return self._root_path

    @property
    def resource_manager(self):
        return self._resource_manager

    @property
    def databases(self):
        return tuple(self._databases)

    @property
    def is_closed(self):
        return self._closed

    def start(self):
        if self._closed:
            raise TestEnvironmentError(
                "A closed test environment cannot be restarted."
            )

        if self._temporary_directory is not None:
            return self

        try:
            self._temporary_directory = tempfile.TemporaryDirectory(
                prefix=self.directory_prefix
            )

            self._root_path = Path(
                self._temporary_directory.name
            )

            return self

        except Exception as exc:
            raise TestEnvironmentError(
                "Could not create the temporary test environment."
            ) from exc

    def _ensure_started(self):
        if self._closed:
            raise TestEnvironmentError(
                "The test environment has already been closed."
            )

        if self._temporary_directory is None:
            self.start()

    def create_database(self, filename=None):
        self._ensure_started()

        if filename is None:
            filename = self.database_filename

        database_path = self._root_path / filename

        try:
            database = TemporaryDatabase(
                database_path=database_path
            )

            database.create()

            self._resource_manager.register(
                database,
                database.cleanup
            )

            self._databases.append(database)

            return database

        except Exception as exc:
            raise TestEnvironmentError(
                f"Could not create temporary database '{filename}'."
            ) from exc

    def create_directory(self, name):
        self._ensure_started()

        directory_path = self._root_path / name

        try:
            directory_path.mkdir(
                parents=True,
                exist_ok=False
            )

            return directory_path

        except Exception as exc:
            raise TestEnvironmentError(
                f"Could not create temporary directory '{name}'."
            ) from exc

    def cleanup(self):
        if self._closed:
            return

        resource_errors = self._resource_manager.cleanup()

        try:
            if self._temporary_directory is not None:
                self._temporary_directory.cleanup()

        except Exception as exc:
            resource_errors.append(exc)

        self._closed = True

        if resource_errors:
            raise ExceptionGroup(
                "Errors occurred while cleaning up the test environment.",
                resource_errors
            )

    def close(self):
        self.cleanup()

    def __enter__(self):
        return self.start()

    def __exit__(self, exc_type, exc_value, traceback):
        self.cleanup()
        return False
