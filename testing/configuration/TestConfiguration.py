
from dataclasses import dataclass, field
from pathlib import Path

from ..exceptions.TestExceptions import TestConfigurationError


@dataclass
class TestConfiguration:
    """Central configuration for the project testing infrastructure."""

    project_root: Path = field(
        default_factory=lambda: Path(__file__).resolve().parents[2]
    )

    test_file_pattern: str = "*Tests.py"

    excluded_directories: set = field(
        default_factory=lambda: {
            ".git",
            ".idea",
            ".venv",
            "venv",
            "env",
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            "node_modules",
            "dist",
            "build"
        }
    )

    ignored_files: set = field(
        default_factory=lambda: {
            "MainTests.py"
        }
    )

    temporary_directory_prefix: str = "cribulon_tests_"

    database_filename: str = "test_database.db"

    verbosity: int = 2

    fail_fast: bool = False

    cleanup_resources: bool = True

    def __post_init__(self):
        self.project_root = Path(self.project_root).resolve()

        if not self.project_root.exists():
            raise TestConfigurationError(
                "The configured project root does not exist."
            )

        if not self.project_root.is_dir():
            raise TestConfigurationError(
                "The configured project root must be a directory."
            )

        if not self.test_file_pattern:
            raise TestConfigurationError(
                "A test file pattern is required."
            )

        if self.verbosity not in (0, 1, 2):
            raise TestConfigurationError(
                "Verbosity must be 0, 1, or 2."
            )

        if not self.database_filename:
            raise TestConfigurationError(
                "A database filename is required."
            )

        self.excluded_directories = set(
            self.excluded_directories
        )

        self.ignored_files = set(
            self.ignored_files
        )
