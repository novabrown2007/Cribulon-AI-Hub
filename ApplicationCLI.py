
class ApplicationCLI:

    def __init__(self, logger=None):

        self.modules = {}
        self.logger = logger

    def register_module(
        self,
        name,
        cli,
        description=""
    ):

        if not isinstance(name, str) or not name.strip():
            raise ValueError("Module name cannot be empty.")

        name = name.strip().lower()

        if name in self.modules:
            raise ValueError(
                f"Module '{name}' is already registered."
            )

        if not callable(getattr(cli, "start", None)):
            raise TypeError(
                "Registered modules must have a callable start() method."
            )

        self.modules[name] = {
            "cli": cli,
            "description": description
        }

        if self.logger:
            self.logger.info(
                "Registered application module: %s",
                name
            )

    def show_help(self):

        print("\nCribulon AI Hub")
        print("----------------")
        print("help       - Show available commands")
        print("services   - List registered services")
        print("exit       - Close the application")
        print()

    def show_services(self):

        print("\nAvailable Services")
        print("------------------")

        if not self.modules:
            print("No services registered.")

        else:

            for name, module in self.modules.items():

                description = module["description"]

                print(f"{name:<20} {description}")

        print()

    def enter_module(self, name):

        name = name.lower()

        if name not in self.modules:
            print(f"Unknown service: {name}")
            return

        module = self.modules[name]
        cli = module["cli"]

        if self.logger:
            self.logger.info(
                "Entering application module: %s",
                name
            )

        try:
            cli.start()

        except Exception:

            if self.logger:
                self.logger.exception(
                    "Error in application module: %s",
                    name
                )

            raise

        finally:

            if self.logger:
                self.logger.info(
                    "Exited application module: %s",
                    name
                )

    def handle_command(self, command):

        command = command.strip()

        if not command:
            return True

        parts = command.split(maxsplit=1)
        action = parts[0].lower()

        if action in ("exit", "quit", "stop"):

            print("Closing Cribulon AI Hub.")

            if self.logger:
                self.logger.info("Application shutdown requested.")

            return False

        elif action == "help":
            self.show_help()

        elif action == "services":
            self.show_services()

        elif action in self.modules:
            self.enter_module(action)

        else:

            print(f"Unknown command: {action}")

            if self.logger:
                self.logger.warning(
                    "Unknown application command: %s",
                    action
                )

        return True

    def start(self):

        print("\n==============================")
        print("       CRIBULON AI HUB")
        print("==============================")

        print("Type 'help' for available commands.")

        if self.logger:
            self.logger.info("Application started.")

        running = True

        while running:

            try:

                command = input("\nCribulon> ")

                running = self.handle_command(command)

            except KeyboardInterrupt:

                print("\nClosing Cribulon AI Hub.")
                break

            except EOFError:

                print("\nClosing Cribulon AI Hub.")
                break

        if self.logger:
            self.logger.info("Application stopped.")
