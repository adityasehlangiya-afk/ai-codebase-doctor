"""Restore the sample vulnerable app after a live-demo fix is applied."""
from pathlib import Path
import shutil

TEMPLATES = Path(__file__).resolve().parent / "demo_templates"
DEMO_APP = Path(__file__).resolve().parent.parent / "demo_repos" / "sample_vulnerable_app"

FILES = ("app.py", "auth.py", "database.py", "calculator.py")


def restore_sample_app() -> list[str]:
    restored = []
    DEMO_APP.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src = TEMPLATES / name
        dest = DEMO_APP / name
        if src.exists():
            shutil.copyfile(src, dest)
            restored.append(name)
    return restored
