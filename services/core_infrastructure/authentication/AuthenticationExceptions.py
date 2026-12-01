
class AuthenticationError(Exception):
    """Base exception for authentication operations."""


class AuthenticationConfigurationError(AuthenticationError):
    """Raised when authentication is incorrectly configured."""


class AuthenticationIdentityError(AuthenticationError):
    """Raised when an identity cannot be validated."""


class AuthenticationAlreadyRegisteredError(AuthenticationError):
    """Raised when an identity already has authentication credentials."""


class AuthenticationNotRegisteredError(AuthenticationError):
    """Raised when an identity has no registered credentials."""


class AuthenticationFailedError(AuthenticationError):
    """Raised when authentication fails."""


class AuthenticationAccountLockedError(AuthenticationFailedError):
    """Raised when an account is temporarily locked."""


class AuthenticationSessionError(AuthenticationError):
    """Raised when a session is invalid or unavailable."""


class AuthenticationTokenError(AuthenticationError):
    """Raised when a token is invalid or expired."""


class AuthenticationRepositoryError(AuthenticationError):
    """Raised when authentication persistence fails."""


class AuthenticationPasswordError(AuthenticationError):
    """Raised when a password does not satisfy requirements."""
