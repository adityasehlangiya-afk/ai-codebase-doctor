"""
Sample vulnerable microservice entrypoint.
Planted flaws are intentional so AI Codebase Doctor can demonstrate detection.
"""
import os
import subprocess


def generate_user_report(username: str) -> str:
    """
    Build a text report for a username.
    VULNERABILITY: Command Injection (CWE-78 / OWASP A03) via shell=True.
    """
    result = subprocess.check_output(
        f"echo Generating report for {username}",
        shell=True,
    )
    return result.decode()


def read_log_file(log_filename: str) -> str:
    """
    Read an application log file.
    VULNERABILITY: Path Traversal (CWE-22) — unsanitized join + open.
    """
    base_dir = "/var/logs/app"
    file_path = os.path.join(base_dir, log_filename)
    with open(file_path, "r", encoding="utf-8") as handle:
        return handle.read()


def calculate_average_spend(total_spent: float, purchase_count: int) -> float:
    """
    Average order value.
    BUG: Division by zero (CWE-369) when purchase_count is 0.
    """
    avg_per_order = total_spent / purchase_count
    return avg_per_order
