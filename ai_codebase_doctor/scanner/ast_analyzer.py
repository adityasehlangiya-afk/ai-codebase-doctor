"""
AST-based and Pattern-based Static Code Analyzer.
"""
import ast
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

from ai_codebase_doctor.scanner.rules import Issue, Severity, Category, BUILTIN_RULES
from ai_codebase_doctor.config import SUPPORTED_EXTENSIONS, IGNORED_DIRS

class ASTCodeAnalyzer:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.issues: List[Issue] = []

    def scan_repository(self) -> List[Issue]:
        """Walks the repository and scans all supported source files."""
        self.issues.clear()
        
        if not self.repo_path.exists():
            return []

        for file_path in self.repo_path.rglob("*"):
            if file_path.is_file() and file_path.suffix in SUPPORTED_EXTENSIONS:
                # Check if file is in an ignored directory
                if any(part in IGNORED_DIRS for part in file_path.parts):
                    continue
                self._scan_file(file_path)

        return self.issues

    def _scan_file(self, file_path: Path):
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            lines = content.splitlines()
        except Exception:
            return

        relative_path = str(file_path.relative_to(self.repo_path))

        # 1. Regex / Pattern-based Scanning (Works on Python, JS, TS, etc.)
        self._pattern_scan(content, lines, relative_path)

        # 2. Python AST Semantic Analysis
        if file_path.suffix == ".py":
            try:
                tree = ast.parse(content, filename=str(file_path))
                self._ast_scan(tree, lines, relative_path)
            except SyntaxError:
                pass

    def _pattern_scan(self, content: str, lines: List[str], file_path: str):
        """Scans for vulnerabilities and security patterns using precise regexes."""
        # Check Hardcoded Secrets
        secret_patterns = [
            (r'(?i)(SECRET_KEY|API_KEY|AUTH_TOKEN|JWT_SECRET|PASSWORD)\s*=\s*["\']([^"\']{8,})["\']', "SEC002")
        ]
        for pattern, rule_id in secret_patterns:
            for match in re.finditer(pattern, content):
                val = match.group(2)
                # Ignore placeholders like "your-key-here" or env lookups
                if "os.getenv" in match.group(0) or "env" in val.lower():
                    continue
                line_no = content[:match.start()].count("\n") + 1
                snippet = lines[line_no - 1] if line_no <= len(lines) else match.group(0)
                
                # Check if already added
                if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                    self.issues.append(Issue(
                        issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                        rule_id=rule_id,
                        title="Hardcoded Cryptographic Secret / Key Detected",
                        category=Category.SECURITY,
                        severity=Severity.CRITICAL,
                        cwe_id="CWE-798",
                        file_path=file_path,
                        line_number=line_no,
                        code_snippet=snippet.strip(),
                        description="A raw sensitive key or credential is hardcoded directly into source code, exposing it to repository leaks.",
                        recommendation="Load the credential via environment variables: os.getenv('SECRET_KEY', 'default_dev_key')",
                        suggested_fix=f"# Fix: Load from environment variable\nimport os\n{match.group(1)} = os.getenv('{match.group(1)}', 'dev_default_key')"
                    ))

        # Check MD5 / SHA1 weak crypto
        md5_pattern = r'hashlib\.(md5|sha1)\('
        for match in re.finditer(md5_pattern, content):
            line_no = content[:match.start()].count("\n") + 1
            snippet = lines[line_no - 1] if line_no <= len(lines) else match.group(0)
            if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                self.issues.append(Issue(
                    issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                    rule_id="SEC003",
                    title=f"Weak Cryptographic Hash ({match.group(1).upper()})",
                    category=Category.SECURITY,
                    severity=Severity.HIGH,
                    cwe_id="CWE-327",
                    file_path=file_path,
                    line_number=line_no,
                    code_snippet=snippet.strip(),
                    description=f"The hash algorithm {match.group(1).upper()} is mathematically broken and prone to collision attacks.",
                    recommendation="Use modern salted cryptographic hashing like hashlib.sha256 or bcrypt.",
                    suggested_fix=snippet.replace(f"hashlib.{match.group(1)}", "hashlib.sha256")
                ))

        # Check Command Injection with shell=True
        cmd_pattern = r'(subprocess\.(check_output|run|Popen|call)|os\.system)\([^)]*shell\s*=\s*True'
        for match in re.finditer(cmd_pattern, content):
            line_no = content[:match.start()].count("\n") + 1
            snippet = lines[line_no - 1] if line_no <= len(lines) else match.group(0)
            if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                self.issues.append(Issue(
                    issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                    rule_id="SEC004",
                    title="Command Injection via shell=True",
                    category=Category.SECURITY,
                    severity=Severity.CRITICAL,
                    cwe_id="CWE-78",
                    file_path=file_path,
                    line_number=line_no,
                    code_snippet=snippet.strip(),
                    description="Passing dynamic commands to shell=True allows attackers to execute arbitrary system commands via command delimiters like ; or |.",
                    recommendation="Invoke subprocess with an argument list and shell=False (e.g., ['echo', 'report', arg]).",
                    suggested_fix="result = subprocess.check_output(['echo', 'Generating report for', username], shell=False).decode()"
                ))

    def _ast_scan(self, tree: ast.AST, lines: List[str], file_path: str):
        """Deep AST inspection for Python files."""
        for node in ast.walk(tree):
            # 1. SQL Injection Detection
            if isinstance(node, ast.Call):
                func_name = ""
                if isinstance(node.func, ast.Attribute):
                    func_name = node.func.attr
                elif isinstance(node.func, ast.Name):
                    func_name = node.func.id

                if func_name == "execute" and node.args:
                    first_arg = node.args[0]
                    # Check if first arg is an f-string (JoinedStr) or BinOp with string formatting
                    is_dynamic_sql = False
                    if isinstance(first_arg, ast.JoinedStr):
                        is_dynamic_sql = True
                    elif isinstance(first_arg, ast.BinOp) and isinstance(first_arg.op, (ast.Mod, ast.Add)):
                        is_dynamic_sql = True
                    elif isinstance(first_arg, ast.Name):
                        # Track back if assigned dynamic SQL
                        pass

                    # Also check if it contains typical SQL verbs in adjacent lines
                    line_no = node.lineno
                    snippet = lines[line_no - 1] if line_no <= len(lines) else ""
                    
                    # Look back 5 lines for query = f"SELECT..."
                    context_chunk = "\n".join(lines[max(0, line_no - 6):line_no])
                    if re.search(r'(?i)(SELECT|INSERT|UPDATE|DELETE)\s+.*\{', context_chunk) or is_dynamic_sql:
                        if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                            self.issues.append(Issue(
                                issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                                rule_id="SEC001",
                                title="SQL Injection (Dynamic String Concatenation)",
                                category=Category.SECURITY,
                                severity=Severity.CRITICAL,
                                cwe_id="CWE-89",
                                file_path=file_path,
                                line_number=line_no,
                                code_snippet=snippet.strip(),
                                description="SQL query is formulated via dynamic string formatting. This permits malicious payload injection to read or alter unauthorized records.",
                                recommendation="Use database parameter binding: cursor.execute('SELECT ... WHERE username = ?', (username,))",
                                suggested_fix="cursor.execute('SELECT id, username, email, role FROM users WHERE username = ?', (username,))"
                            ))

            # 2. Potential Zero Division Error
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                if isinstance(node.right, ast.Name):
                    line_no = node.lineno
                    var_name = node.right.id
                    snippet = lines[line_no - 1] if line_no <= len(lines) else ""
                    if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                        self.issues.append(Issue(
                            issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                            rule_id="BUG001",
                            title=f"Potential ZeroDivisionError on variable '{var_name}'",
                            category=Category.BUG,
                            severity=Severity.HIGH,
                            cwe_id="CWE-369",
                            file_path=file_path,
                            line_number=line_no,
                            code_snippet=snippet.strip(),
                            description=f"Division by '{var_name}' without defensive validation may cause runtime crash if denominator is zero.",
                            recommendation=f"Add a guard check before division: if {var_name} <= 0: return 0.0",
                            suggested_fix=f"if {var_name} <= 0:\n    return 0.0\navg_per_order = total_spent / {var_name}"
                        ))

            # 3. Path Traversal Detection
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr == "join":
                    # Check if base_dir joined with param
                    line_no = node.lineno
                    snippet = lines[line_no - 1] if line_no <= len(lines) else ""
                    if "os.path.join" in snippet:
                        # Check if followed by open()
                        file_context = "\n".join(lines[line_no-1:min(len(lines), line_no+4)])
                        if "open(" in file_context:
                            if not any(i.file_path == file_path and i.line_number == line_no for i in self.issues):
                                self.issues.append(Issue(
                                    issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                                    rule_id="SEC005",
                                    title="Potential Path Traversal (CWE-22)",
                                    category=Category.SECURITY,
                                    severity=Severity.HIGH,
                                    cwe_id="CWE-22",
                                    file_path=file_path,
                                    line_number=line_no,
                                    code_snippet=snippet.strip(),
                                    description="File path is constructed using unsanitized user inputs. Attackers can supply '../../etc/passwd' to access arbitrary system files.",
                                    recommendation="Sanitize filename with os.path.basename and verify the canonical path belongs to the base directory.",
                                    suggested_fix="safe_name = os.path.basename(log_filename)\nfile_path = os.path.join(base_dir, safe_name)"
                                ))

            # 4. Code Quality: Function Cyclomatic Complexity & Docstrings
            if isinstance(node, ast.FunctionDef):
                complexity = self._calculate_cyclomatic_complexity(node)
                line_no = node.lineno
                if complexity >= 6:
                    snippet = f"def {node.name}(...): [Complexity: {complexity}]"
                    self.issues.append(Issue(
                        issue_id=f"ISSUE-{len(self.issues)+1:03d}",
                        rule_id="QUAL001",
                        title=f"High Cyclomatic Complexity in '{node.name}' ({complexity})",
                        category=Category.CODE_QUALITY,
                        severity=Severity.LOW,
                        cwe_id="CWE-1075",
                        file_path=file_path,
                        line_number=line_no,
                        code_snippet=snippet,
                        description=f"Function '{node.name}' has a cyclomatic complexity of {complexity}, exceeding recommended maintainability thresholds.",
                        recommendation="Refactor logic into smaller helper functions or simplify nested conditional branching.",
                        suggested_fix=f"# Refactor function {node.name} into smaller modular subroutines"
                    ))

    def _calculate_cyclomatic_complexity(self, func_node: ast.FunctionDef) -> int:
        """Computes cyclomatic complexity by counting decision points."""
        complexity = 1
        for child in ast.walk(func_node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.ExceptHandler, ast.With)):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        return complexity
