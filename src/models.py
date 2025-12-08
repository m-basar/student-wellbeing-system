# models.py
from __future__ import annotations
import sqlite3
from .entities import *
from typing import Optional


"""======Course======"""
def insert_course(conn: sqlite3.Connection, course: Course) -> int:
    """
    Insert a Course into the database. Returns the new course_id.
    Also updates the Course instance with the assigned course_id.
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO courses (name, department) VALUES (?, ?)",
            course.insert_into_sql(),  # (name, department)
        )
        new_id = cursor.lastrowid
        course._course_id = new_id  # reflect DB state in the object
        return new_id


def delete_course(conn: sqlite3.Connection, course_id: int) -> int:
    """
    Delete a Course by ID. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM courses WHERE course_id = ?",
            (course_id,),
        )
        return cursor.rowcount


def get_course(conn: sqlite3.Connection, course_id: int) -> Course | None:
    """
    Retrieve a Course by ID. Returns a Course or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        "SELECT course_id, name, department FROM courses WHERE course_id = ?",
        (course_id,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Course.from_db_row(row)


"""======Student======"""
def insert_student(conn: sqlite3.Connection, student: Student) -> None:
    """
    Insert a Student into the database.
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO students (student_id, email, first_name, last_name, year_of_study)
            VALUES (?, ?, ?, ?, ?)
            """,
            student.insert_into_sql(),  # (student_id, email, first_name, last_name, year_of_study)
        )


def delete_student(conn: sqlite3.Connection, student_id: str) -> int:
    """
    Delete a Student by ID. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM students WHERE student_id = ?",
            (student_id,),
        )
        return cursor.rowcount


def get_student(conn: sqlite3.Connection, student_id: str) -> Student | None:
    """
    Retrieve a Student by ID. Returns a Student or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT student_id, email, first_name, last_name, year_of_study
        FROM students
        WHERE student_id = ?
        """,
        (student_id,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Student.from_db_row(row)


"""======User======"""
def insert_user(conn: sqlite3.Connection, user: User) -> None:
    """
    Insert a User into the database.
    Matches DB: users(username, password_hash, role, email)
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO users (username, password_hash, role, email)
            VALUES (?, ?, ?, ?)
            """,
            user.insert_into_sql(),  # (username, password_hash, role, email)
        )


def delete_user(conn: sqlite3.Connection, username: str) -> int:
    """
    Delete a User by username. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM users WHERE username = ?",
            (username,),
        )
        return cursor.rowcount


def get_user(conn: sqlite3.Connection, username: str) -> User | None:
    """
    Retrieve a User by username. Returns a User or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT username, password_hash, role, email
        FROM users
        WHERE username = ?
        """,
        (username,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return User.from_db_row(row)


"""======Enrollment======"""
def insert_enrollment(conn: sqlite3.Connection, enrollment: Enrollment) -> tuple[str, int]:
    """
    Insert an Enrollment (student-course link) into the database.
    Returns the composite key (student_id, course_id).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO enrollments (student_id, course_id)
            VALUES (?, ?)
            """,
            enrollment.insert_into_sql(),  # (student_id, course_id)
        )
    return (enrollment.student_id, enrollment.course_id)


def delete_enrollment(conn: sqlite3.Connection, student_id: str, course_id: int) -> int:
    """
    Delete an Enrollment link by composite key (student_id, course_id).
    Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM enrollments WHERE student_id = ? AND course_id = ?",
            (student_id, course_id),
        )
        return cursor.rowcount


def get_enrollment(conn: sqlite3.Connection, student_id: str, course_id: int) -> Enrollment | None:
    """
    Retrieve an Enrollment by its composite key. Returns an Enrollment or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT student_id, course_id
        FROM enrollments
        WHERE student_id = ? AND course_id = ?
        """,
        (student_id, course_id),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Enrollment.from_db_row(row)


"""======Session======"""
def insert_session(conn: sqlite3.Connection, session: Session) -> int:
    """
    Insert a Session into the database. Returns the new session_id.
    Also updates the Session instance with the assigned session_id.
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO sessions (course_id, week, label)
            VALUES (?, ?, ?)
            """,
            session.insert_into_sql(),  # (course_id, week, label)
        )
        new_id = cursor.lastrowid
        session._session_id = new_id
        return new_id


def delete_session(conn: sqlite3.Connection, session_id: int) -> int:
    """
    Delete a Session by ID. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM sessions WHERE session_id = ?",
            (session_id,),
        )
        return cursor.rowcount


def get_session(conn: sqlite3.Connection, session_id: int) -> Session | None:
    """
    Retrieve a Session by ID. Returns a Session or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT session_id, course_id, week, label
        FROM sessions
        WHERE session_id = ?
        """,
        (session_id,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Session.from_db_row(row)


"""======Attendance======"""
def insert_attendance(conn: sqlite3.Connection, attendance: Attendance) -> tuple[str, int]:
    """
    Insert an Attendance record into the database.
    Returns the composite key (student_id, session_id).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO attendance (student_id, session_id, present)
            VALUES (?, ?, ?)
            """,
            attendance.insert_into_sql(),  # (student_id, session_id, present 0/1)
        )
    return (attendance.student_id, attendance.session_id)


def delete_attendance(conn: sqlite3.Connection, student_id: str, session_id: int) -> int:
    """
    Delete an Attendance record by composite key (student_id, session_id).
    Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM attendance WHERE student_id = ? AND session_id = ?",
            (student_id, session_id),
        )
        return cursor.rowcount


def get_attendance(conn: sqlite3.Connection, student_id: str, session_id: int) -> Attendance | None:
    """
    Retrieve an Attendance record by its composite key.
    Returns an Attendance or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT student_id, session_id, present
        FROM attendance
        WHERE student_id = ? AND session_id = ?
        """,
        (student_id, session_id),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Attendance.from_db_row(row)


"""======Assignment======"""
def insert_assignment(conn: sqlite3.Connection, assignment: Assignment) -> int:
    """
    Insert an Assignment into the database. Returns the new assignment_id.
    Also updates the Assignment instance with the assigned assignment_id.
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO assignments (course_id, week, title)
            VALUES (?, ?, ?)
            """,
            assignment.insert_into_sql(),  # (course_id, week, title)
        )
        new_id = cursor.lastrowid
        assignment._assignment_id = new_id
        return new_id


def delete_assignment(conn: sqlite3.Connection, assignment_id: int) -> int:
    """
    Delete an Assignment by ID. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM assignments WHERE assignment_id = ?",
            (assignment_id,),
        )
        return cursor.rowcount


def get_assignment(conn: sqlite3.Connection, assignment_id: int) -> Assignment | None:
    """
    Retrieve an Assignment by ID. Returns an Assignment or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT assignment_id, course_id, week, title
        FROM assignments
        WHERE assignment_id = ?
        """,
        (assignment_id,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Assignment.from_db_row(row)


"""======Submission======"""
def insert_submission(conn: sqlite3.Connection, submission: Submission) -> tuple[str, int]:
    """
    Insert a Submission into the database.
    Returns the composite key (student_id, assignment_id).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO submissions (student_id, assignment_id, submitted, mark)
            VALUES (?, ?, ?, ?)
            """,
            submission.insert_into_sql(),  # (student_id, assignment_id, submitted 0/1, mark)
        )
    return (submission.student_id, submission.assignment_id)


def delete_submission(conn: sqlite3.Connection, student_id: str, assignment_id: int) -> int:
    """
    Delete a Submission by composite key (student_id, assignment_id).
    Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM submissions WHERE student_id = ? AND assignment_id = ?",
            (student_id, assignment_id),
        )
        return cursor.rowcount


def get_submission(conn: sqlite3.Connection, student_id: str, assignment_id: int) -> Submission | None:
    """
    Retrieve a Submission by its composite key.
    Returns a Submission or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT student_id, assignment_id, submitted, mark
        FROM submissions
        WHERE student_id = ? AND assignment_id = ?
        """,
        (student_id, assignment_id),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Submission.from_db_row(row)


"""======Wellbeing======"""
def insert_wellbeing(conn: sqlite3.Connection, wellbeing: Wellbeing) -> tuple[str, int]:
    """
    Insert a Wellbeing record into the database.
    Returns the composite key (student_id, week).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO wellbeing (student_id, mood, week, stress_level, sleep_hours)
            VALUES (?, ?, ?, ?, ?)
            """,
            wellbeing.insert_into_sql(),  # (student_id, mood, week, stress_level, sleep_hours)
        )
    return (wellbeing.student_id, wellbeing.week)


def delete_wellbeing(conn: sqlite3.Connection, student_id: str, week: int) -> int:
    """
    Delete a Wellbeing record by composite key (student_id, week).
    Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM wellbeing WHERE student_id = ? AND week = ?",
            (student_id, week),
        )
        return cursor.rowcount


def get_wellbeing(conn: sqlite3.Connection, student_id: str, week: int) -> Wellbeing | None:
    """
    Retrieve a Wellbeing record by its composite key.
    Returns a Wellbeing or None if not found.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT student_id, mood, week, stress_level, sleep_hours
        FROM wellbeing
        WHERE student_id = ? AND week = ?
        """,
        (student_id, week),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return Wellbeing.from_db_row(row)


"""======SurveyToken======"""
def insert_survey_token(conn: sqlite3.Connection, token: SurveyToken) -> None:
    """
    Insert a SurveyToken into the database.
    token_id is AUTOINCREMENT so we don't insert it explicitly.
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO survey_tokens (student_id, token, created_at, used)
            VALUES (?, ?, ?, ?)
            """,
            (
                token.student_id,
                token.token,
                token.time_created,
                token.is_used,
            ),
        )


def delete_survey_token(conn: sqlite3.Connection, token_id: int) -> int:
    """
    Delete a SurveyToken by ID. Returns the number of rows deleted (0 or 1).
    """
    with conn:
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM survey_tokens WHERE token_id = ?",
            (token_id,),
        )
        return cursor.rowcount


def get_survey_token(conn: sqlite3.Connection, token_str: str) -> SurveyToken | None:
    """
    Retrieve a SurveyToken by its token string.
    """
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT token_id, student_id, token, created_at, used
        FROM survey_tokens
        WHERE token = ?
        """,
        (token_str,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return SurveyToken.from_db_row(row)
