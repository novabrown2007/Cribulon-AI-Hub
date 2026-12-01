
from datetime import datetime


class TestReporter:
    """Produces human-readable test execution reports."""

    def __init__(self, stream=None):
        import sys

        self.stream = stream or sys.stdout
        self.module_results = []

    def _write(self, message=""):
        print(message, file=self.stream)

    def summarize(self, module_name, result):
        failures = len(result.failures)
        errors = len(result.errors)
        skipped = len(result.skipped)

        passed = (
            result.testsRun
            - failures
            - errors
            - skipped
        )

        summary = {
            "module": module_name,
            "tests_run": result.testsRun,
            "passed": passed,
            "failures": failures,
            "errors": errors,
            "skipped": skipped,
            "success": result.wasSuccessful()
        }

        self.module_results.append(summary)

        return summary

    def report_no_tests(self):
        self._write("=" * 70)
        self._write("NO TEST MODULES WERE DISCOVERED.")
        self._write("=" * 70)

    def report_execution_error(self, module_name, exception):
        self._write()
        self._write(f"[ERROR] {module_name}")
        self._write(str(exception))

    def report_project_summary(self, results):
        self._write()
        self._write("=" * 70)
        self._write("PROJECT TEST SUMMARY")
        self._write("=" * 70)

        total_tests = 0
        total_passed = 0
        total_failures = 0
        total_errors = 0
        total_skipped = 0

        for result in results:
            status = (
                "PASS"
                if result["success"]
                else "FAIL"
            )

            self._write(
                f"[{status}] {result['module']}"
            )

            total_tests += result["tests_run"]
            total_passed += result["passed"]
            total_failures += result["failures"]
            total_errors += result["errors"]
            total_skipped += result["skipped"]

        self._write("-" * 70)
        self._write(f"Test files: {len(results)}")
        self._write(f"Tests run:  {total_tests}")
        self._write(f"Passed:     {total_passed}")
        self._write(f"Failures:   {total_failures}")
        self._write(f"Errors:     {total_errors}")
        self._write(f"Skipped:    {total_skipped}")
        self._write("-" * 70)

        if all(result["success"] for result in results):
            self._write("ALL TEST MODULES PASSED.")
        else:
            self._write("SOME TEST MODULES FAILED.")

        self._write("=" * 70)
