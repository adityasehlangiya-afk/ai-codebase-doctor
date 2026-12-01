"""
Pytest Test Sandbox & Execution Runner.
"""
import subprocess
import tempfile
import sys
from pathlib import Path
from typing import Dict, Any

class TestRunner:
    @staticmethod
    def run_test_code(test_code: str, target_dir: str) -> Dict[str, Any]:
        """
        Executes generated pytest code within the target repository context and reports results.
        """
        target_path = Path(target_dir).resolve()
        tests_dir = target_path / "tests"
        tests_dir.mkdir(exist_ok=True)

        temp_test_file = tests_dir / "test_generated_suite.py"
        try:
            temp_test_file.write_text(test_code, encoding="utf-8")

            # Execute pytest
            cmd = [sys.executable, "-m", "pytest", str(temp_test_file), "-v"]
            result = subprocess.run(
                cmd,
                cwd=str(target_path),
                capture_output=True,
                text=True,
                timeout=30
            )

            stdout = result.stdout
            passed = "passed" in stdout
            exit_code = result.returncode

            return {
                "success": exit_code == 0,
                "exit_code": exit_code,
                "stdout": stdout,
                "stderr": result.stderr,
                "summary": "All tests PASSED ✅" if exit_code == 0 else "Tests FAILED ❌ (Boundary/Regression caught)",
                "test_file_path": str(temp_test_file)
            }
        except Exception as e:
            return {
                "success": False,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "summary": f"Execution Error: {str(e)}"
            }
