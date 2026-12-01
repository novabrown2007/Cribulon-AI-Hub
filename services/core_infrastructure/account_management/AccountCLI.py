import shlex


class AccountCLI:
    """Interactive command-line interface for Account Management."""

    def __init__(self, account_service, account_manager):
        self.account_service = account_service
        self.account_manager = account_manager
        self.running = True

    @staticmethod
    def show_help():
        print("""
Account Management CLI

Commands:
  help
      Display available commands.

  create <identity_id> [account_type]
      Create an account for an existing identity.

  get <account_id>
      Display an account.

  get-identity <identity_id>
      Find an account by its identity ID.

  list [status]
      List all accounts, optionally filtered by status.

  update-type <account_id> <account_type>
      Change an account's type.

  suspend <account_id>
      Suspend an active account.

  reactivate <account_id>
      Reactivate a suspended account.

  close <account_id>
      Permanently close an account.

  delete <account_id>
      Permanently delete an account record.

  back
      Return to the central application CLI.

  exit
      Exit this CLI.
""")

    @staticmethod
    def _display_account(account):
        print("\nAccount")
        print("------------------------------")
        print(f"Account ID:  {account['account_id']}")
        print(f"Identity ID: {account['identity_id']}")
        print(f"Type:        {account['account_type']}")
        print(f"Status:      {account['status']}")
        print(f"Created:     {account['created_at']}")
        print(f"Updated:     {account['updated_at']}")
        print(f"Metadata:    {account['metadata']}")
        print("------------------------------\n")

    def handle_command(self, command):
        if not command or not command.strip():
            return

        try:
            parts = shlex.split(command)
        except ValueError as exc:
            print(f"Invalid command syntax: {exc}")
            return

        if not parts:
            return

        action = parts[0].lower()
        arguments = parts[1:]

        try:
            if action == "help":
                self.show_help()

            elif action == "create":
                if len(arguments) not in (1, 2):
                    print(
                        "Usage: create <identity_id> [account_type]"
                    )
                    return

                account_type = (
                    arguments[1] if len(arguments) == 2
                    else "personal"
                )

                account = self.account_manager.create_account(
                    arguments[0],
                    account_type
                )

                print("Account created successfully.")
                self._display_account(account)

            elif action == "get":
                if len(arguments) != 1:
                    print("Usage: get <account_id>")
                    return

                account = self.account_manager.get_account(
                    arguments[0]
                )

                self._display_account(account)

            elif action == "get-identity":
                if len(arguments) != 1:
                    print("Usage: get-identity <identity_id>")
                    return

                account = self.account_manager.get_account_by_identity(
                    arguments[0]
                )

                self._display_account(account)

            elif action == "list":
                if len(arguments) > 1:
                    print("Usage: list [status]")
                    return

                status = arguments[0] if arguments else None

                accounts = self.account_manager.list_accounts(status)

                if not accounts:
                    print("No accounts found.")
                    return

                for account in accounts:
                    self._display_account(account)

            elif action == "update-type":
                if len(arguments) != 2:
                    print(
                        "Usage: update-type <account_id> <account_type>"
                    )
                    return

                account = self.account_manager.update_account(
                    arguments[0],
                    account_type=arguments[1]
                )

                print("Account type updated.")
                self._display_account(account)

            elif action == "suspend":
                if len(arguments) != 1:
                    print("Usage: suspend <account_id>")
                    return

                account = self.account_manager.suspend_account(
                    arguments[0]
                )

                print("Account suspended.")
                self._display_account(account)

            elif action == "reactivate":
                if len(arguments) != 1:
                    print("Usage: reactivate <account_id>")
                    return

                account = self.account_manager.reactivate_account(
                    arguments[0]
                )

                print("Account reactivated.")
                self._display_account(account)

            elif action == "close":
                if len(arguments) != 1:
                    print("Usage: close <account_id>")
                    return

                account = self.account_manager.close_account(
                    arguments[0]
                )

                print("Account closed.")
                self._display_account(account)

            elif action == "delete":
                if len(arguments) != 1:
                    print("Usage: delete <account_id>")
                    return

                confirmation = input(
                    "Permanently delete this account? (yes/no): "
                ).strip().lower()

                if confirmation != "yes":
                    print("Deletion cancelled.")
                    return

                self.account_manager.delete_account(arguments[0])
                print("Account deleted.")

            elif action == "back":
                self.running = False

            elif action == "exit":
                self.running = False

            else:
                print(
                    f"Unknown command: {action}. "
                    "Type 'help' for available commands."
                )

        except Exception as exc:
            print(f"Error: {exc}")

    def run(self):
        self.running = True

        print("\nAccount Management CLI")
        print("Type 'help' for commands or 'back' to return.\n")

        while self.running:
            try:
                command = input("Account Management> ")
                self.handle_command(command)

            except KeyboardInterrupt:
                print("\nReturning from Account Management CLI.")
                self.running = False