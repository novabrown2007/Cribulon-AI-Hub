
class AccountServiceError(Exception):
    """Base exception for Account Management."""


class AccountCreationError(AccountServiceError):
    """Raised when an account cannot be created."""


class AccountNotFoundError(AccountServiceError):
    """Raised when an account cannot be found."""


class AccountUpdateError(AccountServiceError):
    """Raised when an account cannot be updated."""


class AccountDeletionError(AccountServiceError):
    """Raised when an account cannot be deleted."""


class AccountValidationError(AccountServiceError):
    """Raised when account data is invalid."""


class AccountIdentityError(AccountServiceError):
    """Raised when the linked identity is invalid or inactive."""


class AccountLifecycleError(AccountServiceError):
    """Raised when an account lifecycle transition is invalid."""


class AccountRepositoryError(AccountServiceError):
    """Raised when account persistence fails."""


class DuplicateAccountError(AccountCreationError):
    """Raised when an identity already has an account."""


class AccountConfigurationError(AccountServiceError):
    """Raised when Account Management is incorrectly configured."""
