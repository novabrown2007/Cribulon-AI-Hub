
from .DatabaseExceptions import DatabaseServiceError


class DatabaseCLI:

    def __init__(self, database_service, database_manager):
        self.database_service = database_service
        self.database_manager = database_manager

    def show_help(self):
        print("""
Database Service Commands
-------------------------
help
status
tables
columns <table>
create <table> <column>:<type>|<column>:<type>
drop <table>
query <SQL>
test
back

Examples:
create users id:INTEGER PRIMARY KEY|name:TEXT NOT NULL
columns users
query SELECT * FROM users
query INSERT INTO users (name) VALUES ('Nova')

Use 'back' to return to Cribulon AI Hub.
""")

    def show_status(self):
        print("Database Service: Connected")
        print(f"Database location: {self.database_service.database_path}")

    def show_tables(self):
        tables = self.database_manager.get_tables()

        if not tables:
            print("No tables found.")
            return

        print("Tables:")
        for table in tables:
            print(f"- {table}")

    def show_columns(self, table_name):
        columns = self.database_manager.get_columns(table_name)

        if not columns:
            print(f"No columns found for table: {table_name}")
            return

        print(f"Columns in {table_name}:")
        for column in columns:
            print(column)

    def create_table(self, arguments):
        parts = arguments.split(maxsplit=1)

        if len(parts) != 2:
            print("Usage: create <table> <column>:<type>|<column>:<type>")
            return

        table_name = parts[0]
        column_definitions = {}

        for definition in parts[1].split("|"):
            if ":" not in definition:
                print(f"Invalid column definition: {definition}")
                return

            column_name, column_type = definition.split(":", 1)
            column_definitions[column_name.strip()] = column_type.strip()

        self.database_manager.create_table(
            table_name,
            column_definitions
        )

        print(f"Table '{table_name}' created successfully.")

    def drop_table(self, table_name):
        self.database_manager.drop_table(table_name)
        print(f"Table '{table_name}' dropped successfully.")

    def execute_query(self, query):
        result = self.database_manager.execute(query)

        if result.description:
            rows = result.fetchall()

            if not rows:
                print("Query executed successfully. No rows returned.")
                return

            for row in rows:
                print(dict(row))
        else:
            print("Query executed successfully.")

    def run_tests(self):
        from .DatabaseTests import run_tests
        run_tests()

    def handle_command(self, command):
        if not command:
            return

        parts = command.split(maxsplit=1)
        action = parts[0].lower()
        arguments = parts[1] if len(parts) > 1 else ""

        try:
            if action == "help":
                self.show_help()

            elif action == "status":
                self.show_status()

            elif action == "tables":
                self.show_tables()

            elif action == "columns":
                if not arguments:
                    print("Usage: columns <table>")
                else:
                    self.show_columns(arguments)

            elif action == "create":
                self.create_table(arguments)

            elif action == "drop":
                if not arguments:
                    print("Usage: drop <table>")
                else:
                    self.drop_table(arguments)

            elif action == "query":
                if not arguments:
                    print("Usage: query <SQL>")
                else:
                    self.execute_query(arguments)

            elif action == "test":
                self.run_tests()

            else:
                print(f"Unknown command: {action}")
                print("Type 'help' for available commands.")

        except DatabaseServiceError as error:
            print(f"Database error: {error}")

        except Exception as error:
            print(f"Error: {error}")

    def start(self):
        """Start the interactive database CLI."""

        print("Database Service CLI")
        print("Type 'help' for commands or 'back' to return.")

        while True:
            try:
                command = input("\ndatabase> ").strip()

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

            except KeyboardInterrupt:
                print("\nReturning to Cribulon AI Hub.")
                break

            except EOFError:
                print("\nReturning to Cribulon AI Hub.")
                break
