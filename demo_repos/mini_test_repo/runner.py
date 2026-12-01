import subprocess


def export_summary(report_name: str) -> str:
    """Runs a shell command to export a summary report."""
    command = f"echo Exporting {report_name}"
    output = subprocess.check_output(command, shell=True).decode()
    return output.strip()
