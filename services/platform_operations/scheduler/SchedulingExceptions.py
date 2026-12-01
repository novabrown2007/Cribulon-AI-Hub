
class SchedulingServiceError(Exception):
    """Base exception for SchedulingService."""
    pass


class ActionRegistrationError(SchedulingServiceError):
    """Raised when an action cannot be registered."""
    pass


class JobSchedulingError(SchedulingServiceError):
    """Raised when a job cannot be scheduled."""
    pass


class JobNotFoundError(SchedulingServiceError):
    """Raised when a requested job does not exist."""
    pass


class JobExecutionError(SchedulingServiceError):
    """Raised when a scheduled job fails during execution."""
    pass
