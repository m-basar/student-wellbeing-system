from typing import List, Optional
import random
from .database import get_connection


def generate_student_number() -> str:
    conn = get_connection()
    try:
        while True:
            student_number = str(random.randint(100000, 999999))
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) as cnt FROM students WHERE student_number = ?", (student_number,))
            if cur.fetchone()['cnt'] == 0:
                return student_number
    finally:
        conn.close()


def create_student(first_name: str, last_name: str, email: str,
                   course_id: Optional[int] = None,
                   year_of_study: Optional[int] = None) -> int:
    conn = get_connection()
    try:
        student_number = generate_student_number()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO students (student_number, first_name, last_name, email, course_id, year_of_study)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (student_number, first_name, last_name, email, course_id, year_of_study),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_student(student_id: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.*, c.course_name
            FROM students s
            LEFT JOIN courses c ON s.course_id = c.course_id
            WHERE s.student_id = ?
            """,
            (student_id,),
        )
        return cur.fetchone()
    finally:
        conn.close()


def list_students() -> List[dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.student_id, s.student_number, s.first_name, s.last_name, s.email, 
                   s.course_id, s.year_of_study, c.course_name
            FROM students s
            LEFT JOIN courses c ON s.course_id = c.course_id
            ORDER BY last_name, first_name
            """
        )
        rows = cur.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def update_student(student_id: int, first_name: str, last_name: str, email: str,
                   course_id: Optional[int], year_of_study: Optional[int]) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE students
            SET first_name = ?, last_name = ?, email = ?, course_id = ?, year_of_study = ?
            WHERE student_id = ?
            """,
            (first_name, last_name, email, course_id, year_of_study, student_id),
        )
        conn.commit()
    finally:
        conn.close()


def delete_student(student_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.commit()
    finally:
        conn.close()


def add_wellbeing_survey(student_id: int, week_number: int,
                         stress_level: int, sleep_hours: float | None,
                         mood: str | None) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO wellbeing_surveys
                (student_id, week_number, stress_level, sleep_hours, mood)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student_id, week_number, stress_level, sleep_hours, mood),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_surveys_for_student(student_id: int) -> list[dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM wellbeing_surveys
            WHERE student_id = ?
            ORDER BY week_number
            """,
            (student_id,),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_attendance_record(student_id: int, date: str, attended: int) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO attendance_records (student_id, date, attended)
            VALUES (?, ?, ?)
            """,
            (student_id, date, attended),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_attendance_for_student(student_id: int) -> list[dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM attendance_records
            WHERE student_id = ?
            ORDER BY date
            """,
            (student_id,),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_attendance_record(attendance_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM attendance_records WHERE attendance_id = ?", (attendance_id,))
        conn.commit()
    finally:
        conn.close()


def add_submission_record(student_id: int, coursework_name: str, 
                         deadline: str, submitted_date: Optional[str], 
                         on_time: int) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO submission_records 
                (student_id, coursework_name, deadline, submitted_date, on_time)
            VALUES (?, ?, ?, ?, ?)
            """,
            (student_id, coursework_name, deadline, submitted_date, on_time),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def get_submissions_for_student(student_id: int) -> list[dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT * FROM submission_records
            WHERE student_id = ?
            ORDER BY deadline DESC
            """,
            (student_id,),
        )
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def delete_submission_record(submission_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM submission_records WHERE submission_id = ?", (submission_id,))
        conn.commit()
    finally:
        conn.close()


def create_course(course_name: str, department: Optional[str] = None) -> int:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO courses (course_name, department) VALUES (?, ?)",
            (course_name, department),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def list_courses() -> List[dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM courses ORDER BY course_name")
        rows = cur.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_course(course_id: int):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM courses WHERE course_id = ?", (course_id,))
        return cur.fetchone()
    finally:
        conn.close()


def update_course(course_id: int, course_name: str, department: Optional[str]) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE courses SET course_name = ?, department = ? WHERE course_id = ?",
            (course_name, department, course_id),
        )
        conn.commit()
    finally:
        conn.close()


def delete_course(course_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM courses WHERE course_id = ?", (course_id,))
        conn.commit()
    finally:
        conn.close()


def delete_wellbeing_survey(survey_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("DELETE FROM wellbeing_surveys WHERE survey_id = ?", (survey_id,))
        conn.commit()
    finally:
        conn.close()
