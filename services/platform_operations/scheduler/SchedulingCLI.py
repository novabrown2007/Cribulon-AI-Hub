
import json

from datetime import datetime

from .SchedulingExceptions import SchedulingServiceError


class SchedulingCLI:

    def __init__(self, scheduling_service):
        self.scheduling_service = scheduling_service

    # --------------------------------------------------
    # COMMAND HANDLING
    # --------------------------------------------------

    def handle_command(self, command):
        """Receive and process scheduling CLI commands."""

        command = command.strip()

        if not command:
            return

        parts = command.split(maxsplit=1)

        action = parts[0].lower()
        arguments = parts[1] if len(parts) > 1 else ""

        commands = {
            "help": self.show_help,
            "actions": self.show_actions,
            "jobs": self.show_jobs,
            "show": self.show_job,
            "schedule": self.schedule_job,
            "cancel": self.cancel_job,
            "run": self.run_due_jobs,
            "test": self.run_tests,
        }

        handler = commands.get(action)

        if handler is None:
            print(f"Unknown scheduling command: {action}")
            print("Type 'help' to see available commands.")
            return

        try:
            handler(arguments)

        except SchedulingServiceError as error:
            print(f"Scheduling error: {error}")

        except (ValueError, json.JSONDecodeError) as error:
            print(f"Invalid input: {error}")

        except Exception as error:
            print(f"Unexpected CLI error: {error}")

    # --------------------------------------------------
    # HELP
    # --------------------------------------------------

    def show_help(self, arguments=""):
        print("""
Scheduling Service Commands
----------------------------

help
    Display available commands.

actions
    List registered actions.

jobs
    List all scheduled jobs.

jobs <status>
    List jobs with a specific status.

show <job_id>
    Display details about a scheduled job.

schedule <action> <datetime> <JSON>
    Schedule a registered action.

cancel <job_id>
    Cancel a pending job.

run
    Execute jobs that are due.

test
    Run automated SchedulingService tests.

back
    Return to Cribulon AI Hub.

SCHEDULE EXAMPLE

schedule greet 2026-11-30T09:00:00+00:00 {"name":"Nova"}

DATETIME REQUIREMENTS

Use ISO 8601 format with a timezone offset.
UTC example: 2026-11-30T09:00:00+00:00

JOB STATUSES

pending
running
completed
cancelled
failed
        """)

    # --------------------------------------------------
    # ACTION INSPECTION
    # --------------------------------------------------

    def show_actions(self, arguments=""):
        actions = self.scheduling_service.get_registered_actions()

        if not actions:
            print("No actions are currently registered.")
            return

        print("\nRegistered Actions")
        print("------------------")

        for action in actions:
            print(f"- {action}")

    # --------------------------------------------------
    # JOB INSPECTION
    # --------------------------------------------------

    def show_jobs(self, arguments=""):
        status = arguments.strip() or None

        jobs = self.scheduling_service.get_jobs(status)

        if not jobs:
            print("No matching scheduled jobs found.")
            return

        print("\nScheduled Jobs")
        print("--------------")

        for job in jobs:
            print(
                f"ID: {job['id']} | "
                f"Action: {job['action_name']} | "
                f"Run at: {job['run_at']} | "
                f"Status: {job['status']}"
            )

        print(f"\nTotal jobs: {len(jobs)}")

    def show_job(self, arguments=""):
        if not arguments.strip():
            print("Usage: show <job_id>")
            return

        job_id = int(arguments.strip())

        job = self.scheduling_service.get_job(job_id)

        print(f"\nScheduled Job #{job['id']}")
        print("--------------------------")
        print(f"Action: {job['action_name']}")
        print(f"Status: {job['status']}")
        print(f"Scheduled time: {job['run_at']}")
        print(f"Created: {job['created_at']}")
        print(f"Started: {job['started_at']}")
        print(f"Completed: {job['completed_at']}")
        print(f"Parameters: {json.dumps(job['parameters'], indent=2)}")
        print(f"Error: {job['error']}")

    # --------------------------------------------------
    # JOB SCHEDULING
    # --------------------------------------------------

    def schedule_job(self, arguments=""):
        parts = arguments.split(maxsplit=2)

        if len(parts) < 2:
            print(
                "Usage: schedule <action> "
                "<ISO datetime> <JSON parameters>"
            )
            return

        action_name = parts[0]
        datetime_string = parts[1]
        parameters_string = parts[2] if len(parts) > 2 else "{}"

        run_at = datetime.fromisoformat(datetime_string)

        parameters = json.loads(parameters_string)

        job_id = self.scheduling_service.schedule(
            action_name,
            run_at,
            parameters
        )

        print(f"Job scheduled successfully. Job ID: {job_id}")

    # --------------------------------------------------
    # JOB CANCELLATION
    # --------------------------------------------------

    def cancel_job(self, arguments=""):
        if not arguments.strip():
            print("Usage: cancel <job_id>")
            return

        job_id = int(arguments.strip())

        self.scheduling_service.cancel_job(job_id)

        print(f"Job cancelled successfully: {job_id}")

    # --------------------------------------------------
    # JOB EXECUTION
    # --------------------------------------------------

    def run_due_jobs(self, arguments=""):
        results = self.scheduling_service.run_due_jobs()

        if not results:
            print("No jobs are currently due.")
            return

        print("\nJob Execution Results")
        print("---------------------")

        for result in results:
            print(
                f"Job {result['job_id']}: "
                f"{result['status']}"
            )

            if result.get("error"):
                print(f"Error: {result['error']}")

    # --------------------------------------------------
    # AUTOMATED TESTS
    # --------------------------------------------------

    def run_tests(self, arguments=""):
        from .SchedulingTests import SchedulingTests

        print("\nRunning SchedulingService tests...\n")

        success = SchedulingTests.run_tests()

        if success:
            print("\nAll SchedulingService tests passed!")
        else:
            print("\nSome SchedulingService tests failed.")

    # --------------------------------------------------
    # INTERACTIVE MODE
    # --------------------------------------------------

    def start(self):
        """Start an interactive scheduling CLI session."""

        print("Scheduling Service CLI")
        print("Type 'help' for commands or 'back' to return.")

        while True:
            try:
                command = input("\nscheduling> ").strip()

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
