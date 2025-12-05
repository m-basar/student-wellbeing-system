import os
import sys
from flask import Flask, render_template, request, redirect, url_for, flash, session

try:
    from .database import init_db
    from . import models
    from . import analytics
    from .auth import (
        login_required, role_required, authenticate_user, 
        get_user_permissions, can_view_student_identity,
        ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER, ROLE_STUDENT
    )
    from .survey_links import generate_bulk_survey_links, validate_survey_token, mark_token_used
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src.database import init_db
    from src import models
    from src import analytics
    from src.auth import (
        login_required, role_required, authenticate_user, 
        get_user_permissions, can_view_student_identity,
        ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER, ROLE_STUDENT
    )
    from src.survey_links import generate_bulk_survey_links, validate_survey_token, mark_token_used

def create_app():
    template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates'))
    app = Flask(__name__, template_folder=template_dir)
    app.config["SECRET_KEY"] = "change-this-in-real-life-use-strong-secret"

    init_db()

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username = request.form.get("username")
            password = request.form.get("password")
            
            user = authenticate_user(username, password)
            if user:
                session['user_id'] = user['user_id']
                session['username'] = user['username']
                session['role'] = user['role']
                session['student_id'] = user['student_id']
                
                flash(f'Welcome back, {username}!', 'success')
                return redirect(url_for('index'))
            else:
                flash('Invalid username or password', 'error')
        
        return render_template('login.html')

    @app.route("/logout")
    def logout():
        session.clear()
        flash('You have been logged out', 'success')
        return redirect(url_for('login'))

    @app.route("/survey/<token>", methods=["GET", "POST"])
    def anonymous_survey(token):
        student_id = validate_survey_token(token)
        
        if not student_id:
            flash('Invalid or expired survey link', 'error')
            return render_template('survey_expired.html')
        
        student = models.get_student(student_id)
        if not student:
            flash('Student not found', 'error')
            return render_template('survey_expired.html')
        
        import datetime
        week_number = datetime.datetime.now().isocalendar()[1]
        
        if request.method == "POST":
            stress_level = request.form.get('stress_level', type=int)
            sleep_hours = request.form.get('sleep_hours', type=float)
            mood = request.form.get('mood', '')
            
            if not stress_level or not (1 <= stress_level <= 5):
                flash('Please select a valid stress level', 'error')
                return render_template('anonymous_survey.html', token=token, student=dict(student), week_number=week_number)
            
            models.add_wellbeing_survey(student_id, week_number, stress_level, sleep_hours, mood)
            mark_token_used(token)
            
            return render_template('survey_thank_you.html')
        
        return render_template('anonymous_survey.html', token=token, student=dict(student), week_number=week_number)

    @app.route("/")
    @login_required
    def index():
        permissions = get_user_permissions(session.get('role'))
        return render_template("index.html", permissions=permissions)

    @app.route("/students")
    @login_required
    def students_list():
        role = session.get('role')
        permissions = get_user_permissions(role)
        
        students = models.list_students()
        
        if not permissions['view_student_identity']:
            for student in students:
                student['first_name'] = 'Anonymous'
                student['last_name'] = 'Student'
                student['email'] = 'Hidden'
        
        return render_template("students.html", students=students, permissions=permissions)

    @app.route("/students/add", methods=["GET", "POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def add_student():
        if request.method == "POST":
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip()
            course_id = request.form.get("course_id") or None
            year_of_study = request.form.get("year_of_study") or None

            if not first_name or not last_name or not email:
                flash("First name, last name, and email are required.", "error")
            else:
                models.create_student(first_name, last_name, email, course_id, year_of_study)
                flash("Student created successfully.", "success")
                return redirect(url_for("students_list"))

        courses = models.list_courses()
        return render_template("student_detail.html", mode="add", student=None, courses=courses)

    @app.route("/students/<int:student_id>/edit", methods=["GET", "POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def edit_student(student_id):
        student = models.get_student(student_id)
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip()
            course_id = request.form.get("course_id") or None
            year_of_study = request.form.get("year_of_study") or None

            if not first_name or not last_name or not email:
                flash("First name, last name, and email are required.", "error")
            else:
                models.update_student(
                    student_id, first_name, last_name, email, course_id, year_of_study
                )
                flash("Student updated.", "success")
                return redirect(url_for("students_list"))

        courses = models.list_courses()
        return render_template("student_detail.html",
                               mode="edit",
                               student=dict(student),
                               courses=courses)

    @app.route("/students/<int:student_id>/delete", methods=["POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def delete_student(student_id):
        models.delete_student(student_id)
        flash("Student deleted.", "success")
        return redirect(url_for("students_list"))

    @app.route("/students/<int:student_id>/wellbeing", methods=["GET", "POST"])
    @login_required
    def student_wellbeing(student_id):
        student = models.get_student(student_id)
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            week_number = int(request.form.get("week_number"))
            stress_level = int(request.form.get("stress_level"))
            sleep_hours = request.form.get("sleep_hours") or None
            mood = request.form.get("mood") or None

            if stress_level < 1 or stress_level > 5:
                flash("Stress level must be between 1 and 5.", "error")
            else:
                if sleep_hours is not None:
                    sleep_hours = float(sleep_hours)
                models.add_wellbeing_survey(
                    student_id, week_number, stress_level, sleep_hours, mood
                )
                flash("Wellbeing entry added.", "success")

        surveys = models.get_surveys_for_student(student_id)
        return render_template(
            "student_wellbeing.html",
            student=dict(student),
            surveys=surveys,
        )

    @app.route("/students/<int:student_id>/attendance", methods=["GET", "POST"])
    @login_required
    def student_attendance(student_id):
        student = models.get_student(student_id)
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            date = request.form.get("date")
            attended = int(request.form.get("attended", 0))
            
            models.add_attendance_record(student_id, date, attended)
            flash("Attendance record added.", "success")

        attendance = models.get_attendance_for_student(student_id)
        return render_template(
            "student_attendance.html",
            student=dict(student),
            attendance=attendance,
        )

    @app.route("/attendance/<int:attendance_id>/delete", methods=["POST"])
    @login_required
    def delete_attendance(attendance_id):
        models.delete_attendance_record(attendance_id)
        flash("Attendance record deleted.", "success")
        return redirect(request.referrer or url_for("students_list"))

    @app.route("/students/<int:student_id>/submissions", methods=["GET", "POST"])
    @login_required
    def student_submissions(student_id):
        student = models.get_student(student_id)
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))

        if request.method == "POST":
            coursework_name = request.form.get("coursework_name", "").strip()
            deadline = request.form.get("deadline")
            submitted_date = request.form.get("submitted_date") or None
            on_time = int(request.form.get("on_time", 0))
            
            if coursework_name and deadline:
                models.add_submission_record(
                    student_id, coursework_name, deadline, submitted_date, on_time
                )
                flash("Submission record added.", "success")

        submissions = models.get_submissions_for_student(student_id)
        return render_template(
            "student_submissions.html",
            student=dict(student),
            submissions=submissions,
        )

    @app.route("/submissions/<int:submission_id>/delete", methods=["POST"])
    @login_required
    def delete_submission(submission_id):
        models.delete_submission_record(submission_id)
        flash("Submission record deleted.", "success")
        return redirect(request.referrer or url_for("students_list"))

    @app.route("/wellbeing/<int:survey_id>/delete", methods=["POST"])
    @login_required
    def delete_wellbeing(survey_id):
        models.delete_wellbeing_survey(survey_id)
        flash("Wellbeing survey deleted.", "success")
        return redirect(request.referrer or url_for("students_list"))

    @app.route("/courses")
    @login_required
    def courses_list():
        courses = models.list_courses()
        return render_template("courses.html", courses=courses)

    @app.route("/courses/add", methods=["GET", "POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def add_course():
        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            department = request.form.get("department", "").strip() or None
            
            if not course_name:
                flash("Course name is required.", "error")
            else:
                models.create_course(course_name, department)
                flash("Course created successfully.", "success")
                return redirect(url_for("courses_list"))

        return render_template("course_form.html", mode="add", course=None)

    @app.route("/send-surveys", methods=["GET", "POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_WELLBEING_OFFICER)
    def send_surveys():
        base_url = request.url_root.rstrip('/')
        results = generate_bulk_survey_links(base_url)
        
        return render_template('survey_links.html', 
                             links=results['links'], 
                             total=results['total'])

    @app.route("/analytics")
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER)
    def analytics_view():
        role = session.get('role')
        permissions = get_user_permissions(role)
        
        attendance = analytics.get_average_attendance_per_student()
        high_stress = analytics.get_high_stress_students()
        weekly_stress = analytics.get_weekly_stress_average()
        submissions = analytics.get_submission_statistics()
        
        if not permissions['view_student_identity']:
            for student in high_stress:
                student['name'] = f"Student #{student.get('student_id', '?')}"
        
        return render_template(
            "analytics.html",
            attendance=attendance,
            high_stress=high_stress,
            weekly_stress=weekly_stress,
            submissions=submissions,
            permissions=permissions,
        )
    
    @app.route("/reports/individual/<int:student_id>")
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def individual_report(student_id):
        student = models.get_student(student_id)
        if not student:
            flash("Student not found.", "error")
            return redirect(url_for("students_list"))
        
        # Gather all student data
        attendance = models.get_attendance_for_student(student_id)
        submissions = models.get_submissions_for_student(student_id)
        surveys = models.get_surveys_for_student(student_id)
        
        attendance_rate = 0
        if attendance:
            total_attended = sum(1 for a in attendance if a['attended'] == 1)
            attendance_rate = (total_attended / len(attendance) * 100) if attendance else 0
        
        submission_rate = 0
        if submissions:
            on_time = sum(1 for s in submissions if s['on_time'] == 1)
            submission_rate = (on_time / len(submissions) * 100) if submissions else 0
        
        avg_stress = 0
        if surveys:
            avg_stress = sum(s['stress_level'] for s in surveys) / len(surveys)
        
        return render_template(
            "individual_report.html",
            student=dict(student),
            attendance=attendance,
            attendance_rate=attendance_rate,
            submissions=submissions,
            submission_rate=submission_rate,
            surveys=surveys,
            avg_stress=avg_stress
        )
    
    @app.route("/courses/edit/<int:course_id>", methods=["GET", "POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def edit_course(course_id):
        course = models.get_course(course_id)
        if not course:
            flash("Course not found.", "error")
            return redirect(url_for("courses_list"))
        
        if request.method == "POST":
            course_name = request.form.get("course_name", "").strip()
            department = request.form.get("department", "").strip() or None
            
            if not course_name:
                flash("Course name is required.", "error")
            else:
                models.update_course(course_id, course_name, department)
                flash("Course updated successfully.", "success")
                return redirect(url_for("courses_list"))
        
        return render_template("course_form.html", mode="edit", course=dict(course))
    
    @app.route("/courses/delete/<int:course_id>", methods=["POST"])
    @login_required
    @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    def delete_course(course_id):
        models.delete_course(course_id)
        flash("Course deleted successfully.", "success")
        return redirect(url_for("courses_list"))

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host='127.0.0.1', port=5000)
