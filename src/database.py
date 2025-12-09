# database.py
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "database.db"


def get_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """
    Create and return a SQLite connection with foreign key support.
    """
    path = Path(db_path)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """
    Initialise all required tables with the agreed schema.
    """
    cursor = conn.cursor()

    # Students
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            student_id    TEXT PRIMARY KEY,
            email         TEXT,
            first_name    TEXT NOT NULL,
            last_name     TEXT NOT NULL,
            year_of_study INTEGER
        );
    """)

    # User
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('course_leader', 'wellbeing_officer')),
            email TEXT
        );
    """)
    
    #Audit log
    # cursor.execute("""
    #     CREATE TABLE IF NOT EXISTS audit_log (
    #         log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    #         user_id INTEGER,
    #         action TEXT NOT NULL,
    #         table_name TEXT,
    #         record_id INTEGER,
    #         timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    #         ip_address TEXT,
    #         FOREIGN KEY (user_id) REFERENCES users(user_id)
    #     );
    # """)

    # Courses
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT NOT NULL,
            department   TEXT
        );
    """)

    # Enrolments
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS enrollments (
            student_id TEXT NOT NULL,
            course_id  INTEGER NOT NULL,
            PRIMARY KEY (student_id, course_id),
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
        );
    """)

    # Sessions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id  INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id   INTEGER NOT NULL,
            week        INTEGER NOT NULL CHECK(week > 0),
            label       TEXT,
            FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
        );
    """)

    # Attendance
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            student_id  TEXT    NOT NULL,
            session_id  INTEGER NOT NULL,
            present     INTEGER NOT NULL CHECK(present IN (0,1)),
            PRIMARY KEY (student_id, session_id),
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id) ON DELETE CASCADE
        );
    """)

    # Assignments
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id     INTEGER NOT NULL,
            week          INTEGER NOT NULL CHECK(week > 0),
            title         TEXT NOT NULL,
            FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
        );
    """)

    # Submissions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS submissions (
            student_id    TEXT    NOT NULL,
            assignment_id INTEGER NOT NULL,
            submitted     INTEGER NOT NULL CHECK(submitted IN (0,1)),
            mark          REAL CHECK(mark >= 0 AND mark <= 100),
            PRIMARY KEY (student_id, assignment_id),
            FOREIGN KEY (student_id)    REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (assignment_id) REFERENCES assignments(assignment_id) ON DELETE CASCADE
        );
    """)

    # Wellbeing
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wellbeing (
            student_id   TEXT    NOT NULL,
            mood         TEXT,
            week         INTEGER NOT NULL CHECK(week > 0),
            stress_level INTEGER NOT NULL CHECK(stress_level BETWEEN 1 AND 5),
            sleep_hours  REAL NOT NULL CHECK(sleep_hours >= 0 AND sleep_hours <= 24),
            PRIMARY KEY (student_id, week),
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        );
    """)

    # Survey token 
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS survey_tokens (
            token_id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            used INTEGER DEFAULT 0,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
        );
    """)

    # ========= 默认用户（各 role 一个，可直接登录）=========
    try:
        from .auth import hash_password, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER
    except ImportError:
        from src.auth import hash_password, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER

    default_users = [
        {
            "username": "leader",
            "plain_password": "leader123",
            "role": ROLE_COURSE_LEADER,
            "email": "leader@example.com",
        },
        {
            "username": "wellbeing",
            "plain_password": "wellbeing123",
            "role": ROLE_WELLBEING_OFFICER,
            "email": "wellbeing@example.com",
        }
    ]

    for u in default_users:
        cursor.execute(
            """
            INSERT OR IGNORE INTO users (username, password_hash, role, email)
            VALUES (?, ?, ?, ?)
            """,
            (
                u["username"],
                hash_password(u["plain_password"]),
                u["role"],
                u["email"],
            )
        )

    conn.commit()
