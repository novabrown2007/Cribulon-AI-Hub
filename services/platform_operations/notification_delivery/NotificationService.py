
from datetime import datetime, timezone

from .NotificationManager import NotificationManager

from .NotificationExceptions import (
    NotificationServiceError,
    NotificationDeliveryError,
    NotificationChannelError
)


class NotificationService:

    SCHEDULER_ACTION = "deliver_notification"

    def __init__(self, database_manager, scheduling_service=None):
        self.manager = NotificationManager(database_manager)
        self.scheduling_service = scheduling_service
        self.registered_channels = {}

        if scheduling_service is not None:
            self._register_scheduled_delivery()

    def _register_scheduled_delivery(self):
        actions = self.scheduling_service.get_registered_actions()

        if self.SCHEDULER_ACTION in actions:
            raise NotificationServiceError(
                "The notification scheduling action is already registered."
            )

        self.scheduling_service.register_action(
            self.SCHEDULER_ACTION,
            self._scheduled_delivery
        )

    def register_channel(self, channel_name, callback):
        if not isinstance(channel_name, str) or not channel_name.strip():
            raise NotificationChannelError(
                "Channel name must be a non-empty string."
            )

        channel_name = channel_name.strip().lower()

        if not channel_name.replace("_", "").isalnum():
            raise NotificationChannelError(
                "Channel names may only contain letters, numbers, "
                "and underscores."
            )

        if not callable(callback):
            raise NotificationChannelError(
                "Channel callback must be callable."
            )

        if channel_name in self.registered_channels:
            raise NotificationChannelError(
                f"Channel already registered: {channel_name}"
            )

        self.registered_channels[channel_name] = callback
        return True

    def unregister_channel(self, channel_name):
        if channel_name not in self.registered_channels:
            raise NotificationChannelError(
                f"Channel not registered: {channel_name}"
            )

        del self.registered_channels[channel_name]
        return True

    def get_registered_channels(self):
        return list(self.registered_channels.keys())

    def create_notification(
        self,
        title,
        message,
        priority="normal",
        channel=None
    ):
        if channel is not None:
            channel = channel.lower()

            if channel not in self.registered_channels:
                raise NotificationChannelError(
                    f"Channel not registered: {channel}"
                )

        return self.manager.create_notification(
            title,
            message,
            priority,
            channel
        )

    def get_notification(self, notification_id):
        return self.manager.get_notification(notification_id)

    def get_notifications(self, status=None, unread_only=False):
        return self.manager.get_notifications(
            status,
            unread_only
        )

    def mark_as_read(self, notification_id):
        return self.manager.mark_as_read(notification_id)

    def mark_as_unread(self, notification_id):
        return self.manager.mark_as_unread(notification_id)

    def delete_notification(self, notification_id):
        return self.manager.delete_notification(notification_id)

    def deliver_notification(self, notification_id):
        notification = self.manager.get_notification(notification_id)

        channel_name = notification["channel"]

        if not channel_name:
            raise NotificationDeliveryError(
                "Notification does not have a delivery channel."
            )

        callback = self.registered_channels.get(channel_name)

        if callback is None:
            self.manager.update_status(
                notification_id,
                "failed",
                error=f"Channel unavailable: {channel_name}"
            )

            raise NotificationDeliveryError(
                f"Channel unavailable: {channel_name}"
            )

        try:
            callback(
                notification["title"],
                notification["message"]
            )

            delivered_at = datetime.now(timezone.utc).isoformat()

            self.manager.update_status(
                notification_id,
                "delivered",
                delivered_at=delivered_at
            )

            return True

        except Exception as error:
            self.manager.update_status(
                notification_id,
                "failed",
                error=str(error)
            )

            raise NotificationDeliveryError(
                f"Notification delivery failed: {error}"
            ) from error

    def _scheduled_delivery(self, notification_id):
        return self.deliver_notification(notification_id)

    def schedule_notification(self, notification_id, run_at):
        if self.scheduling_service is None:
            raise NotificationServiceError(
                "SchedulingService has not been connected."
            )

        notification = self.manager.get_notification(notification_id)

        if not notification["channel"]:
            raise NotificationDeliveryError(
                "A delivery channel is required for scheduled notifications."
            )

        if notification["channel"] not in self.registered_channels:
            raise NotificationChannelError(
                f"Channel unavailable: {notification['channel']}"
            )

        if notification["status"] != "pending":
            raise NotificationServiceError(
                "Only pending notifications can be scheduled."
            )

        job_id = self.scheduling_service.schedule(
            self.SCHEDULER_ACTION,
            run_at,
            {"notification_id": notification_id}
        )

        self.manager.set_scheduled_job(notification_id, job_id)

        return job_id
