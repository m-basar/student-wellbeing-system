import hashlib
import secrets
from functools import wraps
from flask import session, redirect, url_for, flash
try:
    from .database import get_connection
except ImportError:
    from database import get_connection

# 角色常量
# 注意：当前 users 表的 CHECK 只允许 'course_leader' 和 'wellbeing_officer'
# （见 database.py）。如果 create_user 传 admin/student 会插入失败。
ROLE_ADMIN = "admin"
ROLE_COURSE_LEADER = "course_leader"
ROLE_WELLBEING_OFFICER = "wellbeing_officer"
ROLE_STUDENT = "student"


def hash_password(password: str) -> str:
    """使用 sha256 计算密码哈希。"""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    """校验明文密码是否匹配哈希。"""
    return hash_password(password) == hashed


def generate_survey_token() -> str:
    return secrets.token_urlsafe(32)


def create_user(
    username: str,
    password: str,
    role: str,
    email: str | None = None,
) -> bool:
    """
    在 users 表中创建一个用户。

    匹配当前 DB 结构：
        users (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('course_leader', 'wellbeing_officer')),
            email TEXT
        )
    """
    conn = None
    try:
        conn = get_connection()
        cur = conn.cursor()

        hashed_password = hash_password(password)

        cur.execute(
            """
            INSERT INTO users (username, password_hash, role, email)
            VALUES (?, ?, ?, ?)
            """,
            (username, hashed_password, role, email),
        )

        conn.commit()
        return True
    except Exception as e:
        print(f"Error creating user: {e}")
        if conn is not None:
            conn.rollback()
        return False
    finally:
        if conn is not None:
            conn.close()


def authenticate_user(username: str, password: str) -> dict | None:
    """
    认证用户：
    - 从 users 表根据 username 取出记录
    - 校验密码
    - 成功则返回 dict：{"username", "role", "email", "password_hash"}
      （app.py 只用 username/role）
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT username, password_hash, role, email
            FROM users
            WHERE username = ?
            """,
            (username,),
        )
        user = cur.fetchone()
    finally:
        conn.close()

    if not user:
        return None

    if verify_password(password, user["password_hash"]):
        return {
            "username": user["username"],
            "role": user["role"],
            "email": user["email"],
            "password_hash": user["password_hash"],
        }

    return None


def login_required(f):
    """
    要求已登录：
    - 检查 session["username"] 是否存在
    - 未登录则跳转到 login
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "username" not in session:
            flash("Please log in to access this page", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    return decorated_function


def role_required(*roles):
    """
    要求当前登录用户的角色在给定 roles 列表中。
    用法：
        @role_required(ROLE_ADMIN, ROLE_COURSE_LEADER)
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if "username" not in session:
                flash("Please log in to access this page", "error")
                return redirect(url_for("login"))

            if session.get("role") not in roles:
                flash("You do not have permission to access this page", "error")
                return redirect(url_for("index"))

            return f(*args, **kwargs)

        return decorated_function

    return decorator


def can_view_student_identity(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER]


def can_view_all_data(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER]


def can_modify_data(user_role: str) -> bool:
    return user_role in [ROLE_ADMIN, ROLE_COURSE_LEADER]


def get_user_permissions(user_role: str | None) -> dict:
    """
    根据角色返回一组权限标志，供模板使用。
    如果 user_role 是 None（未登录），默认全部 False。
    """
    if not user_role:
        user_role = ""

    return {
        "view_student_identity": can_view_student_identity(user_role),
        "view_all_data": can_view_all_data(user_role),
        "modify_data": can_modify_data(user_role),
        "can_modify_students": can_modify_data(user_role),
        "view_analytics": user_role != ROLE_STUDENT and bool(user_role),
        "can_send_surveys": user_role in [
            ROLE_ADMIN, ROLE_COURSE_LEADER, ROLE_WELLBEING_OFFICER
        ],
        "view_individual_reports": user_role in [
            ROLE_ADMIN, ROLE_COURSE_LEADER
        ],
        "view_group_reports": user_role != ROLE_STUDENT and bool(user_role),
    }
