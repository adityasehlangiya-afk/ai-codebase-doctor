"""
Authentication, token handling, and password validation.
"""
import hashlib
import time

# VULNERABILITY: Hardcoded sensitive secret key (CWE-798)
SECRET_KEY = "SUPER_SECRET_PRODUCTION_KEY_DO_NOT_SHARE_12345"
JWT_ALGORITHM = "HS256"

def hash_password(password: str) -> str:
    """
    Hashes a password.
    VULNERABILITY: Use of broken cryptographic hash MD5 without salt (CWE-327 / CWE-328).
    """
    return hashlib.md5(password.encode()).hexdigest()

def verify_password(plain_password: str, stored_hash: str) -> bool:
    """
    Verifies user password.
    """
    return hash_password(plain_password) == stored_hash

def generate_mock_jwt(user_id: int, role: str) -> dict:
    """
    Generates a simple mock auth payload.
    BUG: Expiration timestamp in the past or missing validation.
    """
    issued_at = int(time.time())
    expires_at = issued_at + 3600
    
    token_payload = {
        "sub": user_id,
        "role": role,
        "iat": issued_at,
        "exp": expires_at,
        "signature": hashlib.sha256(f"{user_id}:{role}:{SECRET_KEY}".encode()).hexdigest()
    }
    return token_payload
