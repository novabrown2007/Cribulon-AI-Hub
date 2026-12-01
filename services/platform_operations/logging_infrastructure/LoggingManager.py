
from .LoggingService import LoggingService


class LoggingManager:

    def __init__(self, logging_service: LoggingService):

        if not isinstance(logging_service, LoggingService):
            raise TypeError(
                "logging_service must be a LoggingService instance."
            )

        self.logging_service = logging_service

    def get_logger(self, name):

        return self.logging_service.get_logger(name)

    def create_logger(self, name):

        return self.logging_service.create_logger(name)

    def set_level(self, level):

        self.logging_service.set_level(level)

    def list_loggers(self):

        return self.logging_service.list_loggers()

    def get_status(self):

        return self.logging_service.get_status()

    def shutdown(self):

        self.logging_service.shutdown()
