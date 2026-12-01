
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .LoggingExceptions import (
    LoggingConfigurationError,
    LoggerCreationError
)


class LoggingService:

    VALID_LEVELS = {
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL"
    }

    def __init__(
        self,
        log_directory="logs",
        file_name="cribulon.log",
        level="INFO",
        console_enabled=True,
        file_enabled=True,
        max_bytes=5 * 1024 * 1024,
        backup_count=5,
        log_format=(
            "%(asctime)s | %(levelname)-8s | "
            "%(name)s | %(message)s"
        ),
        date_format="%Y-%m-%d %H:%M:%S"
    ):

        self.log_directory = Path(log_directory)
        self.file_name = file_name

        self.console_enabled = console_enabled
        self.file_enabled = file_enabled

        self.max_bytes = max_bytes
        self.backup_count = backup_count

        self.log_format = log_format
        self.date_format = date_format

        self._loggers = {}
        self._handlers = {}

        self.level = self._validate_level(level)

        if not isinstance(console_enabled, bool):
            raise LoggingConfigurationError(
                "console_enabled must be a boolean."
            )

        if not isinstance(file_enabled, bool):
            raise LoggingConfigurationError(
                "file_enabled must be a boolean."
            )

        if not isinstance(max_bytes, int) or max_bytes <= 0:
            raise LoggingConfigurationError(
                "max_bytes must be a positive integer."
            )

        if not isinstance(backup_count, int) or backup_count < 0:
            raise LoggingConfigurationError(
                "backup_count must be a non-negative integer."
            )

        if not isinstance(file_name, str) or not file_name.strip():
            raise LoggingConfigurationError(
                "file_name must be a non-empty string."
            )

        if self.file_enabled:
            self.log_directory.mkdir(
                parents=True,
                exist_ok=True
            )

        self.file_path = self.log_directory / self.file_name

    def _validate_level(self, level):

        if not isinstance(level, str):
            raise LoggingConfigurationError(
                "Logging level must be a string."
            )

        normalized = level.upper()

        if normalized not in self.VALID_LEVELS:
            raise LoggingConfigurationError(
                f"Invalid logging level: {level}"
            )

        return normalized

    def create_logger(self, name):

        if not isinstance(name, str) or not name.strip():
            raise LoggerCreationError(
                "Logger name must be a non-empty string."
            )

        name = name.strip()

        if name in self._loggers:
            return self._loggers[name]

        try:

            logger = logging.getLogger(
                f"cribulon.{name}"
            )

            logger.setLevel(
                getattr(logging, self.level)
            )

            logger.propagate = False

            formatter = logging.Formatter(
                self.log_format,
                self.date_format
            )

            handlers = []

            if self.console_enabled:

                console_handler = logging.StreamHandler()

                console_handler.setFormatter(formatter)
                console_handler.setLevel(
                    getattr(logging, self.level)
                )

                handlers.append(console_handler)

            if self.file_enabled:

                file_handler = RotatingFileHandler(
                    self.file_path,
                    maxBytes=self.max_bytes,
                    backupCount=self.backup_count,
                    encoding="utf-8"
                )

                file_handler.setFormatter(formatter)
                file_handler.setLevel(
                    getattr(logging, self.level)
                )

                handlers.append(file_handler)

            for handler in handlers:

                handler._cribulon_logging_handler = True

                logger.addHandler(handler)

            self._loggers[name] = logger
            self._handlers[name] = handlers

            return logger

        except Exception as error:

            raise LoggerCreationError(
                f"Could not create logger '{name}': {error}"
            ) from error

    def get_logger(self, name):

        if name not in self._loggers:
            return self.create_logger(name)

        return self._loggers[name]

    def set_level(self, level):

        self.level = self._validate_level(level)

        numeric_level = getattr(
            logging,
            self.level
        )

        for logger in self._loggers.values():
            logger.setLevel(numeric_level)

        for handlers in self._handlers.values():

            for handler in handlers:
                handler.setLevel(numeric_level)

    def list_loggers(self):

        return list(self._loggers.keys())

    def get_status(self):

        return {
            "level": self.level,
            "console_enabled": self.console_enabled,
            "file_enabled": self.file_enabled,
            "log_directory": str(self.log_directory),
            "file_path": str(self.file_path),
            "logger_count": len(self._loggers)
        }

    def shutdown(self):

        for name, logger in self._loggers.items():

            for handler in self._handlers.get(name, []):

                logger.removeHandler(handler)
                handler.flush()
                handler.close()

        self._loggers.clear()
        self._handlers.clear()
