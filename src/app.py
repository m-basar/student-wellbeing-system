import os
import sys
from uuid import uuid4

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


# 一个全开放的 permissions，兼容模板但不做权限控制
FULL_PERMISSIONS = {
    "view_student_identity": True,
    "view_all_data": True,
    "modify_data": True,
    "can_modify_students": True,
    "view_analytics": True,
    "can_send_surveys": True,
    "view_individual_reports": True,
    "view_group_reports": True,
}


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
        permissions = FULL_PERMISSIONS
        return render_template("index.html", permissions=permissions)

    # ------------------------------------------------------------------
    # 学生：列表 / 新增 / 编辑 / 删除
    # ------------------------------------------------------------------
    @app.route("/students")
    def students_list():
        permissions = FULL_PERMISSIONS
        students = student_repo.list_all()
        return render_template("students.html", students=students, permissions=permissions)

    @app.route("/students/add", methods=["GET", "POST"])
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
                    student_id=str(uuid4()),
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
    def delete_student(student_id: str):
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

        if request.method == "POST":
            date = request.form.get("date", "").strip()
            attended_raw = request.form.get("attended", "0")
            present = False
            try:
                present = bool(int(attended_raw))
            except ValueError:
                present = False

            try:
                attendance_repo.add_for_student(
                    student_id=str(student.student_id),
                    date_str=date,
                    present=present,
                )
                flash("Attendance record added.", "success")
            except ValueError as e:
                flash(str(e), "error")

        attendance: list[StudentAttendanceEntry] = attendance_repo.list_for_student(
            str(student_id)
        )

        return render_template(
            "student_attendance.html",
            student=student,
            attendance=attendance,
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

        if request.method == "POST":
            coursework_name = request.form.get("coursework_name", "").strip()
            deadline = request.form.get("deadline", "").strip()
            submitted_date = request.form.get("submitted_date") or None
            on_time_raw = request.form.get("on_time", "0")

            submitted = False
            # 有 submitted_date 或 on_time = 1 就视为已提交
            if submitted_date:
                submitted = True
            else:
                try:
                    submitted = bool(int(on_time_raw))
                except ValueError:
                    submitted = False

            try:
                submission_repo.add_for_student(
                    student_id=str(student.student_id),
                    title=coursework_name,
                    deadline=deadline,
                    submitted=submitted,
                    mark=None,
                )
                flash("Submission record added.", "success")
            except ValueError as e:
                flash(str(e), "error")

        submissions: list[StudentSubmissionEntry] = submission_repo.list_for_student(
            str(student_id)
        )

        return render_template(
            "student_submissions.html",
            student=student,
            submissions=submissions,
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

    # wellbeing 删除目前不再真正操作 DB，只给出提示
    @app.route("/wellbeing/<int:survey_id>/delete", methods=["POST"])
    def delete_wellbeing(survey_id: int):  # noqa: ARG001
        flash(
            "Deleting wellbeing surveys is not supported with the current schema.",
            "warning",
        )
        return redirect(request.referrer or url_for("students_list"))

    # ------------------------------------------------------------------
    # 课程
    # ------------------------------------------------------------------
    @app.route("/courses")
    def courses_list():
        courses = course_repo.list_all()
        return render_template("courses.html", courses=courses)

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

        return render_template("course_form.html", mode="edit", course=course)

    @app.route("/courses/delete/<int:course_id>", methods=["POST"])
    def delete_course(course_id: int):
        course_repo.delete(course_id)
        flash("Course deleted successfully.", "success")
        return redirect(url_for("courses_list"))

    # ------------------------------------------------------------------
    # 批量问卷链接 & analytics（内部目前仍直接访问 DB）
    # ------------------------------------------------------------------
    @app.route("/send-surveys", methods=["GET", "POST"])
    def send_surveys():
        base_url = request.url_root.rstrip("/")
        results = generate_bulk_survey_links(base_url)

        return render_template(
            "survey_links.html",
            links=results["links"],
            total=results["total"],
        )

    @app.route("/analytics")
    def analytics_view():
        permissions = FULL_PERMISSIONS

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
    def individual_report(student_id: str):
        student = student_repo.get(str(student_id))
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        attendance_entries = attendance_repo.list_for_student(str(student_id))
        submission_entries = submission_repo.list_for_student(str(student_id))
        surveys = wellbeing_repo.list_for_student(str(student_id))

        total_sessions = len(attendance_entries)
        attended_sessions = sum(
            1 for entry in attendance_entries if entry.attendance.present
        )
        attendance_rate = (
            attended_sessions / total_sessions * 100 if total_sessions > 0 else 0
        )

        total_assignments = len(submission_entries)
        submitted_assignments = sum(
            1 for entry in submission_entries if entry.submission.submitted
        )
        submission_rate = (
            submitted_assignments / total_assignments * 100
            if total_assignments > 0
            else 0
        )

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
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="127.0.0.1", port=5000)
