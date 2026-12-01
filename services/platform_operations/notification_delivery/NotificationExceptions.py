
class NotificationServiceError(Exception):
    """Base exception for NotificationService."""
    pass


class NotificationNotFoundError(NotificationServiceError):
    """Raised when a notification cannot be found."""
    pass


class NotificationCreationError(NotificationServiceError):
    """Raised when a notification cannot be created."""
    pass


class NotificationDeliveryError(NotificationServiceError):
    """Raised when notification delivery fails."""
    pass


class NotificationChannelError(NotificationServiceError):
    """Raised when a notification channel is invalid or unavailable."""
    pass
