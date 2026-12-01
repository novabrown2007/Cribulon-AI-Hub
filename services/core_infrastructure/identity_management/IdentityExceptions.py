
class IdentityServiceError(Exception):
    """Base exception for Identity Management."""


class IdentityCreationError(IdentityServiceError):
    """Raised when an identity cannot be created."""


class IdentityNotFoundError(IdentityServiceError):
    """Raised when an identity does not exist."""


class IdentityUpdateError(IdentityServiceError):
    """Raised when an identity cannot be updated."""


class IdentityDeletionError(IdentityServiceError):
    """Raised when an identity cannot be deleted."""


class IdentityValidationError(IdentityServiceError):
    """Raised when identity data is invalid."""


class IdentityRepositoryError(IdentityServiceError):
    """Raised when identity persistence operations fail."""


class CredentialStoreError(IdentityServiceError):
    """Base exception for credential storage."""


class CredentialNotFoundError(CredentialStoreError):
    """Raised when a credential does not exist."""


class CredentialCreationError(CredentialStoreError):
    """Raised when a credential cannot be stored."""


class CredentialUpdateError(CredentialStoreError):
    """Raised when a credential cannot be updated."""


class CredentialDeletionError(CredentialStoreError):
    """Raised when a credential cannot be deleted."""


class CredentialEncryptionError(CredentialStoreError):
    """Raised when credential encryption fails."""


class CredentialIntegrityError(CredentialStoreError):
    """Raised when credential integrity verification fails."""


class KeyProviderError(IdentityServiceError):
    """Raised when encryption key retrieval fails."""


class IdentityConfigurationError(IdentityServiceError):
    """Raised when Identity Management configuration is invalid."""
