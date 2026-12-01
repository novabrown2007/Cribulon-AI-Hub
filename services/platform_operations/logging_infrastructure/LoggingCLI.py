
class LoggingCLI:

    def __init__(self, logging_manager):

        self.logging_manager = logging_manager

    def show_help(self):

        print("\nLogging Infrastructure CLI")
        print("---------------------------")
        print("help              - Show available commands")
        print("status            - Show logging configuration")
        print("loggers           - List registered loggers")
        print("level <LEVEL>     - Change logging level")
        print("test              - Generate test log entries")
        print("back              - Return to application hub")
        print("exit              - Return to application hub")
        print()

    def show_status(self):

        status = self.logging_manager.get_status()

        print("\nLogging Configuration")
        print("---------------------")

        for key, value in status.items():
            print(f"{key}: {value}")

        print()

    def show_loggers(self):

        loggers = self.logging_manager.list_loggers()

        print("\nRegistered Loggers")
        print("------------------")

        if not loggers:
            print("No loggers registered.")

        else:
            for logger in loggers:
                print(logger)

        print()

    def test_logging(self):

        logger = self.logging_manager.get_logger(
            "logging_test"
        )

        logger.debug("Debug test message.")
        logger.info("Information test message.")
        logger.warning("Warning test message.")
        logger.error("Error test message.")

        print("Test log messages generated.")

    def handle_command(self, command):

        parts = command.strip().split()

        if not parts:
            return True

        action = parts[0].lower()

        if action in ("back", "home", "exit", "quit", "stop"):
            return False

        elif action == "help":
            self.show_help()

        elif action == "status":
            self.show_status()

        elif action == "loggers":
            self.show_loggers()

        elif action == "level":

            if len(parts) != 2:
                print("Usage: level <DEBUG|INFO|WARNING|ERROR|CRITICAL>")
                return True

            try:
                self.logging_manager.set_level(parts[1])
                print(f"Logging level changed to {parts[1].upper()}.")

            except Exception as error:
                print(f"Error: {error}")

        elif action == "test":
            self.test_logging()

        else:
            print(f"Unknown command: {action}")

        return True

    def start(self):

        print("\nLogging Infrastructure CLI")
        print("Type 'help' for commands or 'back' to return.")

        running = True

        while running:

            try:
                command = input("Logging> ")
                running = self.handle_command(command)

            except KeyboardInterrupt:
                print("\nReturning to application hub.")
                break

        print("Logging CLI closed.")
