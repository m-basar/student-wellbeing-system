import datetime

class Course:
    """
    Represents a course/module offered by the university.

    Attributes:
    course_id: unique identifier for the course (primary_key).
    name: course name/title.
    department: owning department or school name.
    """

    def __init__(self, name, department=None, course_id=None):
        self._course_id = course_id
        self._name = name
        self._department = department

    @property
    def name(self):
        return self._name

    @property
    def department(self):
        return self._department

    @property
    def course_id(self):
        return self._course_id


class Student:
    """
    Represents a student in the system.

    Attributes:
    student_id: unique student identifier.
    first_name: student's_first_name.
    last_name: student's_last_name.
    email: student's email_address (optional).
    year: academic year or level (optional).
    """

    def __init__(self, student_id, first_name, last_name, email=None, year=None):
        self._student_id = student_id
        self._first_name = first_name
        self._last_name = last_name
        self._email = email
        self._year = year

    @property
    def student_id(self):
        return self._student_id

    @property
    def first_name(self):
        return self._first_name

    @property
    def last_name(self):
        return self._last_name

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        # Must be a string and contain '@'
        if not isinstance(value, str):
            raise TypeError("email must be a string.")
        if "@" not in value:
            raise ValueError("email must contain an '@' symbol.")
        self._email = value

    @property
    def year(self):
        return self._year

    @year.setter
    def year(self, value):
        # Must be an integer
        if not isinstance(value, int):
            raise TypeError("year must be an integer.")
        self._year = value


class Enrollemnt:
    """
    Represents the link between a student and a course.

    Attributes:
    student_id: identifier of the enrolled student.
    course_id: identifier of the course.
    """

    def __init__(self, student_id, course_id):
        self._student_id = student_id
        self._course_id = course_id

    @property
    def student_id(self):
        return self._student_id

    @property
    def course_id(self):
        return self._course_id


class User:
    """
    Represents an authenticated system user.
    """

    def __init__(
        self,
        user_name,
        password,
        role,
        student_id,
        email=None,
        is_active=None,
        time_created=None,
        user_id=None
    ):
        self._user_id = user_id
        self._user_name = user_name
        self._password_hash = str(hash(password))
        self._role = role
        self._email = email
        self._student_id = student_id
        self._is_active = is_active

        if time_created is None:
            self.time_created = datetime.datetime.now()
        else:
            self.time_created = time_created

    def insert_into_sql(self):
        return (
            self._user_id,
            self._user_name,
            self._password_hash,
            self._role,
            self._email,
            self._student_id,
            self._is_active,
            self.time_created
        )


class AuditLog:
    """
    Represents a single audit trail entry for system actions.
    """

    def __init__(self, user_id, action, table_name=None, record_id=None,
                 ip_address=None, time_created=None, log_id=None):

        self._log_id = log_id
        self._user_id = user_id
        self._action = action
        self._table_name = table_name
        self._record_id = record_id
        self._ip_address = ip_address

        if time_created is None:
            self._time_created = datetime.datetime.now()
        else:
            self._time_created = time_created

    def insert_into_sql(self):
        return (
            self._log_id,
            self._user_id,
            self._action,
            self._table_name,
            self._record_id,
            self._ip_address,
            self._time_created
        )


class Assignment:
    """
    Represents an assignment belonging to a course.

    Attributes:
    assignment_id: Identifier of the assignment
    course_id: Indicates the course for the assignment
    title: Name/titile of the assignment
    week: week number of the assignment
    """

    def __init__(self, course_id, title, week, assignment_id=None):
        self._assignment_id = assignment_id
        self._course_id = course_id
        self._title = title
        self._week = week

    @property
    def assignment_id(self):
        return self._assignment_id

    @property
    def course_id(self):
        return self._course_id

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        # Must be a string
        if not isinstance(value, str):
            raise TypeError("title must be a string.")
        self._title = value

    @property
    def week(self):
        return self._week


class Session:
    """
    Represents a teaching session for a specific course week.

    Attributes:
    session_id: unique identifier for the session.
    course_id: identifier of the course.
    week: week number of the session.
    label: session label or name (optional).
    """

    def __init__(self, course_id, week, label=None, session_id=None):
        self._session_id = session_id
        self._course_id = course_id
        self._label = label
        self._week = week

    # Properties 
    @property
    def session_id(self):
        return self._session_id

    @property
    def course_id(self):
        return self._course_id

    @property
    def label(self):
        return self._label

    @label.setter
    def label(self, value):
        # Must be None or a string
        if value is not None and not isinstance(value, str):
            raise TypeError("label must be a string or None.")
        self._label = value

    @property
    def week(self):
        return self._week

    @week.setter
    def week(self, value):
        # Must be an integer
        if not isinstance(value, int):
            raise TypeError("week must be an integer.")
        self._week = value


class Submission:
    """
    Records whether a student submitted an assignment and the mark received.

    Attributes:
    assignment_id: identifier of the assignment.
    student_id: identifier of the student.
    submitted: indicates if the assignment was submitted.
    mark: awarded mark for the submission (optional).
    """

    def __init__(self, student_id, submitted, mark=None, assignment_id=None):
        self._assignment_id = assignment_id
        self._student_id = student_id
        self._submitted = submitted
        self._mark = mark

    # Properties 
    @property
    def assignment_id(self):
        return self._assignment_id

    @property
    def student_id(self):
        return self._student_id

    @property
    def submitted(self):
        return self._submitted

    @submitted.setter
    def submitted(self, value):
        # Must be a boolean
        if not isinstance(value, bool):
            raise TypeError("submitted must be a boolean.")
        self._submitted = value

    @property
    def mark(self):
        return self._mark

    @mark.setter
    def mark(self, value):
        # Must be None or a number (int/float)
        if value is not None and not isinstance(value, (int, float)):
            raise TypeError("mark must be an int, float, or None.")
        self._mark = value


class Attendance:
    """
    Captures a student's presence for a specific session.

    Attributes:
    session_id: identifier of the session.
    student_id: identifier of the student.
    present: indicates if the student attended.
    """

    def __init__(self, session_id, student_id, present):
        self._session_id = session_id
        self._student_id = student_id
        self._present = present

    # Properties 
    @property
    def session_id(self):
        return self._session_id

    @property
    def student_id(self):
        return self._student_id

    @property
    def present(self):
        return self._present

    @present.setter
    def present(self, value):
        # Must be a boolean
        if not isinstance(value, bool):
            raise TypeError("present must be a boolean.")
        self._present = value


class Wellbeing:
    """
    Stores weekly wellbeing survey responses for a student.

    Attributes:
    student_id: identifier of the student who has taken the survey.
    week: indicates the week number the survey is taken place.
    stress_level: indicates the stress level for this student this week.
    sleep_hours: indicates the average sleep hours for this student this week.
    mood: describes the mood of this student this week (text, optional).
    """

    def __init__(self, student_id, week, stress_level, sleep_hours, mood=None):
        self._student_id = student_id
        self._week = week
        self._stress_level = stress_level
        self._sleep_hours = sleep_hours
        self._mood = mood

    # Properties 
    @property
    def student_id(self):
        return self._student_id

    @property
    def week(self):
        return self._week

    @property
    def stress_level(self):
        return self._stress_level

    @property
    def sleep_hours(self):
        return self._sleep_hours

    @property
    def mood(self):
        return self._mood


class SurveyToken:
    """
    Represents a one-time token for accessing a wellbeing survey.
    """

    def __init__(self, student_id, token, time_created=None, is_used=None, token_id=None):
        self._token_id = token_id
        self._student_id = student_id
        self._token = token

        if time_created is None:
            self._time_created = datetime.datetime.now()
        else:
            self._time_created = time_created

        # 0 (unused) by default if not provided
        if is_used is None:
            self._is_used = 0
        else:
            self._is_used = is_used

    def insert_into_sql(self):
        return (
            self._token_id,
            self._student_id,
            self._token,
            self._time_created,
            self._is_used
        )
