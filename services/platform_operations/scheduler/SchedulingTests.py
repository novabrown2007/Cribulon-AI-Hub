import unittest

from datetime import datetime, timedelta, timezone
from pathlib import Path

from testing.execution.TestCase import TestCase

from services.universal_data_management.database_service import (
    DatabaseService,
    DatabaseManager
)

from .SchedulingService import SchedulingService

from .SchedulingExceptions import (
    ActionRegistrationError,
    JobSchedulingError,
    JobNotFoundError,
    SchedulingServiceError
)


class SchedulingTests(TestCase):

    def setUp(self):
        super().setUp()

        database_directory = Path(
            self.create_temporary_directory("scheduler_database")
        )

        self.database = DatabaseService(
            database_directory / "scheduling_test.db"
        )
        self.addCleanup(self.database.close)

        self.manager = DatabaseManager(self.database)
        self.scheduler = SchedulingService(self.manager)
        self.executed_results = []

    # --------------------------------------------------
    # TEST HELPERS
    # --------------------------------------------------

    def sample_action(self, message):
        self.executed_results.append(message)

    def future_time(self, minutes=5):
        return datetime.now(timezone.utc) + timedelta(
            minutes=minutes
        )

    def make_due(self, job_id):
        past_time = (
            datetime.now(timezone.utc) - timedelta(seconds=5)
        ).isoformat()

        self.manager.execute(
            """
            UPDATE scheduled_jobs
            SET run_at = ?
            WHERE id = ?
            """,
            (past_time, job_id)
        )

    # --------------------------------------------------
    # ACTION REGISTRATION
    # --------------------------------------------------

    def test_register_action(self):
        result = self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        self.assertTrue(result)
        self.assertIn(
            "sample_action",
            self.scheduler.get_registered_actions()
        )

    def test_duplicate_action_registration(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        with self.assertRaises(ActionRegistrationError):
            self.scheduler.register_action(
                "sample_action",
                self.sample_action
            )

    def test_invalid_action_registration(self):
        with self.assertRaises(ActionRegistrationError):
            self.scheduler.register_action(
                "invalid action",
                self.sample_action
            )

    def test_non_callable_action_registration(self):
        with self.assertRaises(ActionRegistrationError):
            self.scheduler.register_action(
                "sample_action",
                "not a function"
            )

    def test_unregister_action(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        result = self.scheduler.unregister_action("sample_action")
        self.assertTrue(result)
        self.assertNotIn(
            "sample_action",
            self.scheduler.get_registered_actions()
        )

    # --------------------------------------------------
    # JOB SCHEDULING
    # --------------------------------------------------

    def test_schedule_job(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time(),
            {"message": "Hello"}
        )
        self.assertIsInstance(job_id, int)
        self.assertGreater(job_id, 0)

    def test_schedule_job_with_default_parameters(self):
        self.scheduler.register_action(
            "sample_action",
            lambda: None
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        job = self.scheduler.get_job(job_id)
        self.assertEqual(job["parameters"], {})

    def test_schedule_unregistered_action(self):
        with self.assertRaises(ActionRegistrationError):
            self.scheduler.schedule(
                "missing_action",
                self.future_time()
            )

    def test_schedule_without_timezone(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        naive_datetime = datetime.now() + timedelta(minutes=5)
        with self.assertRaises(JobSchedulingError):
            self.scheduler.schedule(
                "sample_action",
                naive_datetime
            )

    def test_schedule_in_the_past(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        past_datetime = (
            datetime.now(timezone.utc) - timedelta(minutes=5)
        )
        with self.assertRaises(JobSchedulingError):
            self.scheduler.schedule(
                "sample_action",
                past_datetime
            )

    def test_invalid_job_parameters(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        with self.assertRaises(JobSchedulingError):
            self.scheduler.schedule(
                "sample_action",
                self.future_time(),
                {"invalid": {1, 2, 3}}
            )

    # --------------------------------------------------
    # JOB INSPECTION
    # --------------------------------------------------

    def test_get_job(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time(),
            {"message": "Hello"}
        )
        job = self.scheduler.get_job(job_id)
        self.assertEqual(job["id"], job_id)
        self.assertEqual(job["action_name"], "sample_action")
        self.assertEqual(job["parameters"], {"message": "Hello"})
        self.assertEqual(job["status"], "pending")

    def test_get_missing_job(self):
        with self.assertRaises(JobNotFoundError):
            self.scheduler.get_job(99999)

    def test_get_jobs(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        jobs = self.scheduler.get_jobs()
        self.assertEqual(len(jobs), 1)

    def test_filter_jobs_by_status(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        pending_jobs = self.scheduler.get_jobs("pending")
        completed_jobs = self.scheduler.get_jobs("completed")
        self.assertEqual(len(pending_jobs), 1)
        self.assertEqual(len(completed_jobs), 0)

    def test_invalid_job_status_filter(self):
        with self.assertRaises(SchedulingServiceError):
            self.scheduler.get_jobs("unknown")

    # --------------------------------------------------
    # JOB CANCELLATION
    # --------------------------------------------------

    def test_cancel_job(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        result = self.scheduler.cancel_job(job_id)
        self.assertTrue(result)
        job = self.scheduler.get_job(job_id)
        self.assertEqual(job["status"], "cancelled")

    def test_cancel_completed_job(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        self.make_due(job_id)
        self.scheduler.run_due_jobs()
        with self.assertRaises(JobSchedulingError):
            self.scheduler.cancel_job(job_id)

    def test_cancel_missing_job(self):
        with self.assertRaises(JobNotFoundError):
            self.scheduler.cancel_job(99999)

    # --------------------------------------------------
    # JOB EXECUTION
    # --------------------------------------------------

    def test_execute_due_job(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time(),
            {"message": "Executed"}
        )
        self.make_due(job_id)
        results = self.scheduler.run_due_jobs()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["status"], "completed")
        self.assertEqual(self.executed_results, ["Executed"])
        job = self.scheduler.get_job(job_id)
        self.assertEqual(job["status"], "completed")
        self.assertIsNotNone(job["started_at"])
        self.assertIsNotNone(job["completed_at"])

    def test_future_job_is_not_executed(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        results = self.scheduler.run_due_jobs()
        self.assertEqual(results, [])
        self.assertEqual(self.executed_results, [])

    def test_cancelled_job_is_not_executed(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time(),
            {"message": "Should not execute"}
        )
        self.make_due(job_id)
        self.scheduler.cancel_job(job_id)
        results = self.scheduler.run_due_jobs()
        self.assertEqual(results, [])
        self.assertEqual(self.executed_results, [])

    def test_failed_action(self):
        def failing_action():
            raise RuntimeError("Intentional test failure")

        self.scheduler.register_action(
            "failing_action",
            failing_action
        )
        job_id = self.scheduler.schedule(
            "failing_action",
            self.future_time()
        )
        self.make_due(job_id)
        results = self.scheduler.run_due_jobs()
        self.assertEqual(results[0]["status"], "failed")
        job = self.scheduler.get_job(job_id)
        self.assertEqual(job["status"], "failed")
        self.assertIn("Intentional test failure", job["error"])

    def test_unregistered_action_during_execution(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time()
        )
        self.make_due(job_id)

        restarted_scheduler = SchedulingService(self.manager)
        results = restarted_scheduler.run_due_jobs()

        self.assertEqual(results[0]["status"], "failed")
        job = restarted_scheduler.get_job(job_id)
        self.assertEqual(job["status"], "failed")
        self.assertIn("not registered", job["error"])

    # --------------------------------------------------
    # DATABASE PERSISTENCE
    # --------------------------------------------------

    def test_jobs_survive_service_reinitialization(self):
        self.scheduler.register_action(
            "sample_action",
            self.sample_action
        )
        job_id = self.scheduler.schedule(
            "sample_action",
            self.future_time(),
            {"message": "Persistent"}
        )
        new_scheduler = SchedulingService(self.manager)
        job = new_scheduler.get_job(job_id)
        self.assertEqual(
            job["parameters"],
            {"message": "Persistent"}
        )
        self.assertEqual(job["status"], "pending")


if __name__ == "__main__":
    unittest.main(verbosity=2)
