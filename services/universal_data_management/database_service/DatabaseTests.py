
import unittest
import tempfile

from pathlib import Path

from .DatabaseService import DatabaseService
from .DatabaseManager import DatabaseManager
from .DatabaseExceptions import (
    DatabaseServiceError,
    DatabaseQueryError,
    DatabaseTableError
)


class DatabaseTests(unittest.TestCase):

    def setUp(self):
        """Create a fresh temporary database for every test."""

        self.temp_directory = tempfile.TemporaryDirectory()

        self.database_path = (
            Path(self.temp_directory.name) / "test.db"
        )

        self.database_service = DatabaseService(
            self.database_path
        )

        self.database_manager = DatabaseManager(
            self.database_service
        )

    def tearDown(self):
        """Close connections and remove temporary files."""

        self.database_service.close()
        self.temp_directory.cleanup()

    # --------------------------------------------------
    # CONNECTION TESTS
    # --------------------------------------------------

    def test_connection(self):
        self.assertTrue(
            self.database_service.is_connected()
        )

    def test_reconnection(self):
        self.database_service.close()

        self.assertFalse(
            self.database_service.is_connected()
        )

        self.database_service.reconnect()

        self.assertTrue(
            self.database_service.is_connected()
        )

    def test_multiple_database_files(self):
        second_path = (
            Path(self.temp_directory.name) / "second.db"
        )

        second_service = DatabaseService(second_path)
        second_manager = DatabaseManager(second_service)

        try:
            self.database_manager.create_table(
                "first_table",
                ["id INTEGER PRIMARY KEY"]
            )

            second_manager.create_table(
                "second_table",
                ["id INTEGER PRIMARY KEY"]
            )

            self.assertTrue(
                self.database_manager.table_exists("first_table")
            )

            self.assertFalse(
                self.database_manager.table_exists("second_table")
            )

            self.assertTrue(
                second_manager.table_exists("second_table")
            )

            self.assertFalse(
                second_manager.table_exists("first_table")
            )

        finally:
            second_service.close()

    # --------------------------------------------------
    # TABLE TESTS
    # --------------------------------------------------

    def test_create_table(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT NOT NULL"
            ]
        )

        self.assertTrue(
            self.database_manager.table_exists("users")
        )

    def test_create_multiple_tables(self):
        self.database_manager.create_tables({
            "users": [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ],
            "products": [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        })

        self.assertTrue(
            self.database_manager.table_exists("users")
        )

        self.assertTrue(
            self.database_manager.table_exists("products")
        )

    def test_drop_table(self):
        self.database_manager.create_table(
            "users",
            ["id INTEGER PRIMARY KEY"]
        )

        self.database_manager.drop_table("users")

        self.assertFalse(
            self.database_manager.table_exists("users")
        )

    def test_drop_multiple_tables(self):
        self.database_manager.create_tables({
            "users": ["id INTEGER PRIMARY KEY"],
            "products": ["id INTEGER PRIMARY KEY"]
        })

        self.database_manager.drop_tables([
            "users",
            "products"
        ])

        self.assertFalse(
            self.database_manager.table_exists("users")
        )

        self.assertFalse(
            self.database_manager.table_exists("products")
        )

    def test_get_columns(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT NOT NULL"
            ]
        )

        columns = self.database_manager.get_columns("users")

        column_names = [
            column["name"] for column in columns
        ]

        self.assertIn("id", column_names)
        self.assertIn("name", column_names)

    def test_duplicate_table_creation(self):
        self.database_manager.create_table(
            "users",
            ["id INTEGER PRIMARY KEY"]
        )

        with self.assertRaises(DatabaseServiceError):
            self.database_manager.create_table(
                "users",
                ["id INTEGER PRIMARY KEY"]
            )

        self.assertTrue(
            self.database_manager.table_exists("users")
        )

    def test_invalid_table_identifier(self):
        with self.assertRaises(DatabaseServiceError):
            self.database_manager.create_table(
                "invalid-table-name",
                ["id INTEGER PRIMARY KEY"]
            )

    # --------------------------------------------------
    # QUERY TESTS
    # --------------------------------------------------

    def test_insert_and_fetch_one(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        )

        self.database_manager.execute(
            "INSERT INTO users (name) VALUES (?)",
            ("Nova",)
        )

        user = self.database_manager.fetch_one(
            "SELECT * FROM users WHERE name = ?",
            ("Nova",)
        )

        self.assertIsNotNone(user)
        self.assertEqual(user["name"], "Nova")

    def test_fetch_all(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        )

        self.database_manager.execute_many(
            "INSERT INTO users (name) VALUES (?)",
            [
                ("Alice",),
                ("Bob",),
                ("Charlie",)
            ]
        )

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 3)

    def test_invalid_sql(self):
        with self.assertRaises(DatabaseQueryError):
            self.database_manager.execute(
                "THIS IS NOT VALID SQL"
            )

    # --------------------------------------------------
    # FOREIGN KEY TESTS
    # --------------------------------------------------

    def test_foreign_key_enforcement(self):
        self.database_manager.create_table(
            "parents",
            [
                "id INTEGER PRIMARY KEY"
            ]
        )

        self.database_manager.create_table(
            "children",
            [
                "id INTEGER PRIMARY KEY",
                "parent_id INTEGER REFERENCES parents(id)"
            ]
        )

        with self.assertRaises(DatabaseQueryError):
            self.database_manager.execute(
                "INSERT INTO children (parent_id) VALUES (?)",
                (999,)
            )

        children = self.database_manager.fetch_all(
            "SELECT * FROM children"
        )

        self.assertEqual(len(children), 0)

    # --------------------------------------------------
    # BULK OPERATION TESTS
    # --------------------------------------------------

    def test_execute_many(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        )

        self.database_manager.execute_many(
            "INSERT INTO users (name) VALUES (?)",
            [
                ("Alice",),
                ("Bob",),
                ("Charlie",)
            ]
        )

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 3)

    def test_execute_many_rollback_on_failure(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT UNIQUE"
            ]
        )

        with self.assertRaises(DatabaseQueryError):
            self.database_manager.execute_many(
                "INSERT INTO users (name) VALUES (?)",
                [
                    ("Alice",),
                    ("Bob",),
                    ("Alice",)
                ]
            )

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 0)

    # --------------------------------------------------
    # TRANSACTION TESTS
    # --------------------------------------------------

    def test_transaction_rollback(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        )

        self.database_manager.begin_transaction()

        self.database_manager.execute(
            "INSERT INTO users (name) VALUES (?)",
            ("Nova",)
        )

        self.database_manager.rollback()

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 0)

    def test_transaction_commit(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT"
            ]
        )

        self.database_manager.begin_transaction()

        self.database_manager.execute(
            "INSERT INTO users (name) VALUES (?)",
            ("Nova",)
        )

        self.database_manager.commit()

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 1)

    def test_transaction_rollback_after_failed_query(self):
        self.database_manager.create_table(
            "users",
            [
                "id INTEGER PRIMARY KEY",
                "name TEXT UNIQUE"
            ]
        )

        self.database_manager.begin_transaction()

        self.database_manager.execute(
            "INSERT INTO users (name) VALUES (?)",
            ("Alice",)
        )

        with self.assertRaises(DatabaseQueryError):
            self.database_manager.execute(
                "INSERT INTO users (name) VALUES (?)",
                ("Alice",)
            )

        self.database_manager.rollback()

        users = self.database_manager.fetch_all(
            "SELECT * FROM users"
        )

        self.assertEqual(len(users), 0)

    # --------------------------------------------------
    # TEST RUNNER
    # --------------------------------------------------

    @staticmethod
    def run_tests():
        """Run the complete DatabaseService test suite."""

        suite = unittest.TestLoader().loadTestsFromTestCase(
            DatabaseTests
        )

        result = unittest.TextTestRunner(
            verbosity=2
        ).run(suite)

        return result.wasSuccessful()


if __name__ == "__main__":
    DatabaseTests.run_tests()
