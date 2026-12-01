
import json

from .NotificationExceptions import NotificationServiceError


class NotificationCLI:

    def __init__(self, notification_service):
        self.notification_service = notification_service

    def show_help(self):
        print("""
Notification Service Commands
------------------------------

help
    Display available commands.

channels
    List registered delivery channels.

notifications
    List all notifications.

unread
    List unread notifications.

show <id>
    Display a notification.

create <title>|<message>|<priority>|<channel>
    Create a notification.

read <id>
    Mark a notification as read.

unread <id>
    Mark a notification as unread.

delete <id>
    Delete a notification.

deliver <id>
    Deliver a notification immediately.

schedule <id> <ISO datetime>
    Schedule a notification.

test
    Run notification tests.

back
    Return to Cribulon AI Hub.
""")

    def show_channels(self):
        channels = self.notification_service.get_registered_channels()

        if not channels:
            print("No delivery channels registered.")
            return

        for channel in channels:
            print(f"- {channel}")

    def show_notifications(self, unread_only=False):
        notifications = self.notification_service.get_notifications(
            unread_only=unread_only
        )

        if not notifications:
            print("No notifications found.")
            return

        for notification in notifications:
            read_status = (
                "Read" if notification["is_read"] else "Unread"
            )

            print(
                f"[{notification['id']}] "
                f"{notification['title']} | "
                f"{notification['priority']} | "
                f"{notification['status']} | "
                f"{read_status}"
            )

    def show_notification(self, notification_id):
        notification = self.notification_service.get_notification(
            notification_id
        )

        for key, value in notification.items():
            print(f"{key}: {value}")

    def create_notification(self, arguments):
        parts = arguments.split("|", maxsplit=3)

        if len(parts) < 2:
            print(
                "Usage: create <title>|<message>|<priority>|<channel>"
            )
            return

        title = parts[0].strip()
        message = parts[1].strip()
        priority = parts[2].strip() if len(parts) > 2 else "normal"
        channel = parts[3].strip() if len(parts) > 3 else None

        notification_id = self.notification_service.create_notification(
            title,
            message,
            priority,
            channel
        )

        print(f"Notification created. ID: {notification_id}")

    def handle_command(self, command):
        if not command:
            return

        parts = command.split(maxsplit=1)
        action = parts[0].lower()
        arguments = parts[1] if len(parts) > 1 else ""

        try:
            if action == "help":
                self.show_help()

            elif action == "channels":
                self.show_channels()

            elif action == "notifications":
                self.show_notifications()

            elif action == "unread" and not arguments:
                self.show_notifications(unread_only=True)

            elif action == "show":
                self.show_notification(int(arguments))

            elif action == "create":
                self.create_notification(arguments)

            elif action == "read":
                self.notification_service.mark_as_read(int(arguments))
                print("Notification marked as read.")

            elif action == "unread":
                self.notification_service.mark_as_unread(int(arguments))
                print("Notification marked as unread.")

            elif action == "delete":
                self.notification_service.delete_notification(int(arguments))
                print("Notification deleted.")

            elif action == "deliver":
                self.notification_service.deliver_notification(
                    int(arguments)
                )
                print("Notification delivered.")

            elif action == "schedule":
                from datetime import datetime

                schedule_parts = arguments.split(maxsplit=1)

                if len(schedule_parts) != 2:
                    print("Usage: schedule <id> <ISO datetime>")
                    return

                notification_id = int(schedule_parts[0])
                run_at = datetime.fromisoformat(schedule_parts[1])

                job_id = self.notification_service.schedule_notification(
                    notification_id,
                    run_at
                )

                print(f"Notification scheduled. Job ID: {job_id}")

            elif action == "test":
                from .NotificationTests import run_tests
                run_tests()

            else:
                print(f"Unknown command: {action}")
                print("Type 'help' for available commands.")

        except (ValueError, NotificationServiceError) as error:
            print(f"Error: {error}")

        except Exception as error:
            print(f"Unexpected error: {error}")

    def start(self):
        print("Notification Service CLI")
        print("Type 'help' for commands or 'back' to return.")

        while True:
            try:
                command = input("\nnotifications> ").strip()

                if command.lower() in (
                    "back",
                    "home",
                    "exit",
                    "quit",
                    "stop"
                ):
                    print("Returning to Cribulon AI Hub.")
                    break

                self.handle_command(command)

            except (KeyboardInterrupt, EOFError):
                print("\nReturning to Cribulon AI Hub.")
                break
