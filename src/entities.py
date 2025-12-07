from __future__ import annotations

import datetime
from typing import Optional, Any


# ============================================================
# Course
# ============================================================

class Course:
    """
    Represents a course/module offered by the university.

    Attributes:
        course_id: unique identifier for the course (PRIMARY KEY in DB).
        name: course name/title.
        department: owning department or school name.
    """

    def __init__(
        self,
        name: str,
        department: Optional[str] = None,
        course_id: Optional[int] = None,
    ):
        self._course_id = course_id
        self.name = name
        self.department = department

    # --- properties ---

    @property
    def course_id(self) -> Optional[int]:
        return self._course_id

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Course name must be a non-empty string.")
        self._name = value.strip()

    @property
    def department(self) -> Optional[str]:
        return self._department

    @department.setter
    def department(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError("department must be a string or None.")
        self._department = value

    # --- helpers for DB mapping ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO courses (name, department) VALUES (?, ?)
        """
        return (self.name, self.department)

    @classmethod
    def from_db_row(cls, row: Any) -> "Course":
        """
        Build a Course from a sqlite3.Row or tuple.
        Expects columns: course_id, name, department
        """
        if hasattr(row, "keys"):
            course_id = row["course_id"]
            name = row["name"]
            department = row["department"]
        else:
            course_id, name, department = row[0], row[1], row[2]
        return cls(name=name, department=department, course_id=course_id)


# ============================================================
# Student
# ============================================================

class Student:
    """
    Represents a student in the system.

    Attributes:
        student_id: unique student identifier (TEXT PRIMARY KEY).
        first_name: student's first name.
        last_name: student's last name.
        email: student's email address (optional).
        year_of_study: academic year or level (optional).
    """

    def __init__(
        self,
        student_id: str,
        first_name: str,
        last_name: str,
        email: Optional[str] = None,
        year_of_study: Optional[int] = None,
    ):
        self._student_id = student_id
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.year_of_study = year_of_study

    # --- properties ---

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def first_name(self) -> str:
        return self._first_name

    @first_name.setter
    def first_name(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("first_name must be a non-empty string.")
        self._first_name = value.strip()

    @property
    def last_name(self) -> str:
        return self._last_name

    @last_name.setter
    def last_name(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("last_name must be a non-empty string.")
        self._last_name = value.strip()

    @property
    def email(self) -> Optional[str]:
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        if value is None:
            self._email = None
            return
        if not isinstance(value, str):
            raise TypeError("email must be a string or None.")
        if "@" not in value:
            raise ValueError("email must contain an '@' symbol.")
        self._email = value

    @property
    def year_of_study(self) -> Optional[int]:
        return self._year_of_study

    @year_of_study.setter
    def year_of_study(self, value: Optional[int]) -> None:
        if value is None:
            self._year_of_study = None
            return
        if not isinstance(value, int):
            raise TypeError("year_of_study must be an integer or None.")
        self._year_of_study = value

    # --- helpers for DB mapping ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO students (student_id, email, first_name, last_name, year_of_study)
            VALUES (?, ?, ?, ?, ?)
        """
        return (
            self.student_id,
            self.email,
            self.first_name,
            self.last_name,
            self.year_of_study,
        )

    @classmethod
    def from_db_row(cls, row: Any) -> "Student":
        """
        Build a Student from sqlite3.Row/tuple.
        Expects: student_id, email, first_name, last_name, year_of_study
        """
        if hasattr(row, "keys"):
            return cls(
                student_id=row["student_id"],
                email=row["email"],
                first_name=row["first_name"],
                last_name=row["last_name"],
                year_of_study=row["year_of_study"],
            )
        else:
            return cls(
                student_id=row[0],
                email=row[1],
                first_name=row[2],
                last_name=row[3],
                year_of_study=row[4],
            )


# ============================================================
# Enrollment
# ============================================================

class Enrollment:
    """
    Represents the link between a student and a course.

    Attributes:
        student_id: identifier of the enrolled student.
        course_id: identifier of the course.
    """

    def __init__(self, student_id: str, course_id: int):
        self._student_id = student_id
        self._course_id = course_id

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def course_id(self) -> int:
        return self._course_id

    # --- DB mapping helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO enrollments (student_id, course_id)
            VALUES (?, ?)
        """
        return (self.student_id, self.course_id)

    @classmethod
    def from_db_row(cls, row: Any) -> "Enrollment":
        if hasattr(row, "keys"):
            return cls(student_id=row["student_id"], course_id=row["course_id"])
        else:
            return cls(student_id=row[0], course_id=row[1])


# ============================================================
# User
# ============================================================

class User:
    """
    Represents an authenticated system user.

    当前 DB 结构（users 表）：
        username TEXT PRIMARY KEY,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(...),
        email TEXT
    """

    def __init__(
        self,
        username: str,
        password_hash: str,
        role: str,
        email: Optional[str] = None,
    ):
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.email = email

    @property
    def username(self) -> str:
        return self._username

    @username.setter
    def username(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("username must be a non-empty string.")
        self._username = value.strip()

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @password_hash.setter
    def password_hash(self, value: str) -> None:
        if not isinstance(value, str) or not value:
            raise ValueError("password_hash must be a non-empty string.")
        self._password_hash = value

    @property
    def role(self) -> str:
        return self._role

    @role.setter
    def role(self, value: str) -> None:
        if not isinstance(value, str) or not value:
            raise ValueError("role must be a non-empty string.")
        self._role = value

    @property
    def email(self) -> Optional[str]:
        return self._email

    @email.setter
    def email(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError("email must be a string or None.")
        self._email = value

    # --- DB mapping helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO users (username, password_hash, role, email)
            VALUES (?, ?, ?, ?)
        """
        return (self.username, self.password_hash, self.role, self.email)

    @classmethod
    def from_db_row(cls, row: Any) -> "User":
        if hasattr(row, "keys"):
            return cls(
                username=row["username"],
                password_hash=row["password_hash"],
                role=row["role"],
                email=row["email"],
            )
        else:
            return cls(
                username=row[0],
                password_hash=row[1],
                role=row[2],
                email=row[3],
            )


# ============================================================
# Assignment
# ============================================================

class Assignment:
    """
    Represents an assignment belonging to a course.

    Attributes:
        assignment_id: Identifier of the assignment (PK).
        course_id: Indicates the course for the assignment.
        title: Name/title of the assignment.
        week: week number of the assignment.
    """

    def __init__(
        self,
        course_id: int,
        title: str,
        week: int,
        assignment_id: Optional[int] = None,
    ):
        self._assignment_id = assignment_id
        self.course_id = course_id
        self.title = title
        self.week = week

    @property
    def assignment_id(self) -> Optional[int]:
        return self._assignment_id

    @property
    def course_id(self) -> int:
        return self._course_id

    @course_id.setter
    def course_id(self, value: int) -> None:
        if not isinstance(value, int):
            raise TypeError("course_id must be an integer.")
        self._course_id = value

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("title must be a non-empty string.")
        self._title = value.strip()

    @property
    def week(self) -> int:
        return self._week

    @week.setter
    def week(self, value: int) -> None:
        if not isinstance(value, int) or value <= 0:
            raise ValueError("week must be a positive integer.")
        self._week = value

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO assignments (course_id, week, title)
            VALUES (?, ?, ?)
        """
        return (self.course_id, self.week, self.title)

    @classmethod
    def from_db_row(cls, row: Any) -> "Assignment":
        if hasattr(row, "keys"):
            return cls(
                course_id=row["course_id"],
                week=row["week"],
                title=row["title"],
                assignment_id=row["assignment_id"],
            )
        else:
            return cls(
                course_id=row[1],
                week=row[2],
                title=row[3],
                assignment_id=row[0],
            )


# ============================================================
# Session
# ============================================================

class Session:
    """
    Represents a teaching session for a specific course week.

    Attributes:
        session_id: unique identifier for the session (PK).
        course_id: identifier of the course.
        week: week number of the session.
        label: session label or name (optional).
    """

    def __init__(
        self,
        course_id: int,
        week: int,
        label: Optional[str] = None,
        session_id: Optional[int] = None,
    ):
        self._session_id = session_id
        self.course_id = course_id
        self.week = week
        self.label = label

    @property
    def session_id(self) -> Optional[int]:
        return self._session_id

    @property
    def course_id(self) -> int:
        return self._course_id

    @course_id.setter
    def course_id(self, value: int) -> None:
        if not isinstance(value, int):
            raise TypeError("course_id must be an integer.")
        self._course_id = value

    @property
    def label(self) -> Optional[str]:
        return self._label

    @label.setter
    def label(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError("label must be a string or None.")
        self._label = value

    @property
    def week(self) -> int:
        return self._week

    @week.setter
    def week(self, value: int) -> None:
        if not isinstance(value, int):
            raise TypeError("week must be an integer.")
        if value <= 0:
            raise ValueError("week must be positive.")
        self._week = value

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO sessions (course_id, week, label)
            VALUES (?, ?, ?)
        """
        return (self.course_id, self.week, self.label)

    @classmethod
    def from_db_row(cls, row: Any) -> "Session":
        if hasattr(row, "keys"):
            return cls(
                course_id=row["course_id"],
                week=row["week"],
                label=row["label"],
                session_id=row["session_id"],
            )
        else:
            return cls(
                course_id=row[1],
                week=row[2],
                label=row[3],
                session_id=row[0],
            )


# ============================================================
# Submission
# ============================================================

class Submission:
    """
    Records whether a student submitted an assignment and the mark received.

    Attributes:
        assignment_id: identifier of the assignment.
        student_id: identifier of the student.
        submitted: indicates if the assignment was submitted (bool).
        mark: awarded mark for the submission (optional, 0–100).
    """

    def __init__(
        self,
        student_id: str,
        assignment_id: int,
        submitted: bool,
        mark: Optional[float] = None,
    ):
        self._student_id = student_id
        self.assignment_id = assignment_id
        self.submitted = submitted
        self.mark = mark

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def assignment_id(self) -> int:
        return self._assignment_id

    @assignment_id.setter
    def assignment_id(self, value: int) -> None:
        if not isinstance(value, int):
            raise TypeError("assignment_id must be an integer.")
        self._assignment_id = value

    @property
    def submitted(self) -> bool:
        return self._submitted

    @submitted.setter
    def submitted(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise TypeError("submitted must be a boolean.")
        self._submitted = value

    @property
    def mark(self) -> Optional[float]:
        return self._mark

    @mark.setter
    def mark(self, value: Optional[float]) -> None:
        if value is None:
            self._mark = None
            return
        if not isinstance(value, (int, float)):
            raise TypeError("mark must be a number or None.")
        if not (0 <= value <= 100):
            raise ValueError("mark must be between 0 and 100.")
        self._mark = float(value)

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO submissions (student_id, assignment_id, submitted, mark)
            VALUES (?, ?, ?, ?)
        submitted will be converted to 0/1.
        """
        return (
            self.student_id,
            self.assignment_id,
            1 if self.submitted else 0,
            self.mark,
        )

    @classmethod
    def from_db_row(cls, row: Any) -> "Submission":
        if hasattr(row, "keys"):
            return cls(
                student_id=row["student_id"],
                assignment_id=row["assignment_id"],
                submitted=bool(row["submitted"]),
                mark=row["mark"],
            )
        else:
            return cls(
                student_id=row[0],
                assignment_id=row[1],
                submitted=bool(row[2]),
                mark=row[3],
            )


# ============================================================
# Attendance
# ============================================================

class Attendance:
    """
    Captures a student's presence for a specific session.

    Attributes:
        session_id: identifier of the session.
        student_id: identifier of the student.
        present: indicates if the student attended (bool).
    """

    def __init__(self, session_id: int, student_id: str, present: bool):
        self._session_id = session_id
        self._student_id = student_id
        self.present = present

    @property
    def session_id(self) -> int:
        return self._session_id

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def present(self) -> bool:
        return self._present

    @present.setter
    def present(self, value: bool) -> None:
        if not isinstance(value, bool):
            raise TypeError("present must be a boolean.")
        self._present = value

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO attendance (student_id, session_id, present)
            VALUES (?, ?, ?)
        """
        return (self.student_id, self.session_id, 1 if self.present else 0)

    @classmethod
    def from_db_row(cls, row: Any) -> "Attendance":
        if hasattr(row, "keys"):
            return cls(
                session_id=row["session_id"],
                student_id=row["student_id"],
                present=bool(row["present"]),
            )
        else:
            return cls(
                session_id=row[1],
                student_id=row[0],
                present=bool(row[2]),
            )


# ============================================================
# Wellbeing
# ============================================================

class Wellbeing:
    """
    Stores weekly wellbeing survey responses for a student.

    Attributes:
        student_id: identifier of the student who has taken the survey.
        week: indicates the week number the survey took place.
        stress_level: indicates the stress level for this student this week (1–5).
        sleep_hours: indicates the average sleep hours for this student this week (0–24).
        mood: describes the mood of this student this week (text, optional).
    """

    def __init__(
        self,
        student_id: str,
        week: int,
        stress_level: int,
        sleep_hours: float,
        mood: Optional[str] = None,
    ):
        self._student_id = student_id
        self.week = week
        self.stress_level = stress_level
        self.sleep_hours = sleep_hours
        self.mood = mood

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def week(self) -> int:
        return self._week

    @week.setter
    def week(self, value: int) -> None:
        if not isinstance(value, int) or value <= 0:
            raise ValueError("week must be a positive integer.")
        self._week = value

    @property
    def stress_level(self) -> int:
        return self._stress_level

    @stress_level.setter
    def stress_level(self, value: int) -> None:
        if not isinstance(value, int) or not (1 <= value <= 5):
            raise ValueError("stress_level must be an integer between 1 and 5.")
        self._stress_level = value

    @property
    def sleep_hours(self) -> float:
        return self._sleep_hours

    @sleep_hours.setter
    def sleep_hours(self, value: float) -> None:
        if not isinstance(value, (int, float)):
            raise TypeError("sleep_hours must be a number.")
        if not (0 <= value <= 24):
            raise ValueError("sleep_hours must be between 0 and 24.")
        self._sleep_hours = float(value)

    @property
    def mood(self) -> Optional[str]:
        return self._mood

    @mood.setter
    def mood(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError("mood must be a string or None.")
        self._mood = value

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO wellbeing (student_id, mood, week, stress_level, sleep_hours)
            VALUES (?, ?, ?, ?, ?)
        """
        return (
            self.student_id,
            self.mood,
            self.week,
            self.stress_level,
            self.sleep_hours,
        )

    @classmethod
    def from_db_row(cls, row: Any) -> "Wellbeing":
        if hasattr(row, "keys"):
            return cls(
                student_id=row["student_id"],
                mood=row["mood"],
                week=row["week"],
                stress_level=row["stress_level"],
                sleep_hours=row["sleep_hours"],
            )
        else:
            return cls(
                student_id=row[0],
                mood=row[1],
                week=row[2],
                stress_level=row[3],
                sleep_hours=row[4],
            )


# ============================================================
# SurveyToken
# ============================================================

class SurveyToken:
    """
    Represents a one-time token for accessing a wellbeing survey.

    DB schema:
        token_id   INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT NOT NULL,
        token      TEXT NOT NULL UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        used       INTEGER DEFAULT 0
    """

    def __init__(
        self,
        student_id: str,
        token: str,
        time_created: Optional[datetime.datetime] = None,
        is_used: int | bool | None = None,
        token_id: Optional[int] = None,
    ):
        self._token_id = token_id
        self._student_id = student_id
        self._token = token

        if time_created is None:
            self._time_created = datetime.datetime.now()
        else:
            self._time_created = time_created

        # 0 (unused) by default
        if is_used is None:
            self._is_used = 0
        else:
            self._is_used = int(is_used)

    @property
    def token_id(self) -> Optional[int]:
        return self._token_id

    @property
    def student_id(self) -> str:
        return self._student_id

    @property
    def token(self) -> str:
        return self._token

    @property
    def time_created(self) -> datetime.datetime:
        return self._time_created

    @property
    def is_used(self) -> int:
        """0 or 1; 用的时候可以自己转成 bool"""
        return self._is_used

    # --- DB helpers ---

    def insert_into_sql(self) -> tuple[Any, ...]:
        """
        Values for:
            INSERT INTO survey_tokens (student_id, token, created_at, used)
            VALUES (?, ?, ?, ?)
        token_id 为 AUTOINCREMENT，不需要在 INSERT 里传。
        """
        return (
            self.student_id,
            self.token,
            self.time_created,
            self.is_used,
        )

    @classmethod
    def from_db_row(cls, row: Any) -> "SurveyToken":
        if hasattr(row, "keys"):
            return cls(
                token_id=row["token_id"],
                student_id=row["student_id"],
                token=row["token"],
                time_created=row["created_at"],
                is_used=row["used"],
            )
        else:
            return cls(
                token_id=row[0],
                student_id=row[1],
                token=row[2],
                time_created=row[3],
                is_used=row[4],
            )
