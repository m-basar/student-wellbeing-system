import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "wellbeing.db"


def get_connection(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'course_leader', 'wellbeing_officer', 'student')),
    email TEXT,
    student_id INTEGER,
    is_active INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS survey_tokens (
    token_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    token TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    used INTEGER DEFAULT 0,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS courses (
    course_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    course_name TEXT NOT NULL,
    department  TEXT
);

CREATE TABLE IF NOT EXISTS students (
    student_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    student_number TEXT UNIQUE NOT NULL,
    first_name    TEXT NOT NULL,
    last_name     TEXT NOT NULL,
    email         TEXT,
    course_id     INTEGER,
    year_of_study INTEGER,
    FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attendance_records (
    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id    INTEGER NOT NULL,
    date          TEXT NOT NULL,
    attended      INTEGER NOT NULL CHECK (attended IN (0,1)),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS submission_records (
    submission_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      INTEGER NOT NULL,
    coursework_name TEXT NOT NULL,
    deadline        TEXT NOT NULL,
    submitted_date  TEXT,
    on_time         INTEGER CHECK (on_time IN (0,1)),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wellbeing_surveys (
    survey_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id   INTEGER NOT NULL,
    week_number  INTEGER NOT NULL,
    stress_level INTEGER NOT NULL CHECK (stress_level BETWEEN 1 AND 5),
    sleep_hours  REAL,
    mood         TEXT,
    submitted_via TEXT DEFAULT 'manual' CHECK(submitted_via IN ('manual', 'email_link', 'anonymous')),
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS audit_log (
    log_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    table_name TEXT,
    record_id INTEGER,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);
"""


def init_db(db_path: str | Path = DB_PATH) -> None:
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
        
        # Create default admin user if none exists
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) as count FROM users WHERE role = 'admin'")
        result = cur.fetchone()
        if result['count'] == 0:
            from .auth import hash_password
            cur.execute("""
                INSERT INTO users (username, password_hash, role, email)
                VALUES (?, ?, ?, ?)
            """, ('admin', hash_password('admin123'), 'admin', 'admin@university.edu'))
            conn.commit()
        
        cur.execute("SELECT COUNT(*) as count FROM users")
        result = cur.fetchone()
        if result['count'] == 1:
            from .auth import hash_password
            cur.execute("""
                INSERT INTO users (username, password_hash, role, email)
                VALUES 
                ('leader', ?, 'course_leader', 'leader@university.edu'),
                ('officer', ?, 'wellbeing_officer', 'officer@university.edu')
            """, (hash_password('leader123'), hash_password('officer123')))
            conn.commit()
        
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialised at: {DB_PATH}")
