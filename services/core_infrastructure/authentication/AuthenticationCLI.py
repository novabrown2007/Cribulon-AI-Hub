
from getpass import getpass

from .AuthenticationExceptions import AuthenticationError


class AuthenticationCLI:
    """
    Interactive command-line interface for Authentication.
    """

    def __init__(self, authentication_manager):
        self.manager = authentication_manager

    def start(self):
        print("\n=== Authentication Service ===")

        while True:
            print("\n1. Register password")
            print("2. Authenticate")
            print("3. Validate session")
            print("4. Logout")
            print("5. Change password")
            print("6. Create password reset token")
            print("7. Reset password")
            print("8. List sessions")
            print("9. Revoke all sessions")
            print("0. Back")

            choice = input("\nSelect an option: ").strip()

            try:
                if choice == "1":
                    self._register()

                elif choice == "2":
                    self._authenticate()

                elif choice == "3":
                    self._validate_session()

                elif choice == "4":
                    self._logout()

                elif choice == "5":
                    self._change_password()

                elif choice == "6":
                    self._create_reset_token()

                elif choice == "7":
                    self._reset_password()

                elif choice == "8":
                    self._list_sessions()

                elif choice == "9":
                    self._revoke_all_sessions()

                elif choice == "0" or choice.lower() in (
                    "back", "home", "exit", "quit", "stop"
                ):
                    return

                else:
                    print("Invalid selection.")

            except AuthenticationError as exc:
                print(f"\nAuthentication error: {exc}")

            except Exception as exc:
                print(f"\nUnexpected error: {exc}")

    def _register(self):
        identity_id = input("Identity UUID: ").strip()
        password = getpass("New password: ")

        self.manager.register_password(identity_id, password)
        print("Password registered successfully.")

    def _authenticate(self):
        identity_id = input("Identity UUID: ").strip()
        password = getpass("Password: ")

        result = self.manager.authenticate(identity_id, password)

        print("\nAuthentication successful.")
        print("Session ID:", result["session_id"])
        print("Session token:", result["session_token"])
        print("Expires:", result["expires_at"])

        print("\nKeep the session token private.")

    def _validate_session(self):
        token = getpass("Session token: ")
        result = self.manager.validate_session(token)

        print("Session is valid.")
        print("Identity:", result["identity_id"])
        print("Expires:", result["expires_at"])

    def _logout(self):
        token = getpass("Session token: ")

        self.manager.logout(token)
        print("Session revoked.")

    def _change_password(self):
        identity_id = input("Identity UUID: ").strip()
        current = getpass("Current password: ")
        new = getpass("New password: ")

        self.manager.change_password(identity_id, current, new)
        print("Password changed. All existing sessions were revoked.")

    def _create_reset_token(self):
        identity_id = input("Identity UUID: ").strip()

        token = self.manager.create_password_reset_token(identity_id)

        print("\nPassword reset token:")
        print(token)
        print("\nThis token must be delivered securely.")

    def _reset_password(self):
        token = getpass("Password reset token: ")
        new_password = getpass("New password: ")

        self.manager.reset_password(token, new_password)
        print("Password reset successfully.")

    def _list_sessions(self):
        identity_id = input("Identity UUID: ").strip()
        sessions = self.manager.list_sessions(identity_id)

        if not sessions:
            print("No sessions found.")
            return

        for session in sessions:
            print("\nSession:", session["session_id"])
            print("Created:", session["created_at"])
            print("Expires:", session["expires_at"])
            print("Last activity:", session["last_activity_at"])
            print("Revoked:", session["revoked_at"])

    def _revoke_all_sessions(self):
        identity_id = input("Identity UUID: ").strip()

        self.manager.revoke_all_sessions(identity_id)
        print("All sessions revoked.")
