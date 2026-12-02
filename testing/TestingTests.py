import io
import sqlite3
import tempfile
import types
import unittest

from pathlib import Path

from .configuration.TestConfiguration import TestConfiguration
from .environment.ResourceManager import ResourceManager
from .environment.TestEnvironment import TestEnvironment
from .database.TemporaryDatabase import TemporaryDatabase
from .execution.TestCase import TestCase
from .execution.TestDiscovery import TestDiscovery
from .execution.TestRunner import TestRunner
from .reporting.TestReporter import TestReporter
from .exceptions.TestExceptions import (
    TestConfigurationError,
    TemporaryDatabaseError,
    TestEnvironmentError,
    TestDiscoveryError
)


class ResourceManagerTests(TestCase):

    def test_initial_state(self):
        manager = ResourceManager()

        self.assertEqual(manager.resource_count, 0)
        self.assertFalse(manager.is_closed)

    def test_register_resource(self):
        manager = ResourceManager()
        resource = io.StringIO()

        manager.register(resource)

        self.assertEqual(manager.resource_count, 1)

        manager.cleanup()

    def test_cleanup_closes_resource(self):
        manager = ResourceManager()
        resource = io.StringIO()

        manager.register(resource)
        manager.cleanup()

        self.assertTrue(resource.closed)

    def test_cleanup_runs_in_reverse_order(self):
        manager = ResourceManager()
        order = []

        manager.register(
            object(),
            lambda: order.append(1)
        )

        manager.register(
            object(),
            lambda: order.append(2)
        )

        manager.cleanup()

        self.assertEqual(order, [2, 1])

    def test_cleanup_is_idempotent(self):
        manager = ResourceManager()

        manager.cleanup()
        manager.cleanup()

        self.assertTrue(manager.is_closed)

    def test_cannot_register_after_cleanup(self):
        manager = ResourceManager()
        manager.cleanup()

        with self.assertRaises(RuntimeError):
            manager.register(
                object(),
                lambda: None
            )

    def test_none_resource_rejected(self):
        manager = ResourceManager()

        with self.assertRaises(ValueError):
            manager.register(None)

    def test_resource_without_cleanup_rejected(self):
        manager = ResourceManager()

        with self.assertRaises(ValueError):
            manager.register(object())

    def test_cleanup_continues_after_error(self):
        manager = ResourceManager()
        order = []

        def failing_cleanup():
            raise RuntimeError("Expected failure")

        manager.register(
            object(),
            lambda: order.append("first")
        )

        manager.register(
            object(),
            failing_cleanup
        )

        errors = manager.cleanup()

        self.assertEqual(len(errors), 1)
        self.assertEqual(order, ["first"])


class TemporaryDatabaseTests(TestCase):

    def test_database_creation(self):
        self.assertTrue(self.database.is_created)
        self.assertTrue(self.database.path.exists())

    def test_database_connection(self):
        connection = self.database.connection

        self.assertIsInstance(
            connection,
            sqlite3.Connection
        )

    def test_create_table(self):
        self.database.execute(
            "CREATE TABLE example (id INTEGER PRIMARY KEY)"
        )

        self.database.commit()

        result = self.database.fetch_one(
            "SELECT name FROM sqlite_master WHERE name = ?",
            ("example",)
        )

        self.assertIsNotNone(result)

    def test_insert_and_fetch(self):
        self.database.execute(
            "CREATE TABLE example (value TEXT)"
        )

        self.database.execute(
            "INSERT INTO example (value) VALUES (?)",
            ("testing",)
        )

        self.database.commit()

        result = self.database.fetch_one(
            "SELECT value FROM example"
        )

        self.assertEqual(result["value"], "testing")

    def test_foreign_keys_enabled(self):
        result = self.database.execute(
            "PRAGMA foreign_keys"
        ).fetchone()

        self.assertEqual(result[0], 1)

    def test_multiple_databases_are_independent(self):
        second_database = self.create_temporary_database(
            "second_database.db"
        )

        self.database.execute(
            "CREATE TABLE first_table (id INTEGER)"
        )

        second_database.execute(
            "CREATE TABLE second_table (id INTEGER)"
        )

        first_tables = self.database.fetch_all(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )

        second_tables = second_database.fetch_all(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )

        self.assertIn(
            "first_table",
            [row["name"] for row in first_tables]
        )

        self.assertNotIn(
            "first_table",
            [row["name"] for row in second_tables]
        )

    def test_cleanup_deletes_database(self):
        database_path = self.database.path

        self.database.cleanup()

        self.assertFalse(database_path.exists())

    def test_cannot_connect_after_cleanup(self):
        self.database.cleanup()

        with self.assertRaises(TemporaryDatabaseError):
            self.database.connect()


class TestEnvironmentTests(TestCase):

    def test_environment_creation(self):
        self.assertTrue(self.environment.root_path.exists())

    def test_environment_creates_database(self):
        self.assertTrue(self.database.path.exists())

    def test_environment_tracks_databases(self):
        self.assertEqual(
            len(self.environment.databases),
            1
        )

    def test_create_temporary_directory(self):
        directory = self.environment.create_directory(
            "example"
        )

        self.assertTrue(directory.exists())
        self.assertTrue(directory.is_dir())

    def test_environment_cleanup(self):
        environment = TestEnvironment()

        environment.start()

        directory = environment.root_path

        environment.cleanup()

        self.assertFalse(directory.exists())
        self.assertTrue(environment.is_closed)

    def test_closed_environment_cannot_restart(self):
        environment = TestEnvironment()

        environment.start()
        environment.cleanup()

        with self.assertRaises(TestEnvironmentError):
            environment.start()

    def test_context_manager(self):
        environment_path = None

        with TestEnvironment() as environment:
            environment_path = environment.root_path

        self.assertFalse(environment_path.exists())


class TestConfigurationTests(TestCase):

    def test_default_configuration(self):
        configuration = TestConfiguration()

        self.assertEqual(
            configuration.test_file_pattern,
            "*Tests.py"
        )

    def test_custom_project_root(self):
        configuration = TestConfiguration(
            project_root=self.environment.root_path
        )

        self.assertEqual(
            configuration.project_root,
            self.environment.root_path
        )

    def test_invalid_root_rejected(self):
        with self.assertRaises(TestConfigurationError):
            TestConfiguration(
                project_root=self.environment.root_path / "missing"
            )

    def test_invalid_verbosity_rejected(self):
        with self.assertRaises(TestConfigurationError):
            TestConfiguration(verbosity=5)

    def test_default_exclusions(self):
        configuration = TestConfiguration()

        self.assertIn(
            "__pycache__",
            configuration.excluded_directories
        )


class TestDiscoveryTests(TestCase):

    def setUp(self):
        super().setUp()

        self.project_directory = self.environment.root_path

        package_name = "discovery_fixture"

        package = self.project_directory / package_name
        package.mkdir()

        (package / "__init__.py").touch()

        (package / "FixtureTests.py").write_text(
            "import unittest\n"
            "class ExampleTests(unittest.TestCase):\n"
            "    def test_example(self):\n"
            "        self.assertTrue(True)\n",
            encoding="utf-8"
        )

        (self.project_directory / "MainTests.py").touch()

        excluded = self.project_directory / ".venv"
        excluded.mkdir()

        (excluded / "IgnoredTests.py").touch()

        self.configuration = TestConfiguration(
            project_root=self.project_directory
        )

        self.discovery = TestDiscovery(
            self.configuration
        )

    def test_discover_test_files(self):
        files = self.discovery.discover_files()

        filenames = [
            path.name
            for path in files
        ]

        self.assertIn("FixtureTests.py", filenames)

    def test_ignored_files_excluded(self):
        files = self.discovery.discover_files()

        filenames = [
            path.name
            for path in files
        ]

        self.assertNotIn("MainTests.py", filenames)

    def test_excluded_directories_ignored(self):
        files = self.discovery.discover_files()

        paths = [
            str(path)
            for path in files
        ]

        self.assertFalse(
            any(".venv" in path for path in paths)
        )

    def test_import_test_module(self):
        test_file = (
            self.project_directory
            / "discovery_fixture"
            / "FixtureTests.py"
        )

        module = self.discovery.import_module(test_file)

        self.assertTrue(
            hasattr(module, "ExampleTests")
        )

    def test_discover_modules(self):
        modules = self.discovery.discover()

        self.assertEqual(len(modules), 1)
        self.assertEqual(
            modules[0].__name__,
            "discovery_fixture.FixtureTests"
        )


class TestReporterTests(TestCase):

    def setUp(self):
        super().setUp()

        self.output = io.StringIO()

        self.reporter = TestReporter(
            stream=self.output
        )

    def test_summarize_successful_result(self):
        result = unittest.TestResult()
        result.testsRun = 5

        summary = self.reporter.summarize(
            "ExampleTests",
            result
        )

        self.assertEqual(summary["tests_run"], 5)
        self.assertEqual(summary["passed"], 5)
        self.assertTrue(summary["success"])

    def test_summary_tracks_failures(self):
        result = unittest.TestResult()
        result.testsRun = 3
        result.failures.append((None, "Failure"))

        summary = self.reporter.summarize(
            "ExampleTests",
            result
        )

        self.assertEqual(summary["failures"], 1)
        self.assertFalse(summary["success"])

    def test_summary_tracks_errors(self):
        result = unittest.TestResult()
        result.testsRun = 2
        result.errors.append((None, "Error"))

        summary = self.reporter.summarize(
            "ExampleTests",
            result
        )

        self.assertEqual(summary["errors"], 1)
        self.assertFalse(summary["success"])

    def test_summary_tracks_skipped_tests(self):
        result = unittest.TestResult()
        result.testsRun = 2
        result.skipped.append((None, "Skipped"))

        summary = self.reporter.summarize(
            "ExampleTests",
            result
        )

        self.assertEqual(summary["skipped"], 1)
        self.assertEqual(summary["passed"], 1)

    def test_report_project_summary(self):
        results = [
            {
                "module": "ExampleTests",
                "tests_run": 2,
                "passed": 2,
                "failures": 0,
                "errors": 0,
                "skipped": 0,
                "success": True
            }
        ]

        self.reporter.report_project_summary(results)

        self.assertIn(
            "ALL TEST MODULES PASSED",
            self.output.getvalue()
        )

    def test_report_no_tests(self):
        self.reporter.report_no_tests()

        self.assertIn(
            "NO TEST MODULES",
            self.output.getvalue()
        )


class TestRunnerTests(TestCase):

    def setUp(self):
        super().setUp()

        self.configuration = TestConfiguration(
            project_root=self.environment.root_path,
            verbosity=0
        )

        self.output = io.StringIO()

        self.reporter = TestReporter(
            stream=self.output
        )

    def create_module(self, name, test_class):
        module = types.ModuleType(name)
        test_class.__module__ = name
        module.__dict__[test_class.__name__] = test_class

        return module

    def test_runner_initialization(self):
        runner = TestRunner(
            configuration=self.configuration,
            reporter=self.reporter
        )

        self.assertIsNotNone(runner.discovery)
        self.assertIsNotNone(runner.reporter)

    def test_run_successful_module(self):
        class SuccessfulTests(unittest.TestCase):

            def test_success(self):
                self.assertTrue(True)

        module = self.create_module(
            "SuccessfulTests",
            SuccessfulTests
        )

        runner = TestRunner(
            configuration=self.configuration,
            reporter=self.reporter
        )

        result = runner.run_module(module)

        self.assertTrue(result.wasSuccessful())

    def test_run_failing_module(self):
        class FailingTests(unittest.TestCase):

            def test_failure(self):
                self.fail("Expected test failure")

        module = self.create_module(
            "FailingTests",
            FailingTests
        )

        runner = TestRunner(
            configuration=self.configuration,
            reporter=self.reporter
        )

        result = runner.run_module(module)

        self.assertFalse(result.wasSuccessful())

    def test_run_with_no_modules(self):
        class EmptyDiscovery:

            def discover(self):
                return []

        runner = TestRunner(
            configuration=self.configuration,
            discovery=EmptyDiscovery(),
            reporter=self.reporter
        )

        result = runner.run()

        self.assertFalse(result)

    def test_run_multiple_modules(self):
        class SuccessfulTests(unittest.TestCase):

            def test_success(self):
                self.assertTrue(True)

        first = self.create_module(
            "FirstTests",
            SuccessfulTests
        )

        second = self.create_module(
            "SecondTests",
            SuccessfulTests
        )

        class MultipleDiscovery:

            def discover(self):
                return [first, second]

        runner = TestRunner(
            configuration=self.configuration,
            discovery=MultipleDiscovery(),
            reporter=self.reporter
        )

        self.assertTrue(runner.run())
        self.assertEqual(len(runner.results), 2)

    def test_runner_records_failed_module(self):
        class FailingTests(unittest.TestCase):

            def test_failure(self):
                self.fail("Expected failure")

        module = self.create_module(
            "FailingTests",
            FailingTests
        )

        class FailingDiscovery:

            def discover(self):
                return [module]

        runner = TestRunner(
            configuration=self.configuration,
            discovery=FailingDiscovery(),
            reporter=self.reporter
        )

        self.assertFalse(runner.run())
        self.assertFalse(runner.results[0]["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
