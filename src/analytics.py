from typing import List, Dict, Optional

try:
    from .database import get_connection
except ImportError:  # running as top-level script/module
    from database import get_connection


def get_average_attendance_per_student() -> List[Dict]:
    """
    使用新 schema：
        students(student_id, ...)
        attendance(student_id, session_id, present)
        sessions(session_id, course_id, week, label)

    我们按学生统计：
        - attended_count: present=1 的次数
        - total_sessions: 有记录的 session 数
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                s.student_id,
                s.first_name,
                s.last_name,
                SUM(CASE WHEN a.present = 1 THEN 1 ELSE 0 END) AS attended_count,
                COUNT(a.session_id) AS total_sessions
            FROM students s
            LEFT JOIN attendance a
                ON s.student_id = a.student_id
            GROUP BY s.student_id
            ORDER BY s.last_name, s.first_name
            """
        )
        rows = cur.fetchall()
        result: List[Dict] = []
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
    """
    使用 wellbeing 表：
        wellbeing(student_id, mood, week, stress_level, sleep_hours)

    找出 stress_level >= threshold 的周数 >= min_weeks 的学生。
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                s.student_id,
                s.first_name,
                s.last_name,
                COUNT(w.week) AS high_stress_weeks
            FROM students s
            JOIN wellbeing w
                ON s.student_id = w.student_id
            WHERE w.stress_level >= ?
            GROUP BY s.student_id
            HAVING COUNT(w.week) >= ?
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
    """
    按 week 统计平均 stress_level 和样本数。
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                week AS week_number,
                AVG(stress_level) AS avg_stress,
                COUNT(*) AS response_count
            FROM wellbeing
            GROUP BY week
            ORDER BY week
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
    """
    汇总单个学生的 wellbeing 情况。
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                AVG(stress_level) AS avg_stress,
                AVG(sleep_hours) AS avg_sleep,
                COUNT(*) AS total_surveys
            FROM wellbeing
            WHERE student_id = ?
            """,
            (student_id,),
        )
        row = cur.fetchone()
        if row and row["total_surveys"] > 0:
            return {
                "avg_stress": round(row["avg_stress"], 2)
                if row["avg_stress"] is not None
                else None,
                "avg_sleep": round(row["avg_sleep"], 2)
                if row["avg_sleep"] is not None
                else None,
                "total_surveys": row["total_surveys"],
            }
        return None
    finally:
        conn.close()


def get_submission_statistics() -> List[Dict]:
    """
    原逻辑想统计：
        - 每个学生提交了多少作业
        - 准时 / 迟交 次数（旧表 submission_records.on_time）

    新 schema 没有 on_time、也没有 submission_id：
        assignments(assignment_id, course_id, week, title)
        submissions(student_id, assignment_id, submitted, mark)
        enrollments(student_id, course_id)

    这里我们改为：
        - total_assignments: 该学生所选课程下的作业总数
        - on_time_count: 提交了(submitted=1)的作业数
        - late_count: total_assignments - on_time_count（未提交视为“late/未完成”）
        - on_time_rate: on_time_count / total_assignments * 100

    为了兼容前端模板字段名，保留 "student_number" 字段，用 student_id 填充。
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                s.student_id,
                s.first_name,
                s.last_name,
                COUNT(DISTINCT a.assignment_id) AS total_assignments,
                SUM(CASE WHEN sub.submitted = 1 THEN 1 ELSE 0 END) AS submitted_count
            FROM students s
            JOIN enrollments e
                ON e.student_id = s.student_id
            JOIN assignments a
                ON a.course_id = e.course_id
            LEFT JOIN submissions sub
                ON sub.assignment_id = a.assignment_id
               AND sub.student_id = s.student_id
            GROUP BY s.student_id
            HAVING total_assignments > 0
            ORDER BY s.last_name, s.first_name
            """
        )
        rows = cur.fetchall()
        result: List[Dict] = []
        for r in rows:
            total = r["total_assignments"] or 0
            submitted = r["submitted_count"] or 0
            late = max(total - submitted, 0)
            on_time_rate = (submitted / total * 100) if total > 0 else 0.0
            result.append(
                {
                    "student_id": r["student_id"],
                    # 兼容旧模板字段名：
                    "student_number": r["student_id"],
                    "name": f"{r['first_name']} {r['last_name']}",
                    "total_submissions": total,
                    "on_time_count": submitted,
                    "late_count": late,
                    "on_time_rate": round(on_time_rate, 1),
                }
            )
        return result
    finally:
        conn.close()
