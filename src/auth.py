import hashlib
import secrets
from functools import wraps
from flask import session, redirect, url_for, flash
from .database import get_connection

ROLE_ADMIN = 'admin'
ROLE_COURSE_LEADER = 'course_leader'
ROLE_WELLBEING_OFFICER = 'wellbeing_officer'
ROLE_STUDENT = 'student'


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


def generate_survey_token() -> str:
    return secrets.token_urlsafe(32)


def create_user(username: str, password: str, role: str, email: str = None, 
                student_id: int = None) -> bool:
    try:
        conn = get_connection()
        cur = conn.cursor()
        
        hashed_password = hash_password(password)
        
        cur.execute("""
            INSERT INTO users (username, password_hash, role, email, student_id)
            VALUES (?, ?, ?, ?, ?)
        """, (username, hashed_password, role, email, student_id))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error creating user: {e}")
        return False


def authenticate_user(username: str, password: str) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("""
        SELECT user_id, username, password_hash, role, email, student_id, is_active
        FROM users
        WHERE username = ?
    """, (username,))
    
    user = cur.fetchone()
    conn.close()
    
    if user and user['is_active'] and verify_password(password, user['password_hash']):
        return dict(user)
    return None


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page', 'error')
                return redirect(url_for('login'))
            
            if session.get('role') not in roles:
                flash('You do not have permission to access this page', 'error')
                return redirect(url_for('index'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def can_view_student_identity(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER]


def can_view_all_data(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER]


def can_modify_data(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER]


def get_user_permissions(user_role: str) -> dict:
    permissions = {
        'view_student_identity': can_view_student_identity(user_role),
        'view_all_data': can_view_all_data(user_role),
        'modify_data': can_modify_data(user_role),
        'can_modify_students': can_modify_data(user_role),
        'view_analytics': user_role != ROLE_STUDENT,
        'can_send_surveys': user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER],
        'view_individual_reports': user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER],
        'view_group_reports': user_role != ROLE_STUDENT,
    }
    return permissions
