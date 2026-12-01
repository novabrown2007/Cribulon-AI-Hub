
import unittest

from ..configuration.TestConfiguration import TestConfiguration
from ..environment.TestEnvironment import TestEnvironment


class TestCase(unittest.TestCase):
    """Base class providing isolated resources for each test."""

    test_configuration = TestConfiguration()

    def setUp(self):
        super().setUp()

        configuration = self.test_configuration

        self.environment = TestEnvironment(
            directory_prefix=configuration.temporary_directory_prefix,
            database_filename=configuration.database_filename
        )

        self.environment.start()

        self.database = self.environment.create_database()

        self.connection = self.database.connection

        self.addCleanup(self._cleanup_test_environment)

    def _cleanup_test_environment(self):
        if hasattr(self, "environment"):
            self.environment.cleanup()

    def create_temporary_database(self, filename=None):
        """Create an additional database isolated to this test."""

        return self.environment.create_database(filename)

    def create_temporary_directory(self, name):
        """Create a directory inside this test's temporary environment."""

        return self.environment.create_directory(name)

    def register_resource(self, resource, cleanup=None):
        """Register an additional resource for automatic cleanup."""

        return self.environment.resource_manager.register(
            resource,
            cleanup
        )

    def tearDown(self):
        super().tearDown()
