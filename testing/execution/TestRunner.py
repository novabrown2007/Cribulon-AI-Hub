
import sys
import traceback
import unittest
from pathlib import Path

from ..configuration.TestConfiguration import TestConfiguration
from ..exceptions.TestExceptions import TestExecutionError
from ..reporting.TestReporter import TestReporter
from .TestDiscovery import TestDiscovery


class TestRunner:
    """Coordinates discovery, execution, and reporting of project tests."""

    def __init__(
        self,
        configuration=None,
        discovery=None,
        reporter=None
    ):
        self.configuration = configuration or TestConfiguration()
        self.discovery = discovery or TestDiscovery(self.configuration)
        self.reporter = reporter or TestReporter()
        self.results = []

    def _load_suite(self, module):
        """Load all unittest test cases from a module."""
        loader = unittest.TestLoader()
        return loader.loadTestsFromModule(module)

    def run_module(self, module):
        """Run all tests from one module."""
        suite = self._load_suite(module)

        runner = unittest.TextTestRunner(
            stream=sys.stdout,
            verbosity=self.configuration.verbosity,
            failfast=self.configuration.fail_fast
        )

        try:
            result = runner.run(suite)
        except Exception as exc:
            raise TestExecutionError(
                f"Could not execute test module '{module.__name__}'."
            ) from exc

        summary = self.reporter.summarize(
            module.__name__,
            result
        )

        self.results.append(summary)
        return result

    def _get_discovery_errors(self):
        """Retrieve discovery errors without requiring a concrete implementation."""

        getter = getattr(
            self.discovery,
            "get_discovery_errors",
            None
        )

        if callable(getter):
            return getter() or []

        return getattr(
            self.discovery,
            "discovery_errors",
            []
        ) or []

    def _record_discovery_errors(self):
        """Record and display test-module import failures."""

        discovery_errors = self._get_discovery_errors()

        for error in discovery_errors:
            test_file = error.get("file", "<unknown test file>")
            exception = error.get(
                "exception",
                Exception("Unknown test discovery error.")
            )

            print()
            print("=" * 70)
            print("TEST MODULE DISCOVERY FAILURE")
            print("=" * 70)
            print(f"File: {test_file}")
            print(f"Error: {exception}")
            print()
            print("Full traceback:")

            traceback.print_exception(
                type(exception),
                exception,
                exception.__traceback__
            )

            self.results.append({
                "module": str(test_file),
                "tests_run": 0,
                "passed": 0,
                "failures": 0,
                "errors": 1,
                "skipped": 0,
                "success": False,
                "exception": str(exception)
            })

            self.reporter.report_execution_error(
                str(test_file),
                exception
            )

    def run(self):
        """Discover and execute every test module."""

        self.results.clear()
        self.reporter.module_results.clear()

        print()
        print("=" * 70)
        print("DISCOVERING TEST FILES")
        print("=" * 70)

        try:
            modules = self.discovery.discover()
        except Exception as exc:
            print()
            print("UNEXPECTED TEST DISCOVERY ERROR")

            traceback.print_exception(
                type(exc),
                exc,
                exc.__traceback__
            )

            raise TestExecutionError(
                "An unexpected error occurred during test discovery."
            ) from exc

        modules = modules or []
        discovery_errors = self._get_discovery_errors()

        discovered_files = getattr(
            self.discovery,
            "discovered_files",
            None
        )

        if discovered_files is None:
            discovered_file_count = len(modules) + len(discovery_errors)
        else:
            discovered_file_count = len(discovered_files)

        print(f"Test files discovered: {discovered_file_count}")
        print(f"Modules imported successfully: {len(modules)}")
        print(f"Modules that failed to import: {len(discovery_errors)}")

        # Record import failures, but continue with working modules.
        self._record_discovery_errors()

        if not modules and not self.results:
            self.reporter.report_no_tests()
            return False

        # Execute every module that imported successfully.
        for module in modules:
            print()
            print("=" * 70)
            print(f"RUNNING TEST MODULE: {module.__name__}")
            print("=" * 70)

            try:
                self.run_module(module)

            except Exception as exc:
                traceback.print_exception(
                    type(exc),
                    exc,
                    exc.__traceback__
                )

                self.results.append({
                    "module": module.__name__,
                    "tests_run": 0,
                    "passed": 0,
                    "failures": 0,
                    "errors": 1,
                    "skipped": 0,
                    "success": False,
                    "exception": str(exc)
                })

                self.reporter.report_execution_error(
                    module.__name__,
                    exc
                )

        self.reporter.report_project_summary(self.results)

        return all(
            result["success"]
            for result in self.results
        )

    def run_file(self, test_file):
        """Run a specific test file."""

        test_file = Path(test_file).resolve()

        try:
            module = self.discovery.import_module(test_file)
            result = self.run_module(module)
            return result.wasSuccessful()

        except Exception as exc:
            traceback.print_exception(
                type(exc),
                exc,
                exc.__traceback__
            )

            self.reporter.report_execution_error(
                str(test_file),
                exc
            )

            return False
