
import json
from datetime import datetime, timezone

from .NotificationExceptions import (
    NotificationNotFoundError,
    NotificationCreationError,
    NotificationServiceError
)


class NotificationManager:

    VALID_PRIORITIES = ("low", "normal", "high", "urgent")
    VALID_STATUSES = ("pending", "scheduled", "delivered", "failed")

    def __init__(self, database_manager):
        self.database_manager = database_manager
        self._initialize_database()

    @staticmethod
    def _utc_now():
        return datetime.now(timezone.utc).isoformat()

    def _initialize_database(self):
        if self.database_manager.table_exists("notifications"):
            return

        self.database_manager.create_table(
            "notifications",
            {
                "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
                "title": "TEXT NOT NULL",
                "message": "TEXT NOT NULL",
                "priority": "TEXT NOT NULL DEFAULT 'normal'",
                "channel": "TEXT",
                "status": "TEXT NOT NULL DEFAULT 'pending'",
                "is_read": "INTEGER NOT NULL DEFAULT 0",
                "created_at": "TEXT NOT NULL",
                "delivered_at": "TEXT",
                "scheduled_job_id": "INTEGER",
                "error": "TEXT"
            }
        )

    def create_notification(
        self,
        title,
        message,
        priority="normal",
        channel=None,
        status="pending"
    ):
        if not isinstance(title, str) or not title.strip():
            raise NotificationCreationError(
                "Notification title cannot be empty."
            )

        if not isinstance(message, str) or not message.strip():
            raise NotificationCreationError(
                "Notification message cannot be empty."
            )

        if priority not in self.VALID_PRIORITIES:
            raise NotificationCreationError(
                f"Invalid priority: {priority}"
            )

        if status not in self.VALID_STATUSES:
            raise NotificationCreationError(
                f"Invalid notification status: {status}"
            )

        if channel is not None and (
            not isinstance(channel, str) or not channel.strip()
        ):
            raise NotificationCreationError(
                "Channel must be a non-empty string or None."
            )

        try:
            self.database_manager.execute(
                """
                INSERT INTO notifications (
                    title,
                    message,
                    priority,
                    channel,
                    status,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    title.strip(),
                    message.strip(),
                    priority,
                    channel.strip() if channel else None,
                    status,
                    self._utc_now()
                )
            )

            result = self.database_manager.fetch_one(
                "SELECT last_insert_rowid() AS id"
            )

            return result["id"]

        except NotificationServiceError:
            raise
        except Exception as error:
            raise NotificationCreationError(str(error)) from error

    def get_notification(self, notification_id):
        row = self.database_manager.fetch_one(
            """
            SELECT *
            FROM notifications
            WHERE id = ?
            """,
            (notification_id,)
        )

        if row is None:
            raise NotificationNotFoundError(
                f"Notification not found: {notification_id}"
            )

        return dict(row)

    def get_notifications(self, status=None, unread_only=False):
        query = "SELECT * FROM notifications"
        conditions = []
        parameters = []

        if status is not None:
            if status not in self.VALID_STATUSES:
                raise NotificationServiceError(
                    f"Invalid notification status: {status}"
                )

            conditions.append("status = ?")
            parameters.append(status)

        if unread_only:
            conditions.append("is_read = 0")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += """
            ORDER BY
                CASE priority
                    WHEN 'urgent' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'normal' THEN 3
                    WHEN 'low' THEN 4
                END,
                created_at DESC
        """

        rows = self.database_manager.fetch_all(
            query,
            tuple(parameters)
        )

        return [dict(row) for row in rows]

    def mark_as_read(self, notification_id):
        self.get_notification(notification_id)

        self.database_manager.execute(
            """
            UPDATE notifications
            SET is_read = 1
            WHERE id = ?
            """,
            (notification_id,)
        )

        return True

    def mark_as_unread(self, notification_id):
        self.get_notification(notification_id)

        self.database_manager.execute(
            """
            UPDATE notifications
            SET is_read = 0
            WHERE id = ?
            """,
            (notification_id,)
        )

        return True

    def delete_notification(self, notification_id):
        self.get_notification(notification_id)

        self.database_manager.execute(
            """
            DELETE FROM notifications
            WHERE id = ?
            """,
            (notification_id,)
        )

        return True

    def update_status(
        self,
        notification_id,
        status,
        error=None,
        delivered_at=None
    ):
        if status not in self.VALID_STATUSES:
            raise NotificationServiceError(
                f"Invalid notification status: {status}"
            )

        self.get_notification(notification_id)

        self.database_manager.execute(
            """
            UPDATE notifications
            SET status = ?,
                error = ?,
                delivered_at = ?
            WHERE id = ?
            """,
            (status, error, delivered_at, notification_id)
        )

        return True

    def set_scheduled_job(self, notification_id, job_id):
        self.get_notification(notification_id)

        self.database_manager.execute(
            """
            UPDATE notifications
            SET scheduled_job_id = ?,
                status = 'scheduled'
            WHERE id = ?
            """,
            (job_id, notification_id)
        )

        return True
