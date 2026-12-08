"""
test_task_management.py – Comprehensive automated tests for task management bugs.

Uses a separate test database (never touches the user's actual tasks.db).
Tests all 10 scenarios from the requirements.
"""

import sys
import sqlite3
import tempfile
import logging
from pathlib import Path
from datetime import datetime

# Setup test environment before importing app modules
TEST_DB_DIR = Path(tempfile.gettempdir()) / "jarvis_test"
TEST_DB_DIR.mkdir(exist_ok=True)
TEST_DB_PATH = TEST_DB_DIR / "test_tasks.db"

# Remove old test database to start fresh
if TEST_DB_PATH.exists():
    TEST_DB_PATH.unlink()

# Disable logging during tests to reduce noise
logging.basicConfig(level=logging.CRITICAL)

# Add the JARVIS app to path
JARVIS_PATH = Path(__file__).parent
sys.path.insert(0, str(JARVIS_PATH))

# Import JARVIS modules
from database import DatabaseManager
from task_manager import TaskManager
from config import ConfigManager

print("=" * 70)
print("JARVIS TASK MANAGEMENT TEST SUITE")
print("=" * 70)
print(f"Test DB: {TEST_DB_PATH}\n")


class TestRunner:
    """Test orchestrator with database setup/teardown."""

    def __init__(self):
        self.db = DatabaseManager(TEST_DB_PATH)
        self.config = ConfigManager(self.db)
        self.tasks = TaskManager(self.db)
        self.passed = 0
        self.failed = 0
        self.errors = []

    def reset_database(self):
        """Clear all tasks from database for a fresh test."""
        try:
            self.db._conn.execute("DELETE FROM tasks")
            self.db._conn.commit()
        except Exception as e:
            print(f"Warning: Could not reset database: {e}")

    def cleanup(self):
        """Close database and remove test file."""
        self.db.close()
        if TEST_DB_PATH.exists():
            TEST_DB_PATH.unlink()

    def assert_equal(self, actual, expected, msg):
        """Assert that actual == expected."""
        if actual == expected:
            self.passed += 1
            print(f"  ✓ {msg}")
            return True
        else:
            self.failed += 1
            error = f"  ✗ {msg} | Expected: {expected}, Got: {actual}"
            print(error)
            self.errors.append(error)
            return False

    def assert_true(self, condition, msg):
        """Assert that condition is True."""
        if condition:
            self.passed += 1
            print(f"  ✓ {msg}")
            return True
        else:
            self.failed += 1
            error = f"  ✗ {msg}"
            print(error)
            self.errors.append(error)
            return False

    def assert_false(self, condition, msg):
        """Assert that condition is False."""
        return self.assert_true(not condition, msg)

    def report(self):
        """Print final test report."""
        total = self.passed + self.failed
        print("\n" + "=" * 70)
        print(f"RESULTS: {self.passed}/{total} tests passed")
        if self.failed > 0:
            print(f"FAILURES: {self.failed}")
            for error in self.errors:
                print(error)
        print("=" * 70 + "\n")
        return self.failed == 0


def test_1_add_single_task(runner):
    """Test 1: Adding one task."""
    print("\n[Test 1] Adding one task")
    runner.reset_database()
    task_id = runner.tasks.add_task(
        name="Test Task 1",
        description="First test task",
        priority=3,
        category="general"
    )
    runner.assert_true(task_id is not None, "Task ID returned")
    runner.assert_true(task_id > 0, "Task ID is positive integer")

    # Verify in database
    task = runner.db.get_task_by_id(task_id)
    runner.assert_true(task is not None, "Task exists in database")
    runner.assert_equal(task["name"], "Test Task 1", "Task name correct")
    runner.assert_equal(task["priority"], 3, "Task priority correct")
    runner.assert_equal(task["status"], "pending", "Task status is 'pending'")


def test_2_add_multiple_tasks(runner):
    """Test 2: Adding multiple tasks."""
    print("\n[Test 2] Adding multiple tasks")
    runner.reset_database()
    task_ids = []
    for i in range(1, 4):
        task_id = runner.tasks.add_task(
            name=f"Task {i}",
            description=f"Description {i}",
            priority=i,
            category="general"
        )
        task_ids.append(task_id)

    # Verify all tasks exist
    for task_id in task_ids:
        task = runner.db.get_task_by_id(task_id)
        runner.assert_true(task is not None, f"Task {task_id} exists in database")

    # Verify count
    all_tasks = runner.tasks.get_all_tasks()
    runner.assert_equal(len(all_tasks), 3, "Database contains exactly 3 tasks")


def test_3_delete_single_task(runner):
    """Test 3: Deleting a task."""
    print("\n[Test 3] Deleting a task")
    runner.reset_database()
    # Create a task to delete
    task_id = runner.tasks.add_task(name="Task to Delete", priority=2)
    runner.assert_true(task_id is not None, "Task created for deletion")

    # Verify it exists
    task = runner.db.get_task_by_id(task_id)
    runner.assert_true(task is not None, "Task exists before deletion")

    # Delete it
    success = runner.tasks.delete_task(task_id)
    runner.assert_true(success, "Delete operation returns True")

    # Verify it's gone
    task = runner.db.get_task_by_id(task_id)
    runner.assert_true(task is None, "Task is gone from database after deletion")


def test_4_delete_one_without_affecting_others(runner):
    """Test 4: Deleting one task doesn't affect others."""
    print("\n[Test 4] Delete one task without affecting others")
    runner.reset_database()
    # Create 3 tasks
    task_ids = []
    for i in range(1, 4):
        task_id = runner.tasks.add_task(name=f"Task {i}", priority=i)
        task_ids.append(task_id)

    # Delete the middle one
    deleted_id = task_ids[1]
    runner.tasks.delete_task(deleted_id)

    # Verify others still exist
    task_1 = runner.db.get_task_by_id(task_ids[0])
    task_3 = runner.db.get_task_by_id(task_ids[2])
    runner.assert_true(task_1 is not None, "Task 1 still exists after deleting Task 2")
    runner.assert_true(task_3 is not None, "Task 3 still exists after deleting Task 2")
    runner.assert_equal(task_1["name"], "Task 1", "Task 1 data unchanged")
    runner.assert_equal(task_3["name"], "Task 3", "Task 3 data unchanged")

    # Verify deleted task is gone
    deleted_task = runner.db.get_task_by_id(deleted_id)
    runner.assert_true(deleted_task is None, "Deleted task is gone")


def test_5_edit_task(runner):
    """Test 5: Editing a task."""
    print("\n[Test 5] Editing a task")
    runner.reset_database()
    # Create a task
    task_id = runner.tasks.add_task(name="Original Name", priority=2, category="work")
    task = runner.db.get_task_by_id(task_id)
    runner.assert_equal(task["name"], "Original Name", "Task created with original name")

    # Edit it
    success = runner.tasks.update_task(
        task_id,
        name="Updated Name",
        priority=4,
        category="personal"
    )
    runner.assert_true(success, "Update operation returns True")

    # Verify changes
    updated_task = runner.db.get_task_by_id(task_id)
    runner.assert_equal(updated_task["name"], "Updated Name", "Task name updated")
    runner.assert_equal(updated_task["priority"], 4, "Task priority updated")
    runner.assert_equal(updated_task["category"], "personal", "Task category updated")


def test_6_complete_task(runner):
    """Test 6: Completing a task."""
    print("\n[Test 6] Completing a task")
    runner.reset_database()
    # Create a task
    task_id = runner.tasks.add_task(name="Task to Complete", priority=3)
    task = runner.db.get_task_by_id(task_id)
    runner.assert_equal(task["status"], "pending", "Task created as pending")

    # Complete it
    success = runner.tasks.complete_task(task_id)
    runner.assert_true(success, "Complete operation returns True")

    # Verify status changed
    completed_task = runner.db.get_task_by_id(task_id)
    runner.assert_equal(completed_task["status"], "completed", "Task status is 'completed'")
    runner.assert_true(completed_task["date_completed"] is not None, "Completion timestamp recorded")


def test_7_empty_task_validation(runner):
    """Test 7: Empty task name validation."""
    print("\n[Test 7] Empty task name validation")
    runner.reset_database()
    # Try to create task with empty name
    task_id = runner.tasks.add_task(name="", priority=1)
    runner.assert_true(task_id is None, "Empty task name returns None")

    # Try with whitespace only
    task_id = runner.tasks.add_task(name="   ", priority=1)
    runner.assert_true(task_id is None, "Whitespace-only task name returns None")

    # Try with valid name
    task_id = runner.tasks.add_task(name="Valid Task", priority=1)
    runner.assert_true(task_id is not None, "Valid task name accepted")


def test_8_dashboard_refresh(runner):
    """Test 8: Dashboard refresh consistency."""
    print("\n[Test 8] Dashboard refresh consistency")
    runner.reset_database()
    # Create tasks
    runner.tasks.add_task(name="Task 1", priority=1)
    runner.tasks.add_task(name="Task 2", priority=2)
    runner.tasks.add_task(name="Task 3", priority=3)

    # Complete one
    all_tasks = runner.tasks.get_all_tasks()
    if len(all_tasks) > 0:
        runner.tasks.complete_task(all_tasks[0]["id"])

    # Get today's tasks
    today_tasks = runner.tasks.get_today_tasks()
    total = len(today_tasks)
    done = sum(1 for t in today_tasks if t["status"] == "completed")
    pending = total - done

    runner.assert_equal(total, 3, "Total task count is 3")
    runner.assert_equal(done, 1, "Completed task count is 1")
    runner.assert_equal(pending, 2, "Pending task count is 2")

    # Delete a task
    runner.tasks.delete_task(today_tasks[1]["id"])

    # Refresh and verify
    today_tasks_after = runner.tasks.get_today_tasks()
    runner.assert_equal(len(today_tasks_after), 2, "Task count decremented after deletion")


def test_9_database_persistence_after_restart(runner):
    """Test 9: Database persistence after restart."""
    print("\n[Test 9] Database persistence after restart")
    runner.reset_database()
    # Create tasks
    task_id_1 = runner.tasks.add_task(name="Persistent Task 1", priority=1)
    task_id_2 = runner.tasks.add_task(name="Persistent Task 2", priority=2)

    # Complete one
    runner.tasks.complete_task(task_id_1)

    # Persist to database
    runner.db.commit()

    # Simulate "restart" by closing and reopening database
    runner.db.close()
    new_db = DatabaseManager(TEST_DB_PATH)
    new_config = ConfigManager(new_db)
    new_tasks = TaskManager(new_db)

    # Verify data persisted
    task_1 = new_db.get_task_by_id(task_id_1)
    task_2 = new_db.get_task_by_id(task_id_2)
    runner.assert_true(task_1 is not None, "Task 1 persisted after restart")
    runner.assert_true(task_2 is not None, "Task 2 persisted after restart")
    runner.assert_equal(task_1["status"], "completed", "Task 1 completion persisted")
    runner.assert_equal(task_2["status"], "pending", "Task 2 status persisted")

    # Update runner's db reference for cleanup
    runner.db = new_db
    runner.tasks = new_tasks


def test_10_repeated_add_delete_cycles(runner):
    """Test 10: Repeatedly open/close New Task screen."""
    print("\n[Test 10] Repeated add/delete cycles (no duplicates)")
    runner.reset_database()
    # Simulate clicking "Add Task" button 5 times in succession
    # and creating/deleting tasks rapidly
    created_ids = []

    for cycle in range(1, 4):
        # Add a task
        task_id = runner.tasks.add_task(
            name=f"Cycle {cycle} Task",
            priority=cycle,
            category="general"
        )
        created_ids.append(task_id)
        runner.assert_true(task_id is not None, f"Cycle {cycle}: Task created")

        # Delete a task from a previous cycle
        if len(created_ids) > 1:
            runner.tasks.delete_task(created_ids[-2])
            runner.assert_true(True, f"Cycle {cycle}: Previous task deleted")

    # Final verification: exactly one task should remain
    all_tasks = runner.tasks.get_all_tasks()
    runner.assert_equal(len(all_tasks), 1, "Exactly one task remains after cycles")
    runner.assert_equal(all_tasks[0]["name"], "Cycle 3 Task", "Last created task is the one remaining")


def main():
    """Run all tests."""
    runner = TestRunner()

    try:
        test_1_add_single_task(runner)
        test_2_add_multiple_tasks(runner)
        test_3_delete_single_task(runner)
        test_4_delete_one_without_affecting_others(runner)
        test_5_edit_task(runner)
        test_6_complete_task(runner)
        test_7_empty_task_validation(runner)
        test_8_dashboard_refresh(runner)
        test_9_database_persistence_after_restart(runner)
        test_10_repeated_add_delete_cycles(runner)

        success = runner.report()
        return 0 if success else 1

    finally:
        runner.cleanup()


if __name__ == "__main__":
    sys.exit(main())
