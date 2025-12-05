# tests/test_models.py
# Unit tests for models using pytest

import os
import sys
import tempfile
from pathlib import Path

import pytest

# Make "src" importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import database, models  # noqa: E402


@pytest.fixture
def test_db(monkeypatch):
    """
    Create a temporary database, initialise schema, and patch models.get_connection
    so that all model functions use this test database.
    """
    db_fd, db_path = tempfile.mkstemp()
    db_path = Path(db_path)

    # Initialise schema on this temp DB
    database.init_db(db_path)

    # Patch models.get_connection to always use test DB
    def _test_get_connection():
        return database.get_connection(db_path)

    monkeypatch.setattr(models, "get_connection", _test_get_connection)

    yield db_path

    # Clean up file
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def test_student_id(test_db):
    """Create a test student using the models API."""
    student_id = models.create_student(
        first_name="Test",
        last_name="Student",
        email="test.student@example.com",
        course_id=None,
        year_of_study=1,
    )
    return student_id


class TestStudentCRUD:
    """Test student CRUD operations via models."""

    def test_create_student(self, test_db):
        """Test creating a new student using models.create_student."""
        student_id = models.create_student(
            first_name="John",
            last_name="Doe",
            email="john.doe@example.com",
            course_id=None,
            year_of_study=1,
        )

        assert student_id > 0

        student = models.get_student(student_id)
        assert student is not None
        assert student["first_name"] == "John"
        assert student["last_name"] == "Doe"
        assert student["year_of_study"] == 1
        assert student["student_number"]  # auto-generated

    def test_list_students(self, test_db, test_student_id):
        """Test listing all students."""
        students = models.list_students()
        assert len(students) >= 1
        ids = [s["student_id"] for s in students]
        assert test_student_id in ids

    def test_update_student(self, test_db, test_student_id):
        """Test updating a student's information."""
        models.update_student(
            student_id=test_student_id,
            first_name="Updated",
            last_name="Name",
            email="updated@example.com",
            course_id=None,
            year_of_study=2,
        )

        student = models.get_student(test_student_id)
        assert student["first_name"] == "Updated"
        assert student["last_name"] == "Name"
        assert student["year_of_study"] == 2
        assert student["email"] == "updated@example.com"

    def test_delete_student(self, test_db, test_student_id):
        """Test deleting a student."""
        models.delete_student(test_student_id)
        student = models.get_student(test_student_id)
        assert student is None


class TestWellbeingSurveys:
    """Test wellbeing survey operations via models."""

    def test_add_survey(self, test_db, test_student_id):
        """Test adding a wellbeing survey."""
        survey_id = models.add_wellbeing_survey(
            student_id=test_student_id,
            week_number=1,
            stress_level=3,
            sleep_hours=7.5,
            mood="Feeling okay",
        )

        assert survey_id > 0

        surveys = models.get_surveys_for_student(test_student_id)
        assert len(surveys) == 1
        survey = surveys[0]
        assert survey["stress_level"] == 3
        assert survey["sleep_hours"] == 7.5
        assert survey["mood"] == "Feeling okay"

    def test_stress_level_constraint(self, test_db, test_student_id):
        """Stress level must be between 1 and 5 (constraint enforced by DB)."""
        # Using the model function should still hit the CHECK constraint
        with pytest.raises(Exception):
            models.add_wellbeing_survey(
                student_id=test_student_id,
                week_number=1,
                stress_level=6,  # invalid
                sleep_hours=8.0,
                mood="Too high",
            )

    def test_get_surveys_for_student(self, test_db, test_student_id):
        """Test retrieving surveys for a specific student."""
        # Add several surveys
        for week in range(1, 4):
            models.add_wellbeing_survey(
                student_id=test_student_id,
                week_number=week,
                stress_level=2 + week,
                sleep_hours=None,
                mood=None,
            )

        surveys = models.get_surveys_for_student(test_student_id)
        assert len(surveys) == 3
        weeks = [s["week_number"] for s in surveys]
        assert weeks == sorted(weeks)


class TestAttendanceRecords:
    """Test attendance tracking via models."""

    def test_add_attendance(self, test_db, test_student_id):
        """Test adding an attendance record."""
        attendance_id = models.add_attendance_record(
            student_id=test_student_id,
            date="2025-01-15",
            attended=1,
        )

        assert attendance_id > 0

        records = models.get_attendance_for_student(test_student_id)
        assert len(records) == 1
        record = records[0]
        assert record["date"] == "2025-01-15"
        assert record["attended"] == 1

    def test_attended_constraint(self, test_db, test_student_id):
        """Attended must be 0 or 1."""
        # Directly calling the model still hits the DB CHECK constraint
        with pytest.raises(Exception):
            models.add_attendance_record(
                student_id=test_student_id,
                date="2025-01-15",
                attended=2,  # invalid
            )


class TestSubmissionRecords:
    """Test submission tracking via models."""

    def test_add_submission(self, test_db, test_student_id):
        """Test adding a submission record."""
        submission_id = models.add_submission_record(
            student_id=test_student_id,
            coursework_name="Assignment 1",
            deadline="2025-01-20",
            submitted_date="2025-01-19",
            on_time=1,
        )

        assert submission_id > 0

        submissions = models.get_submissions_for_student(test_student_id)
        assert len(submissions) == 1
        sub = submissions[0]
        assert sub["coursework_name"] == "Assignment 1"
        assert sub["on_time"] == 1


class TestCourses:
    """Test course operations via models."""

    def test_create_and_list_courses(self, test_db):
        """Test creating and listing courses."""
        course_id = models.create_course(
            course_name="Computer Science",
            department="Engineering",
        )
        assert course_id > 0

        courses = models.list_courses()
        ids = [c["course_id"] for c in courses]
        assert course_id in ids

    def test_get_update_delete_course(self, test_db):
        """Test get, update, and delete course."""
        course_id = models.create_course(
            course_name="Data Science",
            department="Computing",
        )

        course = models.get_course(course_id)
        assert course is not None
        assert course["course_name"] == "Data Science"

        models.update_course(
            course_id=course_id,
            course_name="Applied Data Science",
            department="School of Computing",
        )

        updated = models.get_course(course_id)
        assert updated["course_name"] == "Applied Data Science"
        assert updated["department"] == "School of Computing"

        models.delete_course(course_id)
        deleted = models.get_course(course_id)
        assert deleted is None


class TestDeleteWellbeing:
    """Extra test for delete_wellbeing_survey helper."""

    def test_delete_wellbeing_survey(self, test_db, test_student_id):
        survey_id = models.add_wellbeing_survey(
            student_id=test_student_id,
            week_number=1,
            stress_level=3,
            sleep_hours=7.0,
            mood="OK",
        )
        surveys_before = models.get_surveys_for_student(test_student_id)
        assert len(surveys_before) == 1

        models.delete_wellbeing_survey(survey_id)
        surveys_after = models.get_surveys_for_student(test_student_id)
        assert len(surveys_after) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
