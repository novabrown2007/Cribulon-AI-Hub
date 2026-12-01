
class AuthorizationError(Exception):
    """Base exception for authorization operations."""


class AuthorizationConfigurationError(AuthorizationError):
    """Raised when authorization is incorrectly configured."""


class AuthorizationIdentityError(AuthorizationError):
    """Raised when an identity cannot be validated."""


class AuthorizationGroupError(AuthorizationError):
    """Raised when a group operation fails."""


class AuthorizationGroupNotFoundError(AuthorizationGroupError):
    """Raised when a group does not exist."""


class AuthorizationMembershipError(AuthorizationError):
    """Raised when a group membership operation fails."""


class AuthorizationPermissionError(AuthorizationError):
    """Raised when a permission operation fails."""


class AuthorizationPermissionNotFoundError(AuthorizationPermissionError):
    """Raised when a permission definition does not exist."""


class AuthorizationInheritanceError(AuthorizationError):
    """Raised when an inheritance operation fails."""


class AuthorizationCircularInheritanceError(AuthorizationInheritanceError):
    """Raised when a relationship would create a cycle."""


class AuthorizationInvalidTargetError(AuthorizationError):
    """Raised when an authorization target is invalid."""


class AuthorizationRepositoryError(AuthorizationError):
    """Raised when persistent storage operations fail."""
