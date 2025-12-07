from collections import defaultdict
from typing import List, Dict, Optional
try:
    from .database import get_connection
except ImportError:  # running as top-level script/module
    from database import get_connection


def get_average_attendance_per_student() -> List[Dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.student_id,
                   s.first_name,
                   s.last_name,
                   SUM(a.attended) AS attended_count,
                   COUNT(a.attendance_id) AS total_sessions
            FROM students s
            LEFT JOIN attendance_records a
              ON s.student_id = a.student_id
            GROUP BY s.student_id
            ORDER BY s.last_name, s.first_name
            """
        )
        rows = cur.fetchall()
        result = []
        for r in rows:
            total = r["total_sessions"] or 0
            attended = r["attended_count"] or 0
            rate = (attended / total) * 100 if total > 0 else None
            result.append(
                {
                    "student_id": r["student_id"],
                    "name": f"{r['first_name']} {r['last_name']}",
                    "attended_count": attended,
                    "total_sessions": total,
                    "attendance_rate": rate,
                }
            )
        return result
    finally:
        conn.close()


def get_high_stress_students(min_weeks: int = 3,
                             threshold: int = 4) -> List[Dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.student_id,
                   s.first_name,
                   s.last_name,
                   COUNT(w.survey_id) AS high_stress_weeks
            FROM students s
            JOIN wellbeing_surveys w
              ON s.student_id = w.student_id
            WHERE w.stress_level >= ?
            GROUP BY s.student_id
            HAVING COUNT(w.survey_id) >= ?
            ORDER BY high_stress_weeks DESC
            """,
            (threshold, min_weeks),
        )
        rows = cur.fetchall()
        return [
            {
                "student_id": r["student_id"],
                "name": f"{r['first_name']} {r['last_name']}",
                "high_stress_weeks": r["high_stress_weeks"],
            }
            for r in rows
        ]
    finally:
        conn.close()


def get_weekly_stress_average() -> List[Dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT week_number,
                   AVG(stress_level) AS avg_stress,
                   COUNT(*) AS response_count
            FROM wellbeing_surveys
            GROUP BY week_number
            ORDER BY week_number
            """
        )
        rows = cur.fetchall()
        return [
            {
                "week_number": r["week_number"],
                "avg_stress": round(r["avg_stress"], 2),
                "response_count": r["response_count"],
            }
            for r in rows
        ]
    finally:
        conn.close()


def get_student_wellbeing_summary(student_id: int) -> Optional[Dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(stress_level) AS avg_stress,
                   AVG(sleep_hours) AS avg_sleep,
                   COUNT(*) AS total_surveys
            FROM wellbeing_surveys
            WHERE student_id = ?
            """,
            (student_id,)
        )
        row = cur.fetchone()
        if row and row["total_surveys"] > 0:
            return {
                "avg_stress": round(row["avg_stress"], 2) if row["avg_stress"] else None,
                "avg_sleep": round(row["avg_sleep"], 2) if row["avg_sleep"] else None,
                "total_surveys": row["total_surveys"],
            }
        return None
    finally:
        conn.close()


def get_submission_statistics() -> List[Dict]:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.student_id,
                   s.student_number,
                   s.first_name,
                   s.last_name,
                   COUNT(sub.submission_id) AS total_submissions,
                   SUM(CASE WHEN sub.on_time = 1 THEN 1 ELSE 0 END) AS on_time_count,
                   SUM(CASE WHEN sub.on_time = 0 THEN 1 ELSE 0 END) AS late_count
            FROM students s
            LEFT JOIN submission_records sub ON s.student_id = sub.student_id
            GROUP BY s.student_id
            HAVING COUNT(sub.submission_id) > 0
            ORDER BY s.last_name, s.first_name
            """
        )
        rows = cur.fetchall()
        result = []
        for r in rows:
            total = r["total_submissions"] or 0
            on_time = r["on_time_count"] or 0
            late = r["late_count"] or 0
            on_time_rate = (on_time / total * 100) if total > 0 else 0.0
            result.append({
                "student_id": r["student_id"],
                "student_number": r["student_number"],
                "name": f"{r['first_name']} {r['last_name']}",
                "total_submissions": total,
                "on_time_count": on_time,
                "late_count": late,
                "on_time_rate": round(on_time_rate, 1),
            })
        return result
    finally:
        conn.close()
