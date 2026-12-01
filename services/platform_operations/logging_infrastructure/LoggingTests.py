
import unittest
import tempfile

from pathlib import Path

from .LoggingService import LoggingService
from .LoggingManager import LoggingManager

from .LoggingExceptions import (
    LoggingConfigurationError,
    LoggerCreationError
)


class LoggingTests(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.log_directory = Path(
            self.temp_directory.name
        )

        self.service = LoggingService(
            log_directory=self.log_directory,
            file_name="test.log",
            level="DEBUG",
            console_enabled=False,
            file_enabled=True
        )

        self.manager = LoggingManager(self.service)

    def tearDown(self):

        self.manager.shutdown()
        self.temp_directory.cleanup()

    def test_service_initialization(self):

        self.assertEqual(self.service.level, "DEBUG")
        self.assertTrue(self.service.file_enabled)
        self.assertFalse(self.service.console_enabled)

    def test_logger_creation(self):

        logger = self.manager.get_logger("test")

        self.assertIsNotNone(logger)
        self.assertIn("test", self.manager.list_loggers())

    def test_logger_reuse(self):

        logger_one = self.manager.get_logger("test")
        logger_two = self.manager.get_logger("test")

        self.assertIs(logger_one, logger_two)

    def test_file_logging(self):

        logger = self.manager.get_logger("file_test")

        logger.info("File logging test.")

        for handler in logger.handlers:
            handler.flush()

        self.assertTrue(self.service.file_path.exists())

        contents = self.service.file_path.read_text(
            encoding="utf-8"
        )

        self.assertIn("File logging test.", contents)

    def test_debug_logging(self):

        logger = self.manager.get_logger("debug_test")

        logger.debug("Debug message.")

        for handler in logger.handlers:
            handler.flush()

        contents = self.service.file_path.read_text(
            encoding="utf-8"
        )

        self.assertIn("Debug message.", contents)

    def test_log_level_filtering(self):

        self.manager.set_level("WARNING")

        logger = self.manager.get_logger("level_test")

        logger.info("Should not appear.")
        logger.warning("Should appear.")

        for handler in logger.handlers:
            handler.flush()

        contents = self.service.file_path.read_text(
            encoding="utf-8"
        )

        self.assertNotIn("Should not appear.", contents)
        self.assertIn("Should appear.", contents)

    def test_change_log_level(self):

        self.manager.set_level("ERROR")

        self.assertEqual(
            self.service.level,
            "ERROR"
        )

    def test_invalid_log_level(self):

        with self.assertRaises(LoggingConfigurationError):
            self.manager.set_level("INVALID")

    def test_invalid_logger_name(self):

        with self.assertRaises(LoggerCreationError):
            self.manager.get_logger("")

    def test_multiple_loggers(self):

        self.manager.get_logger("database")
        self.manager.get_logger("scheduler")
        self.manager.get_logger("notifications")

        loggers = self.manager.list_loggers()

        self.assertEqual(len(loggers), 3)

    def test_exception_logging(self):

        logger = self.manager.get_logger("exception_test")

        try:
            raise ValueError("Test exception.")

        except ValueError:
            logger.exception("An exception occurred.")

        for handler in logger.handlers:
            handler.flush()

        contents = self.service.file_path.read_text(
            encoding="utf-8"
        )

        self.assertIn("An exception occurred.", contents)
        self.assertIn("ValueError", contents)

    def test_status(self):

        status = self.manager.get_status()

        self.assertEqual(status["level"], "DEBUG")
        self.assertTrue(status["file_enabled"])
        self.assertFalse(status["console_enabled"])

    def test_logger_shutdown(self):

        self.manager.get_logger("shutdown_test")

        self.manager.shutdown()

        self.assertEqual(
            self.manager.list_loggers(),
            []
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
