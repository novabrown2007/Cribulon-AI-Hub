
import fnmatch
import importlib
import os
import sys
from pathlib import Path

from ..configuration.TestConfiguration import TestConfiguration
from ..exceptions.TestExceptions import TestDiscoveryError


class TestDiscovery:
    """Discovers and imports test modules in the project."""

    def __init__(self, configuration=None):
        self.configuration = (
            configuration or TestConfiguration()
        )

        self.discovered_files = []
        self.discovered_modules = []

    def discover_files(self):
        """Find all matching test files."""

        root = self.configuration.project_root
        discovered = []

        for current_root, directories, files in os.walk(root):
            directories[:] = [
                directory
                for directory in directories
                if directory not in self.configuration.excluded_directories
            ]

            for filename in files:
                if filename in self.configuration.ignored_files:
                    continue

                if not fnmatch.fnmatch(
                    filename,
                    self.configuration.test_file_pattern
                ):
                    continue

                discovered.append(
                    Path(current_root) / filename
                )

        self.discovered_files = sorted(discovered)

        return list(self.discovered_files)

    def _module_name(self, test_file):
        relative_path = test_file.relative_to(
            self.configuration.project_root
        )

        module_parts = list(
            relative_path.with_suffix("").parts
        )

        return ".".join(module_parts)

    def import_module(self, test_file):
        """Import one discovered test module."""

        test_file = Path(test_file).resolve()

        try:
            module_name = self._module_name(test_file)

            if str(self.configuration.project_root) not in sys.path:
                sys.path.insert(
                    0,
                    str(self.configuration.project_root)
                )

            return importlib.import_module(module_name)

        except Exception as exc:
            raise TestDiscoveryError(
                f"Could not import test module '{test_file}'."
            ) from exc

    def discover(self):
        """Discover and import all test modules."""

        modules = []

        for test_file in self.discover_files():
            module = self.import_module(test_file)
            modules.append(module)

        self.discovered_modules = modules

        return list(modules)
