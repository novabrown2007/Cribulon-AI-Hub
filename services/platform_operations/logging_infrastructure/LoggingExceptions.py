
class LoggingServiceError(Exception):
    """Base exception for logging infrastructure errors."""
    pass


class LoggingConfigurationError(LoggingServiceError):
    """Raised when logging configuration is invalid."""
    pass


class LoggerCreationError(LoggingServiceError):
    """Raised when a logger cannot be created or configured."""
    pass
