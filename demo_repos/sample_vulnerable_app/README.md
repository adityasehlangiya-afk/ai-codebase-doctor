# Demo Vulnerable Microservice (Target for AI Codebase Doctor)

This sample repository models a real-world Python microservice containing common security vulnerabilities, business logic bugs, and missing unit tests.

### Planted Flaws for Live Evaluation:
1. **SQL Injection (`database.py`)**: CWE-89 raw string formatting in SQL queries (`get_user_by_username`, `add_audit_log`, `search_users`).
2. **Hardcoded Secrets (`auth.py`)**: CWE-798 hardcoded `SECRET_KEY`.
3. **Insecure Cryptography (`auth.py`)**: CWE-327 / CWE-328 unsalted MD5 hashing.
4. **Command Injection (`app.py`)**: CWE-78 unescaped `subprocess.check_output(..., shell=True)`.
5. **Path Traversal (`app.py`)**: CWE-22 unsanitized `os.path.join` with user input.
6. **Unhandled Edge Case / Zero Division (`app.py`)**: Zero division in `calculate_discount_tier` when `purchase_count == 0`.
7. **Resource Leaks (`database.py`)**: Database connection cursor left unclosed in exception paths.
