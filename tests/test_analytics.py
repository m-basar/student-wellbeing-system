# tests/test_analytics.py
# Unit tests for analytics functions using pytest

import os
import sys
import tempfile
from pathlib import Path

import pytest

# Make "src" importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import database, analytics  # noqa: E402


@pytest.fixture
def test_db_with_data(monkeypatch):
    """
    Create a temporary database, initialise schema, insert sample data,
    and patch analytics.get_connection so all analytics functions use
    this test database instead of the real wellbeing.db.
    """
    db_fd, db_path = tempfile.mkstemp()
    db_path = Path(db_path)

    # Initialise schema on this temp DB
    database.init_db(db_path)

    # Patch analytics.get_connection so it always connects to this DB
    def _test_get_connection():
        return database.get_connection(db_path)

    monkeypatch.setattr(analytics, "get_connection", _test_get_connection)

    # Insert sample data
    conn = database.get_connection(db_path)
    try:
        cur = conn.cursor()

        # Students
        cur.execute(
            "INSERT INTO students (student_number, first_name, last_name, year_of_study) "
            "VALUES (?, ?, ?, ?)",
            ("100001", "Alice", "Smith", 1),
        )
        student1 = cur.lastrowid

        cur.execute(
            "INSERT INTO students (student_number, first_name, last_name, year_of_study) "
            "VALUES (?, ?, ?, ?)",
            ("100002", "Bob", "Jones", 2),
        )
        student2 = cur.lastrowid

        # Attendance records: 10 sessions each
        # Alice: 8 present, 2 absent
        # Bob:   6 present, 4 absent
        for i in range(10):
            date_str = f"2025-01-{i+1:02d}"
            cur.execute(
                "INSERT INTO attendance_records (student_id, date, attended) "
                "VALUES (?, ?, ?)",
                (student1, date_str, 1 if i < 8 else 0),
            )
            cur.execute(
                "INSERT INTO attendance_records (student_id, date, attended) "
                "VALUES (?, ?, ?)",
                (student2, date_str, 1 if i < 6 else 0),
            )

        # Wellbeing surveys over 5 weeks
        # Alice: stress 2,3,4,5,5 (increasing)
        # Bob:   stress 4,4,4,4,4 (consistently high)
        for week in range(1, 6):
            alice_stress = min(5, week + 1)
            bob_stress = 4

            cur.execute(
                """
                INSERT INTO wellbeing_surveys
                    (student_id, week_number, stress_level, sleep_hours, mood)
                VALUES (?, ?, ?, ?, ?)
                """,
                (student1, week, alice_stress, 7.0, "okay"),
            )
            cur.execute(
                """
                INSERT INTO wellbeing_surveys
                    (student_id, week_number, stress_level, sleep_hours, mood)
                VALUES (?, ?, ?, ?, ?)
                """,
                (student2, week, bob_stress, 6.5, "stressed"),
            )

        # Submissions
        # Alice: 1 on-time submission
        # Bob:   1 late submission
        cur.execute(
            """
            INSERT INTO submission_records
                (student_id, coursework_name, deadline, submitted_date, on_time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student1, "Assignment 1", "2025-01-20", "2025-01-19", 1),
        )
        cur.execute(
            """
            INSERT INTO submission_records
                (student_id, coursework_name, deadline, submitted_date, on_time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student2, "Assignment 1", "2025-01-20", "2025-01-22", 0),
        )

        conn.commit()
    finally:
        conn.close()

    # Yield control to the tests
    yield db_path

    # Clean up file
    os.close(db_fd)
    os.unlink(db_path)


class TestAttendanceAnalytics:
    """Tests for attendance analytics functions"""

    def test_average_attendance_calculation(self, test_db_with_data):
        data = analytics.get_average_attendance_per_student()

        # We expect two students
        assert len(data) == 2

        # Turn into dict by name for easier assertions
        by_name = {row["name"]: row for row in data}

        assert "Alice Smith" in by_name
        assert "Bob Jones" in by_name

        alice = by_name["Alice Smith"]
        bob = by_name["Bob Jones"]

        assert alice["attended_count"] == 8
        assert alice["total_sessions"] == 10
        assert pytest.approx(alice["attendance_rate"], rel=1e-3) == 80.0

        assert bob["attended_count"] == 6
        assert bob["total_sessions"] == 10
        assert pytest.approx(bob["attendance_rate"], rel=1e-3) == 60.0


class TestWellbeingAnalytics:
    """Tests for wellbeing-related analytics"""

    def test_high_stress_detection(self, test_db_with_data):
        # Using default threshold: stress >= 4, at least 3 weeks
        high_stress = analytics.get_high_stress_students()

        # Both Alice (weeks 3–5) and Bob (weeks 1–5) qualify
        names = {row["name"] for row in high_stress}
        assert "Alice Smith" in names
        assert "Bob Jones" in names

    def test_weekly_stress_average(self, test_db_with_data):
        weekly = analytics.get_weekly_stress_average()

        # We inserted data for 5 weeks
        assert len(weekly) == 5

        for week in weekly:
            assert week["response_count"] == 2  # 2 students per week
            assert 1 <= week["avg_stress"] <= 5

    def test_student_wellbeing_summary(self, test_db_with_data):
        # Pick one student directly from DB to get id
        conn = database.get_connection(test_db_with_data)
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT student_id FROM students WHERE first_name = ?", ("Alice",)
            )
            alice_id = cur.fetchone()["student_id"]
        finally:
            conn.close()

        summary = analytics.get_student_wellbeing_summary(alice_id)

        assert summary is not None
        assert 1 <= summary["avg_stress"] <= 5
        assert summary["avg_sleep"] is not None
        assert summary["total_surveys"] == 5


class TestSubmissionAnalytics:
    """Tests for submission analytics functions"""

    def test_submission_rate_calculation(self, test_db_with_data):
        stats = analytics.get_submission_statistics()

        assert len(stats) == 2
        by_name = {row["name"]: row for row in stats}

        alice = by_name["Alice Smith"]
        bob = by_name["Bob Jones"]

        assert alice["total_submissions"] == 1
        assert alice["on_time_count"] == 1
        assert alice["late_count"] == 0
        assert pytest.approx(alice["on_time_rate"], rel=1e-3) == 100.0

        assert bob["total_submissions"] == 1
        assert bob["on_time_count"] == 0
        assert bob["late_count"] == 1
        assert pytest.approx(bob["on_time_rate"], rel=1e-3) == 0.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
