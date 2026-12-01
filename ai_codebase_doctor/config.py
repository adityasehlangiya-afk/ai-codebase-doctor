"""
Configuration management for AI Codebase Doctor.
"""
import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DEMO_REPO = BASE_DIR / "demo_repos" / "sample_vulnerable_app"

# Supported file extensions for code scanning
SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".cpp", ".c", ".sql"}

# Excluded directories
IGNORED_DIRS = {
    ".git", ".github", ".venv", "venv", "env", "__pycache__", 
    "node_modules", ".pytest_cache", "build", "dist", ".idea", ".vscode"
}

# LLM Configurations
DEFAULT_LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini")  # 'gemini', 'openai', or 'mock'
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Quality Gate Thresholds
DEFAULT_PASSING_HEALTH_SCORE = 75.0
MAX_ALLOWED_CRITICAL_BUGS = 0
MAX_ALLOWED_HIGH_BUGS = 2
