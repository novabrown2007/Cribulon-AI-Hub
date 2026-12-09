
from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager,
    DatabaseCLI
)

from services.platform_operations.scheduler import (
    SchedulingService,
    SchedulingCLI
)

from services.platform_operations.notification_delivery import (
    NotificationService,
    NotificationCLI
)

from ApplicationCLI import ApplicationCLI


def main():

    # Initialize the database service.
    database = DatabaseService()
    manager = DatabaseManager(database)

    # Initialize the scheduling service.
    scheduling_service = SchedulingService(manager)
    scheduling_cli = SchedulingCLI(scheduling_service)

    # Initialize the notification service.
    notification_service = NotificationService(
        manager,
        scheduling_service
    )
    notification_cli = NotificationCLI(notification_service)

    # Initialize the database CLI.
    database_cli = DatabaseCLI(database, manager)

    # Initialize the central application CLI.
    application = ApplicationCLI()

    # Register available services.
    application.register_module(
        "database",
        database_cli,
        "Database management and operations"
    )

    application.register_module(
        "scheduling",
        scheduling_cli,
        "Scheduling and timed task execution"
    )

    application.register_module(
        "notifications",
        notification_cli,
        "Notification management and delivery"
    )

    # Launch the application.
    try:
        application.start()

    finally:
        database.close()


if __name__ == "__main__":
    main()
