import os
import sys
import random
from uuid import uuid4
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session

try:
    # Package-style imports (when running as `python -m src.app`)
    from .database import init_db, get_connection
    from .entities import Student, Course
    from .repositories import (
        StudentRepository,
        CourseRepository,
        WellbeingRepository,
        AttendanceRepository,
        SubmissionRepository,
        StudentAttendanceEntry,
        StudentSubmissionEntry,
    )
    from . import analytics
    from .auth import authenticate_user
    from .survey_links import (
        generate_bulk_survey_links,
        validate_survey_token,
        mark_token_used,
    )
except ImportError:  # Fallback for running as `python src/app.py`
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from database import init_db, get_connection  # type: ignore
    from entities import Student, Course  # type: ignore
    from repositories import (  # type: ignore
        StudentRepository,
        CourseRepository,
        WellbeingRepository,
        AttendanceRepository,
        SubmissionRepository,
        StudentAttendanceEntry,
        StudentSubmissionEntry,
    )
    import analytics  # type: ignore
    from auth import authenticate_user  # type: ignore
    from survey_links import (  # type: ignore
        generate_bulk_survey_links,
        validate_survey_token,
        mark_token_used,
    )


# Define permissions based on role
def get_permissions(role: str = None) -> dict:
    """
    Return permissions dict based on user role.
    If role is None or unrecognized, return limited permissions.
    """
    if role == "wellbeing_officer":
        # Wellbeing officers: can view all student data for early warning analysis, manage students and wellbeing
        return {
            "view_student_identity": True,
            "view_all_data": False,
            "modify_data": False,
            "can_modify_students": True,
            "can_modify_courses": False,
            "can_view_courses": True,
            "can_add_sessions": False,
            "can_edit_attendance": False,
            "can_edit_submissions": False,
            "view_analytics": True,
            "can_send_surveys": True,
            "can_edit_wellbeing": True,
            "view_individual_reports": True,
            "view_group_reports": True,
            "view_attendance_analytics": True,
            "view_stress_analytics": True,
            "view_submission_analytics": True,
        }
    elif role == "course_leader":
        # Course leaders: manage courses, sessions, attendance, submissions (no wellbeing access)
        return {
            "view_student_identity": True,
            "view_all_data": False,
            "modify_data": True,
            "can_modify_students": True,
            "can_modify_courses": True,
            "can_view_courses": True,
            "can_add_sessions": True,
            "can_edit_attendance": True,
            "can_edit_submissions": True,
            "view_analytics": True,
            "can_send_surveys": False,
            "can_edit_wellbeing": False,
            "view_individual_reports": True,
            "view_group_reports": False,
            "view_attendance_analytics": True,
            "view_stress_analytics": False,
            "view_submission_analytics": True,
        }
    else:
        # Default: no permissions
        return {
            "view_student_identity": False,
            "view_all_data": False,
            "modify_data": False,
            "can_modify_students": False,
            "can_modify_courses": False,
            "can_view_courses": False,
            "can_add_sessions": False,
            "can_edit_attendance": False,
            "can_edit_submissions": False,
            "view_analytics": False,
            "can_send_surveys": False,
            "can_edit_wellbeing": False,
            "view_individual_reports": False,
            "view_group_reports": False,
            "view_attendance_analytics": False,
            "view_stress_analytics": False,
            "view_submission_analytics": False,
        }


# 一个全开放的 permissions，兼容模板但不做权限控制
FULL_PERMISSIONS = get_permissions("wellbeing_officer")



def login_required(f):
    """Decorator to require login for protected routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "username" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function


def generate_student_id() -> str:
    """Generate a random 6-digit student ID."""
    return str(random.randint(100000, 999999))


def create_app() -> Flask:
    # 确保模板路径正确
    template_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "templates")
    )
    app = Flask(__name__, template_folder=template_dir)
    app.config["SECRET_KEY"] = "change-this-in-real-life-use-strong-secret"

    # 初始化数据库（新的 init_db(conn) 签名）
    conn = get_connection()
    try:
        init_db(conn)
    finally:
        conn.close()

    # 仓储实例
    student_repo = StudentRepository()
    course_repo = CourseRepository()
    wellbeing_repo = WellbeingRepository()
    attendance_repo = AttendanceRepository()
    submission_repo = SubmissionRepository()

    # ------------------------------------------------------------------
    # 登录 / 登出（不再保护任何路由，只是保留登录页面）
    # ------------------------------------------------------------------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        """
        使用 authenticate_user 做简单登录，只存 session，不做访问控制。
        """
        if request.method == "POST":
            username = request.form.get("username")
            password = request.form.get("password")

            user = authenticate_user(username, password)
            if user:
                session.clear()
                session["username"] = user["username"]
                session["role"] = user["role"]
                session["email"] = user.get("email")
                flash(f"Welcome back, {username}!", "success")
                return redirect(url_for("index"))
            else:
                flash("Invalid username or password", "error")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out", "success")
        return redirect(url_for("index"))

    # ------------------------------------------------------------------
    # 匿名 wellbeing 问卷（通过 token）
    # ------------------------------------------------------------------
    @app.route("/survey/<token>", methods=["GET", "POST"])
    def anonymous_survey(token: str):
        student_id = validate_survey_token(token)

        if not student_id:
            flash("Invalid or expired survey link", "error")
            return render_template("survey_expired.html")

        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found", "error")
            return render_template("survey_expired.html")

        import datetime

        week_number = datetime.date.today().isocalendar()[1]

        if request.method == "POST":
            stress_level = request.form.get("stress_level", type=int)
            sleep_hours = request.form.get("sleep_hours", type=float)
            mood = request.form.get("mood", "")

            if not stress_level or not (1 <= stress_level <= 5):
                flash("Please select a valid stress level", "error")
                return render_template(
                    "anonymous_survey.html",
                    token=token,
                    student=student,
                    week_number=week_number,
                )

            wellbeing_repo.record_for_student(
                student_id=str(student.student_id),
                week=week_number,
                stress_level=stress_level,
                sleep_hours=sleep_hours if sleep_hours is not None else 0.0,
                mood=mood or None,
            )
            mark_token_used(token)
            return render_template("survey_thank_you.html")

        return render_template(
            "anonymous_survey.html",
            token=token,
            student=student,
            week_number=week_number,
        )

    # ------------------------------------------------------------------
    # 首页
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        # Redirect to login if user is not authenticated
        if "username" not in session:
            return redirect(url_for("login"))
        user_role = session.get("role")
        permissions = get_permissions(user_role)
        return render_template("index.html", permissions=permissions)

    # ------------------------------------------------------------------
    # 学生：列表 / 新增 / 编辑 / 删除
    # ------------------------------------------------------------------
    @app.route("/students")
    @login_required
    def students_list():
        user_role = session.get("role")
        permissions = get_permissions(user_role)
        
        # Get search query from request args
        search_query = request.args.get("search", "").strip()
        
        # Get all students
        all_students = student_repo.list_all()
        
        # Filter students if search query exists
        if search_query:
            search_lower = search_query.lower()
            students = [
                s for s in all_students
                if search_lower in s.student_id.lower()
                or search_lower in s.first_name.lower()
                or search_lower in s.last_name.lower()
                or search_lower in f"{s.first_name} {s.last_name}".lower()
            ]
        else:
            students = all_students
            
        return render_template("students.html", students=students, permissions=permissions)

    @app.route("/students/add", methods=["GET", "POST"])
    @login_required
    def add_student():
        if request.method == "POST":
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip()
            year_of_study_raw = request.form.get("year_of_study") or None
            # 多门课程：course_ids 是 list[int]
            course_ids = [
                int(cid) for cid in request.form.getlist("course_ids") if cid
            ]

            if not first_name or not last_name or not email:
                flash("First name, last name, and email are required.", "error")
            else:
                year_of_study = (
                    int(year_of_study_raw) if year_of_study_raw is not None else None
                )
                new_student = Student(
                    student_id=generate_student_id(),
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    year_of_study=year_of_study,
                )

                student_repo.create(new_student, course_ids=course_ids)
                flash("Student created successfully.", "success")
                return redirect(url_for("students_list"))

        courses = course_repo.list_all()
        selected_course_ids: list[int] = []

        return render_template(
            "student_detail.html",
            mode="add",
            student=None,
            courses=courses,
            selected_course_ids=selected_course_ids,
        )

    @app.route("/students/<student_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_student(student_id: str):
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip()
            year_of_study_raw = request.form.get("year_of_study") or None
            course_ids = [
                int(cid) for cid in request.form.getlist("course_ids") if cid
            ]

            if not first_name or not last_name or not email:
                flash("First name, last_name, and email are required.", "error")
            else:
                student.first_name = first_name
                student.last_name = last_name
                student.email = email
                student.year_of_study = (
                    int(year_of_study_raw) if year_of_study_raw else None
                )

                student_repo.update(student, course_ids=course_ids)
                flash("Student updated.", "success")
                return redirect(url_for("students_list"))

        courses = course_repo.list_all()
        selected_course_ids = student_repo.get_enrolled_course_ids(str(student_id))

        return render_template(
            "student_detail.html",
            mode="edit",
            student=student,
            courses=courses,
            selected_course_ids=selected_course_ids,
        )

    @app.route("/students/<student_id>/delete", methods=["POST"])
    @login_required
    def delete_student(student_id: str):
        user_role = session.get("role")
        permissions = get_permissions(user_role)
        
        if not permissions.get("can_modify_students"):
            flash("You do not have permission to delete students.", "error")
            return redirect(url_for("students_list"))
        
        student_repo.delete(str(student_id))
        flash("Student deleted.", "success")
        return redirect(url_for("students_list"))

    # ------------------------------------------------------------------
    # 学生 wellbeing 详细视图
    # ------------------------------------------------------------------
    @app.route("/students/<student_id>/wellbeing", methods=["GET", "POST"])
    def student_wellbeing(student_id: str):
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            week_number = int(request.form.get("week_number"))
            stress_level = int(request.form.get("stress_level"))
            sleep_hours_raw = request.form.get("sleep_hours") or None
            mood = request.form.get("mood") or None

            if stress_level < 1 or stress_level > 5:
                flash("Stress level must be between 1 and 5.", "error")
            else:
                sleep_hours = (
                    float(sleep_hours_raw) if sleep_hours_raw is not None else 0.0
                )
                wellbeing_repo.record_for_student(
                    student_id=str(student.student_id),
                    week=week_number,
                    stress_level=stress_level,
                    sleep_hours=sleep_hours,
                    mood=mood,
                )
                flash("Wellbeing entry added.", "success")

        wellbeing_list = wellbeing_repo.list_for_student(str(student_id))
        return render_template(
            "student_wellbeing.html",
            student=student,
            surveys=wellbeing_list,
        )

    # ------------------------------------------------------------------
    # 学生出勤
    # ------------------------------------------------------------------
    @app.route("/students/<student_id>/attendance", methods=["GET", "POST"])
    def student_attendance(student_id: str):
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        # 先获取该学生的所有 session + 出勤状态
        attendance_entries: list[StudentAttendanceEntry] = attendance_repo.list_for_student(
            str(student_id)
        )

        if request.method == "POST":
            session_id_raw = request.form.get("session_id")
            present_raw = request.form.get("present", "0")

            if not session_id_raw:
                flash("Missing session_id for attendance update.", "error")
            else:
                try:
                    session_id = int(session_id_raw)
                except (TypeError, ValueError):
                    flash("Invalid session_id.", "error")
                else:
                    try:
                        present = bool(int(present_raw))
                    except ValueError:
                        present = False

                    try:
                        attendance_repo.record_attendance(
                            student_id=str(student.student_id),
                            session_id=session_id,
                            present=present,
                        )
                        flash("Attendance status updated.", "success")
                        # 更新完再重新加载数据
                        attendance_entries = attendance_repo.list_for_student(str(student_id))
                    except ValueError as e:
                        flash(str(e), "error")

        # 🔹 根据 attendance_entries 里出现过的 course_id 构建 courses_by_id
        courses_by_id: dict[int, Course] = {}
        for entry in attendance_entries:
            cid = entry.session.course_id
            if cid is not None and cid not in courses_by_id:
                course = course_repo.get(cid)
                if course:
                    courses_by_id[cid] = course

        return render_template(
            "student_attendance.html",
            student=student,
            attendance=attendance_entries,
            courses_by_id=courses_by_id,  # 👈 传给模板
        )

    @app.route("/attendance/<int:session_id>/delete", methods=["POST"])
    def delete_attendance(session_id: int):
        student_id = request.form.get("student_id")
        if not student_id:
            flash("Missing student_id for attendance deletion.", "error")
        else:
            attendance_repo.delete(str(student_id), session_id)
            flash("Attendance record deleted.", "success")
        return redirect(request.referrer or url_for("students_list"))

    # ------------------------------------------------------------------
    # 学生作业提交
    # ------------------------------------------------------------------
    @app.route("/students/<student_id>/submissions", methods=["GET", "POST"])
    def student_submissions(student_id: str):
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        submissions: list[StudentSubmissionEntry] = submission_repo.list_for_student(
            str(student_id)
        )

        if request.method == "POST":
            assignment_id_raw = request.form.get("assignment_id")
            submitted_raw = request.form.get("submitted", "0")

            if not assignment_id_raw:
                flash("Missing assignment_id.", "error")
            else:
                try:
                    assignment_id = int(assignment_id_raw)
                except (TypeError, ValueError):
                    flash("Invalid assignment_id.", "error")
                else:
                    try:
                        submitted = bool(int(submitted_raw))
                    except ValueError:
                        submitted = False

                    try:
                        submission_repo.record_submission(
                            student_id=str(student.student_id),
                            assignment_id=assignment_id,
                            submitted=submitted,
                            mark=None,
                        )
                        flash("Submission status updated.", "success")
                        submissions = submission_repo.list_for_student(str(student_id))
                    except ValueError as e:
                        flash(str(e), "error")

        # 🔹 构造 courses_by_id：从 submissions 里提取所有 course_id
        courses_by_id: dict[int, Course] = {}
        for entry in submissions:
            cid = entry.assignment.course_id
            if cid not in courses_by_id:
                course = course_repo.get(cid)
                if course:
                    courses_by_id[cid] = course

        return render_template(
            "student_submissions.html",
            student=student,
            submissions=submissions,
            courses_by_id=courses_by_id,
        )

    @app.route("/submissions/<int:assignment_id>/delete", methods=["POST"])
    def delete_submission(assignment_id: int):
        student_id = request.form.get("student_id")
        if not student_id:
            flash("Missing student_id for submission deletion.", "error")
        else:
            submission_repo.delete(str(student_id), assignment_id)
            flash("Submission record deleted.", "success")
        return redirect(request.referrer or url_for("students_list"))

    @app.route("/wellbeing/<int:survey_id>/delete", methods=["POST"])
    def delete_wellbeing(survey_id: int):
        """
        删除单个学生在某一周的 wellbeing 记录。
        - survey_id 实际上是 week
        - 需要同时拿到 student_id 才能删除（因为 PK 是 student_id + week）
        """
        student_id = request.form.get("student_id")
        if not student_id:
            flash("Missing student_id for wellbeing deletion.", "error")
            return redirect(request.referrer or url_for("students_list"))

        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                DELETE FROM wellbeing
                WHERE student_id = ? AND week = ?
                """,
                (student_id, survey_id),
            )
            conn.commit()

            if cur.rowcount > 0:
                flash("Wellbeing entry deleted.", "success")
            else:
                flash("Wellbeing entry not found.", "warning")
        finally:
            conn.close()

        return redirect(request.referrer or url_for("students_list"))

    # ------------------------------------------------------------------
    # 课程
    # ------------------------------------------------------------------
    @app.route("/courses")
    @login_required
    def courses_list():
        courses = course_repo.list_all()
        user_role = session.get("role")
        permissions = get_permissions(user_role)
        return render_template("courses.html", courses=courses, permissions=permissions)

    @app.route("/courses/add", methods=["GET", "POST"])
    def add_course():
        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            department = request.form.get("department", "").strip() or None

            if not course_name:
                flash("Course name is required.", "error")
            else:
                course = Course(name=course_name, department=department)
                course_repo.create(course)
                flash("Course created successfully.", "success")
                return redirect(url_for("courses_list"))

        return render_template("course_form.html", mode="add", course=None)

    @app.route("/courses/edit/<int:course_id>", methods=["GET", "POST"])
    def edit_course(course_id: int):
        course = course_repo.get(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))

        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            department = request.form.get("department", "").strip() or None

            if not course_name:
                flash("Course name is required.", "error")
            else:
                course.name = course_name
                course.department = department
                course_repo.update(course)
                flash("Course updated successfully.", "success")
                return redirect(url_for("courses_list"))

        sessions = course_repo.list_sessions(course.course_id)
        assignments = course_repo.list_assignments(course.course_id)

        return render_template(
            "course_form.html",
            mode="edit",
            course=course,
            sessions=sessions,
            assignments=assignments,
        )

    @app.route("/courses/delete/<int:course_id>", methods=["POST"])
    def delete_course(course_id: int):
        course_repo.delete(course_id)
        flash("Course deleted successfully.", "success")
        return redirect(url_for("courses_list"))

    @app.route("/courses/<int:course_id>/sessions/add", methods=["POST"])
    def add_course_session(course_id: int):
        course = course_repo.get(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))

        week_raw = request.form.get("week", "").strip()
        label = request.form.get("label", "").strip() or None

        try:
            week = int(week_raw)
            if week <= 0:
                raise ValueError
        except ValueError:
            flash("Week must be a positive integer.", "error")
            return redirect(url_for("edit_course", course_id=course_id))

        course_repo.add_session(course_id=course.course_id, week=week, label=label)
        flash("Session added.", "success")
        return redirect(url_for("edit_course", course_id=course_id))

    @app.route("/courses/<int:course_id>/sessions/<int:session_id>/delete", methods=["POST"])
    def delete_course_session(course_id: int, session_id: int):
        course = course_repo.get(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))

        course_repo.delete_session(session_id)
        flash("Session deleted.", "success")
        return redirect(url_for("edit_course", course_id=course_id))


    @app.route("/courses/<int:course_id>/assignments/add", methods=["POST"])
    def add_course_assignment(course_id: int):
        course = course_repo.get(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))

        week_raw = request.form.get("week", "").strip()
        title = request.form.get("title", "").strip()

        if not title:
            flash("Assignment title is required.", "error")
            return redirect(url_for("edit_course", course_id=course_id))

        try:
            week = int(week_raw)
            if week <= 0:
                raise ValueError
        except ValueError:
            flash("Week must be a positive integer.", "error")
            return redirect(url_for("edit_course", course_id=course_id))

        course_repo.add_assignment(course_id=course.course_id, week=week, title=title)
        flash("Assignment added.", "success")
        return redirect(url_for("edit_course", course_id=course_id))


    @app.route("/courses/<int:course_id>/assignments/<int:assignment_id>/delete", methods=["POST"])
    def delete_course_assignment(course_id: int, assignment_id: int):
        course = course_repo.get(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))

        course_repo.delete_assignment(assignment_id)
        flash("Assignment deleted.", "success")
        return redirect(url_for("edit_course", course_id=course_id))


    # ------------------------------------------------------------------
    # 批量问卷链接 & analytics（内部目前仍直接访问 DB）
    # ------------------------------------------------------------------
    @app.route("/send-surveys", methods=["GET", "POST"])
    @login_required
    def send_surveys():
        base_url = request.url_root.rstrip("/")
        results = generate_bulk_survey_links(base_url)

        return render_template(
            "survey_links.html",
            links=results["links"],
            total=results["total"],
        )

    @app.route("/analytics")
    @login_required
    def analytics_view():
        # Get permissions based on user's role
        user_role = session.get("role")
        permissions = get_permissions(user_role)

        attendance = analytics.get_average_attendance_per_student()
        high_stress = analytics.get_high_stress_students()
        weekly_stress = analytics.get_weekly_stress_average()
        submissions = analytics.get_submission_statistics()

        return render_template(
            "analytics.html",
            attendance=attendance,
            high_stress=high_stress,
            weekly_stress=weekly_stress,
            submissions=submissions,
            permissions=permissions,
        )

    # ------------------------------------------------------------------
    # 学生个人报告
    # ------------------------------------------------------------------
    @app.route("/reports/individual/<student_id>")
    @login_required
    def individual_report(student_id: str):
        user_role = session.get("role")
        permissions = get_permissions(user_role)
        
        # Check if user has permission to view individual reports
        if not permissions.get("view_individual_reports"):
            flash("You do not have permission to view individual reports.", "error")
            return redirect(url_for("index"))
        
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        # Only fetch data user has permission to see
        attendance_entries = []
        attendance_rate = 0
        if permissions.get("view_attendance_analytics"):
            attendance_entries = attendance_repo.list_for_student(str(student_id))
            total_sessions = len(attendance_entries)
            attended_sessions = sum(
                1 for entry in attendance_entries if entry.attendance.present
            )
            attendance_rate = (
                attended_sessions / total_sessions * 100 if total_sessions > 0 else 0
            )

        submission_entries = []
        submission_rate = 0
        if permissions.get("view_submission_analytics"):
            submission_entries = submission_repo.list_for_student(str(student_id))
            total_assignments = len(submission_entries)
            submitted_assignments = sum(
                1 for entry in submission_entries if entry.submission.submitted
            )
            submission_rate = (
                submitted_assignments / total_assignments * 100
                if total_assignments > 0
                else 0
            )

        surveys = []
        avg_stress = 0
        if permissions.get("view_stress_analytics"):
            surveys = wellbeing_repo.list_for_student(str(student_id))
            avg_stress = (
                sum(wb.stress_level for wb in surveys) / len(surveys) if surveys else 0
            )

        return render_template(
            "individual_report.html",
            student=student,
            attendance=attendance_entries,
            attendance_rate=attendance_rate,
            submissions=submission_entries,
            submission_rate=submission_rate,
            surveys=surveys,
            avg_stress=avg_stress,
            permissions=permissions,
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="127.0.0.1", port=5000)
