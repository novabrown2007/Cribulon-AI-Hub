
class IdentityCLI:
    def __init__(self, identity_manager):
        self.identity_manager = identity_manager

    @staticmethod
    def display_help():
        print("\nIDENTITY MANAGEMENT")
        print("-------------------")
        print("help                         Show commands")
        print("create                       Create an identity")
        print("list                         List identities")
        print("get <identity_id>            Retrieve an identity")
        print("deactivate <identity_id>     Deactivate an identity")
        print("reactivate <identity_id>     Reactivate an identity")
        print("delete <identity_id>         Delete an identity")
        print("back                         Return to main menu")
        print("exit                         Exit application")

    @staticmethod
    def display_identity(identity):
        print("\nIdentity")
        print("--------")
        print(f"ID:          {identity['identity_id']}")
        print(f"Name:        {identity['display_name']}")
        print(f"Type:        {identity['identity_type']}")
        print(f"Active:      {identity['is_active']}")
        print(f"Created:     {identity['created_at']}")
        print(f"Updated:     {identity['updated_at']}")
        print(f"Metadata:    {identity['metadata']}")

    def create_identity(self):
        display_name = input("Display name: ").strip()
        identity_type = input(
            "Identity type [user]: "
        ).strip() or "user"

        identity = self.identity_manager.create_identity(
            display_name,
            identity_type
        )

        print("\nIdentity created successfully.")
        print(f"Identity ID: {identity['identity_id']}")

    def list_identities(self):
        identities = self.identity_manager.list_identities()

        if not identities:
            print("\nNo identities found.")
            return

        for identity in identities:
            status = "Active" if identity["is_active"] else "Inactive"

            print(
                f"{identity['identity_id']} | "
                f"{identity['display_name']} | "
                f"{identity['identity_type']} | "
                f"{status}"
            )

    def get_identity(self, identity_id):
        identity = self.identity_manager.get_identity(
            identity_id
        )

        self.display_identity(identity)

    def deactivate_identity(self, identity_id):
        identity = self.identity_manager.deactivate_identity(
            identity_id
        )

        print(f"Identity deactivated: {identity['identity_id']}")

    def reactivate_identity(self, identity_id):
        identity = self.identity_manager.reactivate_identity(
            identity_id
        )

        print(f"Identity reactivated: {identity['identity_id']}")

    def delete_identity(self, identity_id):
        confirmation = input(
            "Permanently delete this identity and its stored credentials? (yes/no): "
        ).strip().lower()

        if confirmation != "yes":
            print("Deletion cancelled.")
            return

        self.identity_manager.delete_identity(identity_id)

        print("Identity deleted.")

    def handle_command(self, command):
        parts = command.strip().split()

        if not parts:
            return True

        action = parts[0].lower()
        arguments = parts[1:]

        try:
            if action in ("exit", "quit", "back"):
                return False

            elif action == "help":
                self.display_help()

            elif action == "create":
                self.create_identity()

            elif action == "list":
                self.list_identities()

            elif action == "get" and len(arguments) == 1:
                self.get_identity(arguments[0])

            elif action == "deactivate" and len(arguments) == 1:
                self.deactivate_identity(arguments[0])

            elif action == "reactivate" and len(arguments) == 1:
                self.reactivate_identity(arguments[0])

            elif action == "delete" and len(arguments) == 1:
                self.delete_identity(arguments[0])

            else:
                print("Invalid command. Type 'help'.")

        except Exception as exc:
            print(f"Error: {exc}")

        return True

    def start(self):
        print("\nIdentity Management CLI")
        print("Type 'help' for available commands.")

        running = True

        while running:
            try:
                command = input("\nidentity> ")
                running = self.handle_command(command)

            except KeyboardInterrupt:
                print("\nReturning to application.")
                break
