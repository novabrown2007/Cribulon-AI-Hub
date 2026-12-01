
import unittest
import tempfile

from pathlib import Path
from datetime import datetime, timedelta, timezone

from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager
)

from services.platform_operations.scheduler import SchedulingService

from .NotificationService import NotificationService

from .NotificationExceptions import (
    NotificationServiceError,
    NotificationNotFoundError,
    NotificationCreationError,
    NotificationDeliveryError,
    NotificationChannelError
)


class NotificationTests(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temp_directory.name) / "test.db"

        self.database = DatabaseService(database_path)
        self.manager = DatabaseManager(self.database)

        self.scheduler = SchedulingService(self.manager)

        self.notifications = NotificationService(
            self.manager,
            self.scheduler
        )

        self.delivered_notifications = []

        self.notifications.register_channel(
            "test",
            self.delivery_callback
        )

    def tearDown(self):
        self.database.close()
        self.temp_directory.cleanup()

    def delivery_callback(self, title, message):
        self.delivered_notifications.append({
            "title": title,
            "message": message
        })

    def future_time(self):
        return datetime.now(timezone.utc) + timedelta(hours=1)

    def make_notification(self, channel="test"):
        return self.notifications.create_notification(
            "Test Notification",
            "This is a test message.",
            channel=channel
        )

    # --------------------------------------------------
    # Notification Creation Tests
    # --------------------------------------------------

    def test_create_notification(self):
        notification_id = self.make_notification()

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["title"], "Test Notification")
        self.assertEqual(notification["message"], "This is a test message.")
        self.assertEqual(notification["priority"], "normal")
        self.assertEqual(notification["channel"], "test")
        self.assertEqual(notification["status"], "pending")
        self.assertEqual(notification["is_read"], 0)

    def test_create_notification_without_channel(self):
        notification_id = self.notifications.create_notification(
            "Internal Notification",
            "No delivery channel required."
        )

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertIsNone(notification["channel"])

    def test_create_notification_with_priority(self):
        notification_id = self.notifications.create_notification(
            "Urgent Notification",
            "Important message.",
            priority="urgent"
        )

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["priority"], "urgent")

    def test_create_notification_with_invalid_title(self):
        with self.assertRaises(NotificationCreationError):
            self.notifications.create_notification(
                "",
                "Test message."
            )

    def test_create_notification_with_invalid_message(self):
        with self.assertRaises(NotificationCreationError):
            self.notifications.create_notification(
                "Test",
                ""
            )

    def test_create_notification_with_invalid_priority(self):
        with self.assertRaises(NotificationCreationError):
            self.notifications.create_notification(
                "Test",
                "Message",
                priority="critical"
            )

    def test_create_notification_with_unregistered_channel(self):
        with self.assertRaises(NotificationChannelError):
            self.notifications.create_notification(
                "Test",
                "Message",
                channel="unknown"
            )

    # --------------------------------------------------
    # Channel Registration Tests
    # --------------------------------------------------

    def test_register_channel(self):
        result = self.notifications.register_channel(
            "secondary",
            self.delivery_callback
        )

        self.assertTrue(result)
        self.assertIn(
            "secondary",
            self.notifications.get_registered_channels()
        )

    def test_duplicate_channel_registration(self):
        with self.assertRaises(NotificationChannelError):
            self.notifications.register_channel(
                "test",
                self.delivery_callback
            )

    def test_invalid_channel_name(self):
        with self.assertRaises(NotificationChannelError):
            self.notifications.register_channel(
                "invalid-channel",
                self.delivery_callback
            )

    def test_non_callable_channel(self):
        with self.assertRaises(NotificationChannelError):
            self.notifications.register_channel(
                "invalid",
                "not a function"
            )

    def test_unregister_channel(self):
        self.notifications.unregister_channel("test")

        self.assertNotIn(
            "test",
            self.notifications.get_registered_channels()
        )

    def test_unregister_missing_channel(self):
        with self.assertRaises(NotificationChannelError):
            self.notifications.unregister_channel("missing")

    # --------------------------------------------------
    # Notification Retrieval Tests
    # --------------------------------------------------

    def test_get_notification(self):
        notification_id = self.make_notification()

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["id"], notification_id)

    def test_get_missing_notification(self):
        with self.assertRaises(NotificationNotFoundError):
            self.notifications.get_notification(9999)

    def test_get_notifications(self):
        self.make_notification()
        self.make_notification()

        notifications = self.notifications.get_notifications()

        self.assertEqual(len(notifications), 2)

    def test_get_unread_notifications(self):
        first_id = self.make_notification()
        self.make_notification()

        self.notifications.mark_as_read(first_id)

        unread = self.notifications.get_notifications(
            unread_only=True
        )

        self.assertEqual(len(unread), 1)

    def test_notifications_sorted_by_priority(self):
        self.notifications.create_notification(
            "Low",
            "Low priority",
            priority="low"
        )

        self.notifications.create_notification(
            "Urgent",
            "Urgent priority",
            priority="urgent"
        )

        notifications = self.notifications.get_notifications()

        self.assertEqual(notifications[0]["title"], "Urgent")

    # --------------------------------------------------
    # Read / Unread Tests
    # --------------------------------------------------

    def test_mark_as_read(self):
        notification_id = self.make_notification()

        self.notifications.mark_as_read(notification_id)

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["is_read"], 1)

    def test_mark_as_unread(self):
        notification_id = self.make_notification()

        self.notifications.mark_as_read(notification_id)
        self.notifications.mark_as_unread(notification_id)

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["is_read"], 0)

    def test_read_notification_remains_stored(self):
        notification_id = self.make_notification()

        self.notifications.mark_as_read(notification_id)

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertIsNotNone(notification)
        self.assertEqual(notification["is_read"], 1)

    # --------------------------------------------------
    # Deletion Tests
    # --------------------------------------------------

    def test_delete_notification(self):
        notification_id = self.make_notification()

        self.notifications.delete_notification(notification_id)

        with self.assertRaises(NotificationNotFoundError):
            self.notifications.get_notification(notification_id)

    def test_delete_missing_notification(self):
        with self.assertRaises(NotificationNotFoundError):
            self.notifications.delete_notification(9999)

    # --------------------------------------------------
    # Delivery Tests
    # --------------------------------------------------

    def test_deliver_notification(self):
        notification_id = self.make_notification()

        result = self.notifications.deliver_notification(
            notification_id
        )

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertTrue(result)
        self.assertEqual(notification["status"], "delivered")
        self.assertEqual(len(self.delivered_notifications), 1)
        self.assertIsNotNone(notification["delivered_at"])

    def test_failed_notification_delivery(self):
        def failing_delivery(title, message):
            raise RuntimeError("Delivery failed.")

        self.notifications.register_channel(
            "failing",
            failing_delivery
        )

        notification_id = self.notifications.create_notification(
            "Failure Test",
            "This delivery should fail.",
            channel="failing"
        )

        with self.assertRaises(NotificationDeliveryError):
            self.notifications.deliver_notification(notification_id)

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(notification["status"], "failed")
        self.assertEqual(notification["error"], "Delivery failed.")

    def test_delivery_without_channel(self):
        notification_id = self.notifications.create_notification(
            "No Channel",
            "This notification has no channel."
        )

        with self.assertRaises(NotificationDeliveryError):
            self.notifications.deliver_notification(notification_id)

    # --------------------------------------------------
    # Scheduling Integration Tests
    # --------------------------------------------------

    def test_schedule_notification(self):
        notification_id = self.make_notification()

        job_id = self.notifications.schedule_notification(
            notification_id,
            self.future_time()
        )

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertIsNotNone(job_id)
        self.assertEqual(notification["status"], "scheduled")
        self.assertEqual(notification["scheduled_job_id"], job_id)

    def test_schedule_without_scheduler(self):
        service = NotificationService(self.manager)

        notification_id = service.create_notification(
            "Test",
            "Message"
        )

        with self.assertRaises(NotificationServiceError):
            service.schedule_notification(
                notification_id,
                self.future_time()
            )

    def test_scheduled_notification_delivery(self):
        notification_id = self.make_notification()

        self.notifications.schedule_notification(
            notification_id,
            self.future_time()
        )

        self.manager.execute(
            """
            UPDATE scheduled_jobs
            SET run_at = ?
            WHERE id = (
                SELECT scheduled_job_id
                FROM notifications
                WHERE id = ?
            )
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                notification_id
            )
        )

        results = self.scheduler.run_due_jobs()

        notification = self.notifications.get_notification(
            notification_id
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "completed")
        self.assertEqual(notification["status"], "delivered")
        self.assertEqual(len(self.delivered_notifications), 1)

    # --------------------------------------------------
    # Test Runner
    # --------------------------------------------------

    @staticmethod
    def run_tests():
        suite = unittest.TestLoader().loadTestsFromTestCase(
            NotificationTests
        )

        runner = unittest.TextTestRunner(verbosity=2)

        return runner.run(suite)


if __name__ == "__main__":
    unittest.main(verbosity=2)
