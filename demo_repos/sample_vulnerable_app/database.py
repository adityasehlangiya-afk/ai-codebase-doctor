"""
Database adapter and query executions.
"""
import sqlite3

DATABASE_PATH = "users.db"

def get_db_connection():
    return sqlite3.connect(DATABASE_PATH)

def get_user_by_username(username: str):
    """
    Fetch user details by username.
    VULNERABILITY: SQL Injection (CWE-89 / OWASP A03)
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Insecure string formatting allows SQL Injection
    query = f"SELECT id, username, email, role FROM users WHERE username = '{username}'"
    cursor.execute(query)
    user = cursor.fetchone()
    
    # Bug: Connection leak (cursor and conn not closed properly in finally block)
    return user

def add_audit_log(username: str, action: str):
    """
    Insert action into audit log.
    VULNERABILITY: Raw concatenation without parameterized queries.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    query = f"INSERT INTO audit_logs (username, action) VALUES ('{username}', '{action}')"
    cursor.execute(query)
    conn.commit()
    conn.close()

def search_users(search_term: str):
    """
    Search users by name prefix.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    # Unparameterized query
    query = f"SELECT * FROM users WHERE username LIKE '%{search_term}%'"
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return rows
