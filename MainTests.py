
import sys

from testing import (
    TestConfiguration,
    TestRunner
)


def main():
    """Project-wide test execution entry point."""

    print("=" * 70)
    print("CRIBULON AI HUB - CENTRAL TEST RUNNER")
    print("=" * 70)

    configuration = TestConfiguration()

    runner = TestRunner(
        configuration=configuration
    )

    try:
        success = runner.run()

    except Exception as exc:
        print("\nTEST RUNNER ERROR")
        print(str(exc))

        return 1

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
