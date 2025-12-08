# repositories.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, List, Any

try:
    # Package-style imports
    from .database import get_connection
    from . import models
    from .entities import (
        Student,
        Course,
        Wellbeing,
        Enrollment,
        Session,
        Assignment,
        Attendance,
        Submission,
    )
except ImportError:  # Fallback for running as a plain script
    from database import get_connection  # type: ignore
    import models  # type: ignore
    from entities import (  # type: ignore
        Student,
        Course,
        Wellbeing,
        Enrollment,
        Session,
        Assignment,
        Attendance,
        Submission,
    )


class StudentRepository:
    """Student aggregate root: handles Student and their enrollment."""

    # ---------- Queries ----------

    def get_enrolled_course_ids(self, student_id: str) -> list[int]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT course_id FROM enrollments WHERE student_id = ?",
                (student_id,),
            )
            rows = cur.fetchall()
            return [row["course_id"] for row in rows]
        finally:
            conn.close()

    def list_all(self) -> List[Student]:
        """Return all students ordered by last_name, first_name."""
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT student_id, email, first_name, last_name, year_of_study
                FROM students
                ORDER BY last_name, first_name
                """
            )
            rows = cur.fetchall()
            return [Student.from_db_row(row) for row in rows]
        finally:
            conn.close()

    def get(self, student_id: str) -> Optional[Student]:
        """Return a single student by id, or None if missing."""
        conn = get_connection()
        try:
            return models.get_student(conn, student_id)
        finally:
            conn.close()

    def create(self, student: Student, course_ids: Optional[list[int]] = None) -> Student:
        conn = get_connection()
        try:
            models.insert_student(conn, student)
            if course_ids:
                for cid in course_ids:
                    enrollment = Enrollment(student_id=student.student_id, course_id=cid)
                    models.insert_enrollment(conn, enrollment)
            return student
        finally:
            conn.close()

    def update(self, student: Student, course_ids: Optional[list[int]] = None) -> Student:
        conn = get_connection()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    UPDATE students
                    SET email = ?, first_name = ?, last_name = ?, year_of_study = ?
                    WHERE student_id = ?
                    """,
                    (
                        student.email,
                        student.first_name,
                        student.last_name,
                        student.year_of_study,
                        student.student_id,
                    ),
                )
                # 清空原有 enrollments，再插入新的多门课
                cur.execute(
                    "DELETE FROM enrollments WHERE student_id = ?",
                    (student.student_id,),
                )
                if course_ids:
                    for cid in course_ids:
                        enrollment = Enrollment(student_id=student.student_id, course_id=cid)
                        models.insert_enrollment(conn, enrollment)
            return student
        finally:
            conn.close()

    def delete(self, student_id: str) -> None:
        """Delete a student (and cascade-delete related rows via FK)."""
        conn = get_connection()
        try:
            models.delete_student(conn, student_id)
        finally:
            conn.close()


class CourseRepository:
    """CRUD for Course."""

    # ---------- Queries ----------

    def list_all(self) -> List[Course]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT course_id, name, department
                FROM courses
                ORDER BY name
                """
            )
            rows = cur.fetchall()
            return [Course.from_db_row(row) for row in rows]
        finally:
            conn.close()

    def get(self, course_id: int) -> Optional[Course]:
        conn = get_connection()
        try:
            return models.get_course(conn, course_id)
        finally:
            conn.close()

    # ---------- Commands ----------

    def create(self, course: Course) -> Course:
        conn = get_connection()
        try:
            models.insert_course(conn, course)
            return course
        finally:
            conn.close()

    def update(self, course: Course) -> Course:
        conn = get_connection()
        try:
            with conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    UPDATE courses
                    SET name = ?, department = ?
                    WHERE course_id = ?
                    """,
                    (course.name, course.department, course.course_id),
                )
            return course
        finally:
            conn.close()

    def delete(self, course_id: int) -> None:
        conn = get_connection()
        try:
            models.delete_course(conn, course_id)
        finally:
            conn.close()

    def list_sessions(self, course_id: int) -> List[Session]:
            conn = get_connection()
            try:
                cur = conn.cursor()
                cur.execute(
                    """
                    SELECT session_id, course_id, week, label
                    FROM sessions
                    WHERE course_id = ?
                    ORDER BY week, session_id
                    """,
                    (course_id,),
                )
                rows = cur.fetchall()
                return [Session.from_db_row(row) for row in rows]
            finally:
                conn.close()

    def add_session(self, course_id: int, week: int, label: Optional[str]) -> Session:
        session = Session(course_id=course_id, week=week, label=label or None)
        conn = get_connection()
        try:
            models.insert_session(conn, session)
            return session
        finally:
            conn.close()

    def delete_session(self, session_id: int) -> None:
        conn = get_connection()
        try:
            models.delete_session(conn, session_id)
        finally:
            conn.close()

    # ---------- Assignments for a course ----------

    def list_assignments(self, course_id: int) -> List[Assignment]:
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT assignment_id, course_id, week, title
                FROM assignments
                WHERE course_id = ?
                ORDER BY week, assignment_id
                """,
                (course_id,),
            )
            rows = cur.fetchall()
            return [Assignment.from_db_row(row) for row in rows]
        finally:
            conn.close()

    def add_assignment(self, course_id: int, week: int, title: str) -> Assignment:
        assignment = Assignment(course_id=course_id, week=week, title=title)
        conn = get_connection()
        try:
            models.insert_assignment(conn, assignment)
            return assignment
        finally:
            conn.close()

    def delete_assignment(self, assignment_id: int) -> None:
        conn = get_connection()
        try:
            models.delete_assignment(conn, assignment_id)
        finally:
            conn.close()

class WellbeingRepository:
    """Operations on Wellbeing records."""

    def list_for_student(self, student_id: str) -> List[Wellbeing]:
        """Return all wellbeing entries for a student ordered by week."""
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT student_id, mood, week, stress_level, sleep_hours
                FROM wellbeing
                WHERE student_id = ?
                ORDER BY week
                """,
                (student_id,),
            )
            rows = cur.fetchall()
            return [Wellbeing.from_db_row(row) for row in rows]
        finally:
            conn.close()

    def record_for_student(
            self,
            student_id: str,
            week: int,
            stress_level: int,
            sleep_hours: float,
            mood: Optional[str] = None,
        ) -> Wellbeing:
            """
            为某个学生某一周记录/更新 wellbeing：
            - 如果该 (student_id, week) 已存在，则 UPDATE；
            - 否则 INSERT 新记录。
            """
            wb = Wellbeing(
                student_id=student_id,
                week=week,
                stress_level=stress_level,
                sleep_hours=sleep_hours,
                mood=mood,
            )
            conn = get_connection()
            try:
                cur = conn.cursor()

                # 1) 检查是否已经有这条记录
                cur.execute(
                    """
                    SELECT 1
                    FROM wellbeing
                    WHERE student_id = ? AND week = ?
                    """,
                    (student_id, week),
                )
                exists = cur.fetchone() is not None

                if exists:
                    # 2) 已有记录 -> UPDATE
                    cur.execute(
                        """
                        UPDATE wellbeing
                        SET mood = ?, stress_level = ?, sleep_hours = ?
                        WHERE student_id = ? AND week = ?
                        """,
                        (mood, stress_level, sleep_hours, student_id, week),
                    )
                else:
                    # 3) 不存在 -> INSERT 新记录
                    models.insert_wellbeing(conn, wb)

                conn.commit()
                return wb
            finally:
                conn.close()


# ---------------------------------------------------------------------------
# Attendance & Submission view types + repositories
# ---------------------------------------------------------------------------

@dataclass
class StudentAttendanceEntry:
    """
    Composite view for a student's attendance in a specific session.

    Attributes:
        session: Session entity.
        attendance: Attendance entity.
    """
    session: Session
    attendance: Attendance


@dataclass
class StudentSubmissionEntry:
    """
    Composite view for a student's submission for a specific assignment.

    Attributes:
        assignment: Assignment entity.
        submission: Submission entity.
    """
    assignment: Assignment
    submission: Submission


class AttendanceRepository:
    """Persistence logic for Attendance records."""
    def record_attendance(
        self,
        student_id: str,
        session_id: int,
        present: bool,
    ) -> Attendance:
        """
        为某个学生某个 session 记录/更新出勤状态。

        - 如果已有记录，就 UPDATE present；
        - 如果没有记录，就 INSERT 一条新的 attendance。
        """
        conn = get_connection()
        try:
            cur = conn.cursor()

            # 查是否已有记录
            cur.execute(
                """
                SELECT student_id, session_id, present
                FROM attendance
                WHERE student_id = ? AND session_id = ?
                """,
                (student_id, session_id),
            )
            row = cur.fetchone()

            if row:
                # 更新现有记录
                cur.execute(
                    """
                    UPDATE attendance
                    SET present = ?
                    WHERE student_id = ? AND session_id = ?
                    """,
                    (1 if present else 0, student_id, session_id),
                )
            else:
                # 插入新记录
                attendance = Attendance(
                    session_id=session_id,
                    student_id=student_id,
                    present=present,
                )
                models.insert_attendance(conn, attendance)

            # ⭐ 一定要提交，保证 1→0/0→1 都能生效
            conn.commit()

            return Attendance(
                session_id=session_id,
                student_id=student_id,
                present=present,
            )
        finally:
            conn.close()


    def list_for_student(self, student_id: str) -> List[StudentAttendanceEntry]:
            """
            返回某个学生 *所有已选课程* 下的所有 session，以及该 session 的出勤状态。

            逻辑：
            1. 从 enrollments 找到该学生选的所有课程。
            2. JOIN sessions，拿到这些课程的所有 session。
            3. LEFT JOIN attendance 看这个学生是否有出勤记录。
            4. 每一行组装为 StudentAttendanceEntry(session, attendance)：
            - 如果还没有 attendance 记录，则 present=False。
            """
            conn = get_connection()
            try:
                cur = conn.cursor()

                cur.execute(
                    """
                    SELECT
                        s.session_id,
                        s.course_id,
                        s.week,
                        s.label,
                        a.student_id AS attendance_student_id,
                        a.present    AS attendance_present
                    FROM enrollments e
                    JOIN sessions s
                        ON s.course_id = e.course_id
                    LEFT JOIN attendance a
                        ON a.session_id = s.session_id
                    AND a.student_id = ?
                    WHERE e.student_id = ?
                    ORDER BY s.course_id, s.week, s.session_id
                    """,
                    (student_id, student_id),
                )
                rows = cur.fetchall()

                results: List[StudentAttendanceEntry] = []
                for row in rows:
                    # Session 使用实体的 from_db_row（会带 course_id）
                    session = Session.from_db_row(row)

                    # 如果没有 attendance 记录，则默认 present=False
                    if row["attendance_student_id"] is None:
                        attendance = Attendance(
                            session_id=session.session_id,
                            student_id=student_id,
                            present=False,
                        )
                    else:
                        attendance = Attendance(
                            session_id=session.session_id,
                            student_id=row["attendance_student_id"],
                            present=bool(row["attendance_present"]),
                        )

                    results.append(
                        StudentAttendanceEntry(
                            session=session,
                            attendance=attendance,
                        )
                    )

                return results
            finally:
                conn.close()

    def add_for_student(self, student_id: str, date_str: str, present: bool) -> Attendance:
        """
        Create an attendance record for a student.

        Logic:
        - Determine the student's course (first enrollment).
        - Derive the week from the date_str (ISO week if parseable, otherwise int, else 1).
        - Find or create a Session for that course/week/label.
        - Insert an Attendance row for (student_id, session_id).
        """
        if not date_str:
            raise ValueError("date is required for attendance.")

        import datetime

        # Derive week
        week: int
        try:
            dt = datetime.date.fromisoformat(date_str)
            week = dt.isocalendar()[1]
        except Exception:
            try:
                week = int(date_str)
            except Exception:
                week = 1

        conn = get_connection()
        try:
            cur = conn.cursor()

            # 1) Find a course for the student
            cur.execute(
                """
                SELECT course_id
                FROM enrollments
                WHERE student_id = ?
                LIMIT 1
                """,
                (student_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise ValueError("Student is not enrolled in any course.")
            course_id = row["course_id"]

            # 2) Find or create session
            cur.execute(
                """
                SELECT session_id, course_id, week, label
                FROM sessions
                WHERE course_id = ? AND week = ? AND label = ?
                """,
                (course_id, week, date_str),
            )
            srow = cur.fetchone()
            if srow:
                session = Session.from_db_row(srow)
            else:
                session = Session(course_id=course_id, week=week, label=date_str)
                models.insert_session(conn, session)

            # 3) Create attendance
            attendance = Attendance(
                session_id=session.session_id,
                student_id=student_id,
                present=present,
            )
            models.insert_attendance(conn, attendance)
            return attendance
        finally:
            conn.close()

    def delete(self, student_id: str, session_id: int) -> None:
        """Delete a student's attendance row for a given session."""
        conn = get_connection()
        try:
            models.delete_attendance(conn, student_id, session_id)
        finally:
            conn.close()


class SubmissionRepository:
    """Persistence logic for assignment submissions."""
    def record_submission(
        self,
        student_id: str,
        assignment_id: int,
        submitted: bool,
        mark: Optional[float] = None,
    ) -> Submission:
        """
        为某个学生某个 assignment 记录/更新提交情况。

        - 如果已有记录，则 UPDATE；
        - 如果没有，则 INSERT。
        """
        conn = get_connection()
        try:
            cur = conn.cursor()

            # 先查是否已有记录
            cur.execute(
                """
                SELECT student_id, assignment_id, submitted, mark
                FROM submissions
                WHERE student_id = ? AND assignment_id = ?
                """,
                (student_id, assignment_id),
            )
            row = cur.fetchone()

            if row:
                # 更新现有记录
                cur.execute(
                    """
                    UPDATE submissions
                    SET submitted = ?, mark = ?
                    WHERE student_id = ? AND assignment_id = ?
                    """,
                    (1 if submitted else 0, mark, student_id, assignment_id),
                )
            else:
                # 新建记录
                submission = Submission(
                    student_id=student_id,
                    assignment_id=assignment_id,
                    submitted=submitted,
                    mark=mark,
                )
                models.insert_submission(conn, submission)

            # ⭐ 关键：无论是 UPDATE 还是 INSERT，都确保提交事务
            conn.commit()

            return Submission(
                student_id=student_id,
                assignment_id=assignment_id,
                submitted=submitted,
                mark=mark,
            )
        finally:
            conn.close()

    def list_for_student(self, student_id: str) -> List[StudentSubmissionEntry]:
        conn = get_connection()
        try:
            cur = conn.cursor()

            cur.execute(
                """
                SELECT
                    a.assignment_id,
                    a.course_id,
                    a.week,
                    a.title,
                    s.student_id,
                    s.submitted,
                    s.mark
                FROM enrollments e
                JOIN assignments a
                    ON a.course_id = e.course_id
                LEFT JOIN submissions s
                    ON s.assignment_id = a.assignment_id
                AND s.student_id = e.student_id
                WHERE e.student_id = ?
                ORDER BY a.course_id, a.week, a.assignment_id
                """,
                (student_id,),
            )
            rows = cur.fetchall()
            results: List[StudentSubmissionEntry] = []
            for row in rows:
                assignment = Assignment.from_db_row(row)
                if row["student_id"] is None:
                    submission = Submission(
                        student_id=student_id,
                        assignment_id=assignment.assignment_id,
                        submitted=False,
                        mark=None,
                    )
                else:
                    submission = Submission.from_db_row(row)
                results.append(
                    StudentSubmissionEntry(
                        assignment=assignment,
                        submission=submission,
                    )
                )
            return results
        finally:
            conn.close()

    def add_for_student(
        self,
        student_id: str,
        title: str,
        deadline: str,
        submitted: bool,
        mark: Optional[float] = None,
    ) -> Submission:
        """
        Add a submission for a student.

        - title -> Assignment.title
        - deadline -> used to derive week (ISO week or integer, fallback 1)
        - submitted -> boolean flag
        - mark -> optional numeric grade
        """
        if not title:
            raise ValueError("Assignment title is required.")

        import datetime

        week: int
        if deadline:
            try:
                dt = datetime.date.fromisoformat(deadline)
                week = dt.isocalendar()[1]
            except Exception:
                try:
                    week = int(deadline)
                except Exception:
                    week = 1
        else:
            week = 1

        conn = get_connection()
        try:
            cur = conn.cursor()

            # Determine student's course
            cur.execute(
                """
                SELECT course_id
                FROM enrollments
                WHERE student_id = ?
                LIMIT 1
                """,
                (student_id,),
            )
            row = cur.fetchone()
            if row is None:
                raise ValueError("Student is not enrolled in any course.")
            course_id = row["course_id"]

            # Find or create assignment
            cur.execute(
                """
                SELECT assignment_id, course_id, week, title
                FROM assignments
                WHERE course_id = ? AND week = ? AND title = ?
                """,
                (course_id, week, title),
            )
            arow = cur.fetchone()
            if arow:
                assignment = Assignment.from_db_row(arow)
            else:
                assignment = Assignment(course_id=course_id, week=week, title=title)
                models.insert_assignment(conn, assignment)

            submission = Submission(
                student_id=student_id,
                assignment_id=assignment.assignment_id,
                submitted=submitted,
                mark=mark,
            )
            models.insert_submission(conn, submission)
            return submission
        finally:
            conn.close()

    def delete(self, student_id: str, assignment_id: int) -> None:
        """Delete a submission for a student and assignment."""
        conn = get_connection()
        try:
            models.delete_submission(conn, student_id, assignment_id)
        finally:
            conn.close()
