
import sys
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
        self.configuration = (
            configuration or TestConfiguration()
        )

        self.discovery = (
            discovery or TestDiscovery(self.configuration)
        )

        self.reporter = (
            reporter or TestReporter()
        )

        self.results = []

    def _load_suite(self, module):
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

    def run(self):
        """Discover and execute every test module."""

        self.results.clear()

        try:
            modules = self.discovery.discover()

        except Exception as exc:
            raise TestExecutionError(
                "Test discovery failed."
            ) from exc

        if not modules:
            self.reporter.report_no_tests()
            return False

        for module in modules:
            try:
                self.run_module(module)

            except Exception as exc:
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

        self.reporter.report_project_summary(
            self.results
        )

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
            self.reporter.report_execution_error(
                str(test_file),
                exc
            )

            return False
