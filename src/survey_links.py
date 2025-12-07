try:
    from .database import get_connection
    from .auth import generate_survey_token
except ImportError:
    from database import get_connection
    from auth import generate_survey_token


def create_survey_token(student_id: int, expires_days: int = 7) -> str:
    token = generate_survey_token()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO survey_tokens (student_id, token, created_at)
        VALUES (?, ?, datetime('now'))
    """, (student_id, token))
    
    conn.commit()
    conn.close()
    
    return token


def generate_survey_link(student_id: int, base_url: str) -> str:
    token = create_survey_token(student_id)
    survey_url = f"{base_url}/survey/{token}"
    return survey_url


def generate_bulk_survey_links(base_url: str) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT s.student_id, s.student_number, s.first_name, s.last_name, s.email
        FROM students s
        WHERE s.email IS NOT NULL AND s.email != ''
        ORDER BY s.last_name, s.first_name
    """)
    
    students = cursor.fetchall()
    conn.close()
    
    results = {
        'links': [],
        'total': len(students)
    }
    
    print(f"\nGenerating survey links for {results['total']} students...\n")
    print("=" * 80)
    
    for student in students:
        link = generate_survey_link(student['student_id'], base_url)
        
        student_info = {
            'student_id': student['student_id'],
            'student_number': student['student_number'],
            'name': f"{student['first_name']} {student['last_name']}",
            'email': student['email'],
            'link': link
        }
        
        results['links'].append(student_info)
        
        print(f"{student['student_number']} | {student_info['name']:<25} | {student['email']}")
        print(f"Link: {link}")
        print("-" * 80)
    
    print(f"\nGenerated {results['total']} survey links\n")
    
    return results


def validate_survey_token(token: str) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT student_id, used
        FROM survey_tokens
        WHERE token = ?
        AND datetime(created_at, '+7 days') > datetime('now')
    """, (token,))
    
    result = cursor.fetchone()
    conn.close()
    
    if result and not result['used']:
        return result['student_id']
    return None


def mark_token_used(token: str):
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE survey_tokens
        SET used = 1
        WHERE token = ?
    """, (token,))
    
    conn.commit()
    conn.close()
