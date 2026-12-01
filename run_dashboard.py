"""
One-click dashboard launcher for AI Codebase Doctor.
Binds to 127.0.0.1 (avoiding Windows IPv6 localhost resolution issues) and auto-launches browser.
"""
import sys
import subprocess
import webbrowser
import time
from pathlib import Path

def main():
    project_dir = Path(__file__).resolve().parent
    app_path = project_dir / "app.py"

    print("=======================================================")
    print("🩺 Launching AI Codebase Doctor Dashboard...")
    print("Target: http://127.0.0.1:8501")
    print("=======================================================\n")

    # Command to run streamlit bound explicitly to IPv4 127.0.0.1
    cmd = [
        sys.executable, "-m", "streamlit", "run", str(app_path),
        "--server.port", "8501",
        "--server.address", "127.0.0.1",
        "--browser.serverAddress", "127.0.0.1",
        "--server.headless", "false"
    ]

    try:
        subprocess.run(cmd, cwd=str(project_dir))
    except KeyboardInterrupt:
        print("\n[+] Dashboard stopped by user.")

if __name__ == "__main__":
    main()
