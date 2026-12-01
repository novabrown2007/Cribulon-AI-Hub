
class TestingError(Exception):
    """Base exception for the testing infrastructure."""


class TestConfigurationError(TestingError):
    """Raised when testing configuration is invalid."""


class TestEnvironmentError(TestingError):
    """Raised when a test environment cannot be managed."""


class TestResourceError(TestingError):
    """Raised when a test resource cannot be registered or cleaned up."""


class TemporaryDatabaseError(TestingError):
    """Raised when a temporary database operation fails."""


class TestDiscoveryError(TestingError):
    """Raised when test discovery fails."""


class TestExecutionError(TestingError):
    """Raised when the test execution process fails."""
