"""
Security, Bug, and Code Quality Rule Definitions.
"""
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel

class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"

class Category(str, Enum):
    SECURITY = "SECURITY"
    BUG = "BUG"
    CODE_QUALITY = "CODE_QUALITY"

class Rule(BaseModel):
    rule_id: str
    name: str
    category: Category
    severity: Severity
    cwe_id: Optional[str] = None
    owasp_category: Optional[str] = None
    description: str
    recommendation: str

class Issue(BaseModel):
    issue_id: str
    rule_id: str
    title: str
    category: Category
    severity: Severity
    cwe_id: Optional[str] = None
    file_path: str
    line_number: int
    end_line_number: Optional[int] = None
    code_snippet: str
    description: str
    recommendation: str
    suggested_fix: Optional[str] = None
    diff_patch: Optional[str] = None

# Catalog of built-in detection rules
BUILTIN_RULES = [
    Rule(
        rule_id="SEC001",
        name="SQL Injection Risk",
        category=Category.SECURITY,
        severity=Severity.CRITICAL,
        cwe_id="CWE-89",
        owasp_category="A03:2021-Injection",
        description="Dynamic SQL query constructed using unsanitized string formatting or string concatenation.",
        recommendation="Replace dynamic SQL string interpolation with parameterized queries (e.g., cursor.execute('SELECT ... WHERE col = ?', (val,)))"
    ),
    Rule(
        rule_id="SEC002",
        name="Hardcoded Cryptographic Secret / API Key",
        category=Category.SECURITY,
        severity=Severity.CRITICAL,
        cwe_id="CWE-798",
        owasp_category="A07:2021-Identification and Authentication Failures",
        description="Sensitive secret key, token, or password found hardcoded in source code.",
        recommendation="Store sensitive credentials in secure environment variables or a secrets manager (e.g., os.getenv('SECRET_KEY'))."
    ),
    Rule(
        rule_id="SEC003",
        name="Weak Cryptographic Hash Function (MD5/SHA1)",
        category=Category.SECURITY,
        severity=Severity.HIGH,
        cwe_id="CWE-327",
        owasp_category="A02:2021-Cryptographic Failures",
        description="Use of obsolete or collision-vulnerable hash algorithms (MD5/SHA1) for sensitive data or passwords.",
        recommendation="Use modern key-derivation and salted hashing functions such as Argon2, bcrypt, or hashlib.pbkdf2_hmac."
    ),
    Rule(
        rule_id="SEC004",
        name="Command Injection Vulnerability",
        category=Category.SECURITY,
        severity=Severity.CRITICAL,
        cwe_id="CWE-78",
        owasp_category="A03:2021-Injection",
        description="Shell execution command constructed with raw string formatting and shell=True.",
        recommendation="Pass command arguments as an array of arguments with shell=False, or sanitize all inputs using shlex.quote."
    ),
    Rule(
        rule_id="SEC005",
        name="Path Traversal Risk",
        category=Category.SECURITY,
        severity=Severity.HIGH,
        cwe_id="CWE-22",
        owasp_category="A01:2021-Broken Access Control",
        description="Unsanitized file path construction allows directory traversal (e.g., ../).",
        recommendation="Validate user-supplied filenames using os.path.basename and verify the canonical path via os.path.commonpath."
    ),
    Rule(
        rule_id="BUG001",
        name="Potential ZeroDivisionError / Unbounded Arithmetic",
        category=Category.BUG,
        severity=Severity.HIGH,
        cwe_id="CWE-369",
        description="Division operation performed on variable without checking if denominator is zero.",
        recommendation="Include defensive guard check (e.g., if denominator <= 0: raise ValueError(...)) prior to division."
    ),
    Rule(
        rule_id="BUG002",
        name="Resource / Connection Leak",
        category=Category.BUG,
        severity=Severity.MEDIUM,
        cwe_id="CWE-772",
        description="Database connection or cursor opened without ensuring closing in a try...finally or context manager (with).",
        recommendation="Use Python context managers ('with sqlite3.connect(...) as conn:') or try/finally blocks."
    ),
    Rule(
        rule_id="QUAL001",
        name="High Cyclomatic Complexity / Deep Branching",
        category=Category.CODE_QUALITY,
        severity=Severity.LOW,
        cwe_id="CWE-1075",
        description="Function contains high branching complexity making testing and refactoring difficult.",
        recommendation="Refactor nested conditionals into guard clauses or smaller helper functions."
    ),
    Rule(
        rule_id="QUAL002",
        name="Missing Docstring or Type Annotations",
        category=Category.CODE_QUALITY,
        severity=Severity.INFO,
        cwe_id="CWE-1078",
        description="Public function is missing docstrings or PEP 484 type annotations.",
        recommendation="Add descriptive docstrings and type hints to improve maintainability and developer ergonomics."
    )
]
