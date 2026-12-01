
import json
from datetime import datetime, timezone

from .SchedulingExceptions import (
    SchedulingServiceError,
    ActionRegistrationError,
    JobSchedulingError,
    JobNotFoundError,
    JobExecutionError
)


class SchedulingService:

    VALID_STATUSES = (
        "pending",
        "running",
        "completed",
        "cancelled",
        "failed"
    )

    def __init__(self, database_manager):
        self.database_manager = database_manager
        self.registered_actions = {}

        self._initialize_database()

    # --------------------------------------------------
    # INTERNAL HELPERS
    # --------------------------------------------------

    @staticmethod
    def _utc_now():
        """Return the current UTC time as an aware datetime."""

        return datetime.now(timezone.utc)

    @staticmethod
    def _format_datetime(value):
        """Convert an aware datetime into a normalized UTC ISO string."""

        if not isinstance(value, datetime):
            raise ValueError("A datetime object is required.")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Datetime must include timezone information."
            )

        return value.astimezone(timezone.utc).isoformat()

    @staticmethod
    def _parse_parameters(parameters):
        """Validate and serialize job parameters."""

        if parameters is None:
            parameters = {}

        if not isinstance(parameters, dict):
            raise JobSchedulingError(
                "Job parameters must be provided as a dictionary."
            )

        try:
            return json.dumps(parameters)

        except (TypeError, ValueError) as error:
            raise JobSchedulingError(
                f"Job parameters must be JSON serializable: {error}"
            ) from error

    def _initialize_database(self):
        """Create the scheduled jobs table if it does not exist."""

        if self.database_manager.table_exists("scheduled_jobs"):
            return

        self.database_manager.create_table(
            "scheduled_jobs",
            {
                "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
                "action_name": "TEXT NOT NULL",
                "parameters": "TEXT NOT NULL",
                "run_at": "TEXT NOT NULL",
                "status": "TEXT NOT NULL DEFAULT 'pending'",
                "created_at": "TEXT NOT NULL",
                "started_at": "TEXT",
                "completed_at": "TEXT",
                "error": "TEXT"
            }
        )

    def _get_job_row(self, job_id):
        """Retrieve a job by its ID."""

        row = self.database_manager.fetch_one(
            """
            SELECT *
            FROM scheduled_jobs
            WHERE id = ?
            """,
            (job_id,)
        )

        if row is None:
            raise JobNotFoundError(
                f"Scheduled job not found: {job_id}"
            )

        return dict(row)

    # --------------------------------------------------
    # ACTION REGISTRATION
    # --------------------------------------------------

    def register_action(self, action_name, callback):
        """Register an approved function for scheduled execution."""

        if not isinstance(action_name, str) or not action_name.strip():
            raise ActionRegistrationError(
                "Action name must be a non-empty string."
            )

        action_name = action_name.strip()

        if not action_name.replace("_", "").isalnum():
            raise ActionRegistrationError(
                "Action names may only contain letters, numbers, and underscores."
            )

        if not callable(callback):
            raise ActionRegistrationError(
                "Registered action must be callable."
            )

        if action_name in self.registered_actions:
            raise ActionRegistrationError(
                f"Action is already registered: {action_name}"
            )

        self.registered_actions[action_name] = callback

        return True

    def unregister_action(self, action_name):
        """Remove a registered action."""

        if action_name not in self.registered_actions:
            raise ActionRegistrationError(
                f"Action is not registered: {action_name}"
            )

        del self.registered_actions[action_name]

        return True

    def get_registered_actions(self):
        """Return the names of all registered actions."""

        return list(self.registered_actions.keys())

    # --------------------------------------------------
    # JOB SCHEDULING
    # --------------------------------------------------

    def schedule(
        self,
        action_name,
        run_at,
        parameters=None
    ):
        """Schedule a registered action for a future time."""

        if action_name not in self.registered_actions:
            raise ActionRegistrationError(
                f"Action is not registered: {action_name}"
            )

        try:
            run_at_string = self._format_datetime(run_at)
            parameters_string = self._parse_parameters(parameters)

        except ValueError as error:
            raise JobSchedulingError(str(error)) from error

        if run_at.astimezone(timezone.utc) <= self._utc_now():
            raise JobSchedulingError(
                "Scheduled time must be in the future."
            )

        created_at = self._format_datetime(self._utc_now())

        self.database_manager.execute(
            """
            INSERT INTO scheduled_jobs (
                action_name,
                parameters,
                run_at,
                status,
                created_at
            )
            VALUES (?, ?, ?, 'pending', ?)
            """,
            (
                action_name,
                parameters_string,
                run_at_string,
                created_at
            )
        )

        result = self.database_manager.fetch_one(
            "SELECT last_insert_rowid() AS id"
        )

        return result["id"]

    # --------------------------------------------------
    # JOB INSPECTION
    # --------------------------------------------------

    def get_job(self, job_id):
        """Retrieve details about a scheduled job."""

        job = self._get_job_row(job_id)

        job["parameters"] = json.loads(job["parameters"])

        return job

    def get_jobs(self, status=None):
        """Retrieve scheduled jobs, optionally filtered by status."""

        if status is not None:
            if status not in self.VALID_STATUSES:
                raise SchedulingServiceError(
                    f"Invalid job status: {status}"
                )

            rows = self.database_manager.fetch_all(
                """
                SELECT *
                FROM scheduled_jobs
                WHERE status = ?
                ORDER BY run_at ASC
                """,
                (status,)
            )

        else:
            rows = self.database_manager.fetch_all(
                """
                SELECT *
                FROM scheduled_jobs
                ORDER BY run_at ASC
                """
            )

        jobs = []

        for row in rows:
            job = dict(row)
            job["parameters"] = json.loads(job["parameters"])
            jobs.append(job)

        return jobs

    # --------------------------------------------------
    # JOB CANCELLATION
    # --------------------------------------------------

    def cancel_job(self, job_id):
        """Cancel a pending scheduled job."""

        job = self._get_job_row(job_id)

        if job["status"] != "pending":
            raise JobSchedulingError(
                f"Cannot cancel a job with status: {job['status']}"
            )

        self.database_manager.execute(
            """
            UPDATE scheduled_jobs
            SET status = 'cancelled'
            WHERE id = ?
            AND status = 'pending'
            """,
            (job_id,)
        )

        return True

    # --------------------------------------------------
    # JOB EXECUTION
    # --------------------------------------------------

    def run_due_jobs(self):
        """Execute all pending jobs whose scheduled time has arrived."""

        now = self._format_datetime(self._utc_now())

        due_jobs = self.database_manager.fetch_all(
            """
            SELECT *
            FROM scheduled_jobs
            WHERE status = 'pending'
            AND run_at <= ?
            ORDER BY run_at ASC
            """,
            (now,)
        )

        results = []

        for row in due_jobs:
            job = dict(row)
            job_id = job["id"]

            # Claim the job so it cannot be executed twice
            # by another scheduler instance that claims it afterward.
            claim = self.database_manager.execute(
                """
                UPDATE scheduled_jobs
                SET status = 'running',
                    started_at = ?
                WHERE id = ?
                AND status = 'pending'
                """,
                (now, job_id)
            )

            if claim.rowcount != 1:
                continue

            try:
                callback = self.registered_actions.get(
                    job["action_name"]
                )

                if callback is None:
                    raise JobExecutionError(
                        f"Action is not registered: {job['action_name']}"
                    )

                parameters = json.loads(job["parameters"])

                callback(**parameters)

                self.database_manager.execute(
                    """
                    UPDATE scheduled_jobs
                    SET status = 'completed',
                        completed_at = ?,
                        error = NULL
                    WHERE id = ?
                    """,
                    (
                        self._format_datetime(self._utc_now()),
                        job_id
                    )
                )

                results.append({
                    "job_id": job_id,
                    "status": "completed"
                })

            except Exception as error:
                self.database_manager.execute(
                    """
                    UPDATE scheduled_jobs
                    SET status = 'failed',
                        completed_at = ?,
                        error = ?
                    WHERE id = ?
                    """,
                    (
                        self._format_datetime(self._utc_now()),
                        str(error),
                        job_id
                    )
                )

                results.append({
                    "job_id": job_id,
                    "status": "failed",
                    "error": str(error)
                })

        return results
