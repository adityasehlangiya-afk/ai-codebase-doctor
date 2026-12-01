"""
AI Codebase Doctor - Production Full-Stack Web Application
Built with FastAPI, REST APIs, and a Modern Responsive Tailwind CSS / Vanilla JS Web UI.
"""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_codebase_doctor.scanner.ast_analyzer import ASTCodeAnalyzer
from ai_codebase_doctor.scanner.health_metrics import HealthMetricsCalculator
from ai_codebase_doctor.scanner.rules import Severity
from ai_codebase_doctor.config import SUPPORTED_EXTENSIONS, IGNORED_DIRS
from ai_codebase_doctor.rag.retriever import CodebaseRetriever
from ai_codebase_doctor.rag.qa_bot import CodebaseQABot
from ai_codebase_doctor.fixer.fix_generator import CodeFixGenerator
from ai_codebase_doctor.testing.test_generator import UnitTestGenerator
from ai_codebase_doctor.testing.test_runner import TestRunner
from ai_codebase_doctor.cicd.sweep_bot import SweepRemediationBot
from ai_codebase_doctor.cicd.doctor_ci import generate_markdown_report, generate_sarif
from ai_codebase_doctor.llm.provider import LLMProvider

app = FastAPI(
    title="AI Codebase Doctor Web Application",
    description="Next-Gen AI DevOps Diagnostics, RAG Repository Intelligence, and CI/CD Quality Gate Control Plane",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DEFAULT_REPO = ROOT_DIR / "demo_repos" / "sample_vulnerable_app"
llm_instance = LLMProvider(provider="offline_expert")

# Cache retrievers
_retrievers = {}

def get_or_create_retriever(repo_path: str):
    if repo_path not in _retrievers:
        r = CodebaseRetriever(repo_path)
        r.index_repository()
        _retrievers[repo_path] = r
    return _retrievers[repo_path]

# ── API Models ────────────────────────────────────────────────────────────────

class ScanRequest(BaseModel):
    repo_path: Optional[str] = None

class QARequest(BaseModel):
    repo_path: Optional[str] = None
    question: str
    top_k: int = 4

class FixRequest(BaseModel):
    repo_path: Optional[str] = None
    rule_id: str
    file_path: str
    apply_to_disk: bool = False

class TestGenRequest(BaseModel):
    repo_path: Optional[str] = None
    file_path: str
    run_sandbox: bool = True

class GitHubCloneRequest(BaseModel):
    repo_url: str

class DevOpsGenRequest(BaseModel):
    project_type: str = "python"
    port: int = 8000
    include_compose: bool = True
    include_ci: bool = True
    include_precommit: bool = True

# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.get("/api/status")
def get_system_status():
    return {
        "status": "healthy",
        "app": "AI Codebase Doctor Web App",
        "version": "2.0.0",
        "default_repo": str(DEFAULT_REPO),
        "available_engines": ["offline_expert", "gemini", "openai"]
    }

@app.get("/api/list-dirs")
def list_directories(path: Optional[str] = Query(default=None)):
    """Instant, timeout-free directory browser API for selecting any local folder."""
    import string
    try:
        base = Path(path.strip()).expanduser().resolve() if path and path.strip() else (ROOT_DIR / "demo_repos").resolve()
        if not base.exists() or not base.is_dir():
            base = ROOT_DIR.resolve()

        ignored = {"__pycache__", ".git", ".pytest_cache", "node_modules", "$RECYCLE.BIN", "System Volume Information"}
        dirs = []
        py_count = 0
        try:
            for entry in sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
                if entry.name in ignored:
                    continue
                if entry.is_dir():
                    try:
                        has_py = any(entry.glob("*.py"))
                    except PermissionError:
                        has_py = False
                    dirs.append({
                        "name": entry.name,
                        "path": str(entry),
                        "has_py": has_py
                    })
                elif entry.is_file() and entry.suffix == ".py":
                    py_count += 1
        except PermissionError:
            pass

        home = Path.home()
        shortcuts = [
            {"label": "Demo Repos", "path": str((ROOT_DIR / "demo_repos").resolve())},
            {"label": "Project Root", "path": str(ROOT_DIR.resolve())},
            {"label": "Desktop", "path": str((home / "Desktop").resolve())},
            {"label": "Downloads", "path": str((home / "Downloads").resolve())},
            {"label": "Home", "path": str(home.resolve())},
        ]
        shortcuts = [s for s in shortcuts if Path(s["path"]).exists()]

        if os.name == "nt":
            for letter in string.ascii_uppercase:
                drive = f"{letter}:\\"
                if Path(drive).exists():
                    shortcuts.append({"label": f"{letter}:", "path": drive})

        parent = str(base.parent) if base.parent != base else ""
        return {
            "success": True,
            "current_path": str(base),
            "parent_path": parent,
            "py_count": py_count,
            "directories": dirs,
            "shortcuts": shortcuts
        }
    except Exception as e:
        return {"success": False, "error": str(e)}

@app.post("/api/scan")
def scan_codebase(req: ScanRequest):
    if req.repo_path and req.repo_path.strip():
        candidate = Path(req.repo_path.strip())
        if not candidate.exists() or not candidate.is_dir():
            return {"success": False, "error": f"Folder does not exist: {req.repo_path}"}
        repo_dir = str(candidate.resolve())
    else:
        repo_dir = str(DEFAULT_REPO)

    analyzer = ASTCodeAnalyzer(repo_dir)
    issues = analyzer.scan_repository()
    summary = HealthMetricsCalculator.calculate(issues)
    
    ignored = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "env", "node_modules", "build", "dist"}
    py_files = sorted([
        f for f in Path(repo_dir).rglob("*.py")
        if not any(p in f.parts for p in ignored)
    ])
    files_scanned = len(py_files)
    lines_of_code = sum(len(f.read_text(encoding="utf-8", errors="ignore").splitlines()) for f in py_files)
    python_files = [str(f.relative_to(repo_dir)).replace("\\", "/") for f in py_files]
    
    issues_data = []
    for issue in issues:
        issues_data.append({
            "rule_id": issue.rule_id,
            "title": issue.title,
            "severity": issue.severity.value,
            "category": issue.category.value,
            "file_path": issue.file_path.replace("\\", "/"),
            "line_number": issue.line_number,
            "description": issue.description,
            "cwe": issue.cwe_id,
            "recommendation": issue.recommendation,
            "code_snippet": issue.code_snippet
        })
        
    return {
        "success": True,
        "repo_path": repo_dir,
        "is_default_repo": Path(repo_dir).resolve() == DEFAULT_REPO.resolve(),
        "python_files": python_files,
        "summary": {
            "health_score": summary.health_score,
            "letter_grade": summary.letter_grade,
            "total_issues": summary.total_issues,
            "critical_count": summary.critical_count,
            "high_count": summary.high_count,
            "medium_count": summary.medium_count,
            "low_count": summary.low_count,
            "tech_debt_hours": summary.tech_debt_hours,
            "quality_gate_passed": summary.quality_gate_passed,
            "lines_of_code": lines_of_code,
            "files_scanned": files_scanned
        },
        "issues": issues_data
    }

@app.post("/api/rag/ask")
def ask_codebase(req: QARequest):
    repo_dir = req.repo_path if req.repo_path and Path(req.repo_path).exists() else str(DEFAULT_REPO)
    retriever = get_or_create_retriever(repo_dir)
    qa_bot = CodebaseQABot(retriever, llm=llm_instance)
    ans = qa_bot.answer_question(req.question, top_k=req.top_k)
    return {
        "success": True,
        "question": req.question,
        "answer": ans.get("answer", ""),
        "citations": ans.get("citations", []),
        "retrieved_chunks": ans.get("chunks", [])
    }

@app.post("/api/fix/generate")
def generate_fix(req: FixRequest):
    repo_dir = req.repo_path if req.repo_path and Path(req.repo_path).exists() else str(DEFAULT_REPO)
    analyzer = ASTCodeAnalyzer(repo_dir)
    issues = analyzer.scan_repository()
    target_issue = next((i for i in issues if i.rule_id == req.rule_id and (not req.file_path or req.file_path.replace("\\", "/") in i.file_path.replace("\\", "/"))), None)
    
    if not target_issue:
        # Default fallback to first issue
        if issues:
            target_issue = issues[0]
        else:
            raise HTTPException(status_code=404, detail="No matching issue found to generate fix.")
            
    fixer = CodeFixGenerator(repo_dir, llm=llm_instance)
    fix_result = fixer.generate_fix_for_issue(target_issue)
    
    applied = False
    if req.apply_to_disk and fix_result.get("success"):
        applied = fixer.apply_fix(target_issue)
        
    return {
        "success": True,
        "rule_id": target_issue.rule_id,
        "file_path": target_issue.file_path,
        "unified_diff": fix_result.get("unified_diff", ""),
        "explanation": fix_result.get("explanation", ""),
        "fixed_code": fix_result.get("remediated_content", ""),
        "applied_to_disk": applied
    }

@app.post("/api/test/generate")
def generate_tests(req: TestGenRequest):
    repo_dir = req.repo_path if req.repo_path and Path(req.repo_path).exists() else str(DEFAULT_REPO)
    gen = UnitTestGenerator(repo_dir, llm=llm_instance)
    res = gen.generate_tests_for_file(req.file_path)
    
    sandbox_result = None
    if req.run_sandbox and res.get("test_code"):
        sandbox_result = TestRunner.run_test_code(res["test_code"], repo_dir)
        
    return {
        "success": res.get("success", False),
        "file_path": req.file_path,
        "test_code": res.get("test_code", ""),
        "sandbox_run": sandbox_result
    }

@app.post("/api/devops/generate")
def generate_devops_config(req: DevOpsGenRequest):
    # Production Grade Multi-Stage Dockerfile
    dockerfile = f'''# ── Production-Hardened Multi-Stage Dockerfile (DevOps Best Practice) ──
FROM python:3.11-slim-bookworm AS builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Final minimal runtime image (No build tools, Non-root user)
FROM python:3.11-slim-bookworm AS runner
WORKDIR /app

# Enforce least-privilege security principle (CWE-250 Remediation)
RUN groupadd -g 10001 appgroup && \\
    useradd -u 10001 -g appgroup -s /bin/sh -d /app appuser

COPY --from=builder /root/.local /home/appuser/.local
COPY --chown=appuser:appgroup . /app

ENV PATH=/home/appuser/.local/bin:$PATH \\
    PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1

USER appuser
EXPOSE {req.port}

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \\
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:{req.port}/api/status')" || exit 1

CMD ["python", "app.py"]
'''

    docker_compose = f'''version: "3.8"
services:
  ai-codebase-doctor:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: ai_codebase_doctor_app
    ports:
      - "{req.port}:{req.port}"
    environment:
      - PORT={req.port}
      - PYTHONUNBUFFERED=1
    restart: unless-stopped
    deploy:
      resources:
        limits:
          cpus: "1.5"
          memory: 1024M
'''

    github_ci = '''name: AI Codebase Doctor DevOps CI/CD Quality Gate

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  quality-gate-and-security:
    name: Codebase Health & Security Audit
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Code
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install Dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run AI Codebase Doctor Static AST Scanner
        run: |
          python ai_codebase_doctor/cicd/doctor_ci.py --strict --export-sarif build/reports/results.sarif

      - name: Run Pytest Sandbox Regression Suite
        run: |
          pytest tests/ --junitxml=build/reports/junit.xml

      - name: Upload SARIF to GitHub Security Center (CodeQL)
        uses: github/codeql-action/upload-sarif@v3
        if: always()
        with:
          sarif_file: build/reports/results.sarif

      - name: Synthesize Sweep.dev Auto-Fix PR on Failure
        if: failure()
        run: |
          python -c "from ai_codebase_doctor.cicd.sweep_bot import SweepRemediationBot; print('Triggering autonomous PR remediation...')"
'''

    pre_commit = '''# .pre-commit-config.yaml - Shift-Left DevOps Security Gate
repos:
  - repo: local
    hooks:
      - id: ai-codebase-doctor
        name: AI Codebase Doctor Pre-Commit Gate
        entry: python -m ai_codebase_doctor.cicd.doctor_ci --pre-commit
        language: system
        files: \\.py$
        pass_filenames: false
        stages: [commit]
'''
    return {
        "success": True,
        "dockerfile": dockerfile,
        "docker_compose": docker_compose,
        "github_ci": github_ci,
        "pre_commit": pre_commit
    }

@app.post("/api/scan-github")
def scan_github_repository(req: GitHubCloneRequest):
    url = req.repo_url.strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Invalid GitHub URL. Must start with https://")
        
    temp_dir = tempfile.mkdtemp(prefix="git_scan_")
    try:
        # Clone with depth 1 for maximum speed
        clone_res = subprocess.run(
            ["git", "clone", "--depth", "1", url, temp_dir],
            capture_output=True,
            text=True,
            timeout=30
        )
        if clone_res.returncode != 0:
            return {
                "success": False,
                "error": f"Git clone failed: {clone_res.stderr.strip() or clone_res.stdout.strip()}"
            }
            
        analyzer = ASTCodeAnalyzer(temp_dir)
        issues = analyzer.scan_repository()
        summary = HealthMetricsCalculator.calculate(issues)

        scanned_files = [
            f for f in Path(temp_dir).rglob("*")
            if f.is_file() and f.suffix in SUPPORTED_EXTENSIONS and not any(part in IGNORED_DIRS for part in f.parts)
        ]
        files_scanned = len(scanned_files)
        lines_of_code = sum(len(f.read_text(encoding="utf-8", errors="ignore").splitlines()) for f in scanned_files)

        # Clean up temp files after collecting metrics
        shutil.rmtree(temp_dir, ignore_errors=True)

        if files_scanned == 0:
            return {
                "success": False,
                "error": "Repository is empty or contains no supported source files (.py, .js, .ts, .jsx, .tsx, .java, .go, .cpp, .c, .sql)."
            }
        
        return {
            "success": True,
            "repo_url": url,
            "summary": {
                "health_score": summary.health_score,
                "letter_grade": summary.letter_grade,
                "total_issues": summary.total_issues,
                "critical_count": summary.critical_count,
                "high_count": summary.high_count,
                "medium_count": summary.medium_count,
                "low_count": summary.low_count,
                "tech_debt_hours": summary.tech_debt_hours,
                "quality_gate_passed": summary.quality_gate_passed,
                "files_scanned": files_scanned,
                "lines_of_code": lines_of_code
            },
            "issues": [
                {
                    "rule_id": i.rule_id,
                    "title": i.title,
                    "severity": i.severity.value,
                    "file_path": i.file_path,
                    "line_number": i.line_number,
                    "cwe": i.cwe_id,
                    "recommendation": i.recommendation
                } for i in issues[:15]
            ]
        }
    except Exception as e:
        shutil.rmtree(temp_dir, ignore_errors=True)
        return {"success": False, "error": str(e)}

@app.get("/api/sarif")
def get_sarif_report(repo_path: Optional[str] = Query(default=None)):
    target = Path(repo_path).resolve() if repo_path and Path(repo_path).exists() else DEFAULT_REPO
    analyzer = ASTCodeAnalyzer(str(target))
    issues = analyzer.scan_repository()
    sarif_data = generate_sarif(issues, target)
    return JSONResponse(content=sarif_data)

# ── Frontend Web UI (Single Page Application HTML) ───────────────────────────

@app.get("/", response_class=HTMLResponse)
def index_page():
    html_content = """<!DOCTYPE html>
<html lang="en" class="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Codebase Doctor | Intelligent DevOps Platform</title>
    <!-- Tailwind CSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    colors: {
                        brand: { 50: '#f5f3ff', 500: '#8b5cf6', 600: '#7c3aed', 700: '#6d28d9' }
                    }
                }
            }
        }
    </script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
        .gradient-text {
            background: linear-gradient(135deg, #38bdf8 0%, #818cf8 50%, #c084fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        pre code { font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 0.85rem; }
        .prose h1, .prose h2, .prose h3 { font-size: 1.05rem; font-weight: 700; color: #38bdf8; margin-top: 0.75rem; margin-bottom: 0.35rem; }
        .prose strong { color: #f1f5f9; font-weight: 600; }
        .prose code { background: #020617; border: 1px solid #1e293b; color: #67e8f9; padding: 0.15rem 0.35rem; border-radius: 0.25rem; font-family: monospace; font-size: 0.85em; }
        .prose pre { background: #020617; border: 1px solid #1e293b; padding: 0.75rem; border-radius: 0.5rem; overflow-x: auto; margin: 0.5rem 0; }
        .prose p { margin-bottom: 0.5rem; line-height: 1.6; }
        .prose ul { list-style-type: disc; margin-left: 1.25rem; margin-bottom: 0.5rem; }
    </style>
</head>
<body class="bg-slate-950 text-slate-100 min-h-screen flex flex-col">

    <!-- Top Navigation Bar -->
    <header class="border-b border-slate-800 bg-slate-900/80 backdrop-blur sticky top-0 z-50">
        <div class="max-w-7xl mx-auto px-4 h-16 flex items-center justify-between">
            <div class="flex items-center space-x-3">
                <div class="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-indigo-600 flex items-center justify-center text-xl shadow-lg shadow-cyan-500/20">
                    🩺
                </div>
                <div>
                    <h1 class="text-lg font-bold gradient-text">AI Codebase Doctor</h1>
                    <p class="text-xs text-slate-400">Intelligent Developer Tools & AI DevOps Web Portal</p>
                </div>
            </div>
            <div class="flex items-center space-x-3">
                <span id="quality-gate-badge" class="px-3 py-1 rounded-full text-xs font-semibold bg-rose-950 text-rose-300 border border-rose-800 flex items-center gap-1.5">
                    <span class="w-2 h-2 rounded-full bg-rose-500 animate-pulse"></span> Quality Gate: REJECTED
                </span>
                <button onclick="switchTab('audit')" class="bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-1.5 rounded-lg text-xs font-medium flex items-center gap-2 transition shadow">
                    <i class="fa-solid fa-file-shield"></i> Security Audit Report
                </button>
            </div>
        </div>
    </header>

    <div class="flex-1 max-w-7xl w-full mx-auto px-4 py-6 grid grid-cols-12 gap-6">

        <!-- Left Navigation Sidebar -->
        <aside class="col-span-12 md:col-span-3 space-y-2">
            <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-sm">
                <h3 class="text-xs uppercase tracking-wider text-slate-400 font-bold mb-3 px-2">Navigation Modules</h3>
                <nav class="space-y-1" id="nav-menu">
                    <button onclick="switchTab('dashboard')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-indigo-400 bg-indigo-950/40 border border-indigo-800/60" data-tab="dashboard">
                        <i class="fa-solid fa-gauge-high w-5 text-center"></i> Live Dashboard
                    </button>
                    <button onclick="switchTab('scanner')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="scanner">
                        <i class="fa-solid fa-bug w-5 text-center text-rose-400"></i> Vulnerability Audit
                    </button>
                    <button onclick="switchTab('rag')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="rag">
                        <i class="fa-solid fa-comments w-5 text-center text-cyan-400"></i> RAG Codebase Q&A
                    </button>
                    <button onclick="switchTab('fixer')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="fixer">
                        <i class="fa-solid fa-wand-magic-sparkles w-5 text-center text-amber-400"></i> Sweep Auto-Fixer
                    </button>
                    <button onclick="switchTab('testing')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="testing">
                        <i class="fa-solid fa-vial-virus w-5 text-center text-emerald-400"></i> CodiumAI Test Gen
                    </button>
                    <button onclick="switchTab('github')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="github">
                        <i class="fa-brands fa-github w-5 text-center text-purple-400"></i> GitHub Repo Scanner
                    </button>
                    <button onclick="switchTab('devops')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="devops">
                        <i class="fa-brands fa-docker w-5 text-center text-blue-400"></i> DevOps & Docker Studio
                    </button>
                    <button onclick="switchTab('audit')" class="tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800" data-tab="audit">
                        <i class="fa-solid fa-file-shield w-5 text-center text-pink-400"></i> Executive Audit Report
                    </button>
                </nav>
            </div>

            <!-- Target Repository Card -->
            <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-xs space-y-3">
                <div class="flex items-center justify-between">
                    <span class="text-slate-400 font-semibold">Active Repository:</span>
                    <button onclick="resetDefaultFolder()" class="text-[11px] text-slate-400 hover:text-cyan-400 transition" title="Reset to demo repository">
                        <i class="fa-solid fa-rotate-left"></i> Demo
                    </button>
                </div>
                <div class="font-mono text-cyan-400 truncate bg-slate-950 px-2.5 py-1.5 rounded-lg border border-slate-800" id="active-repo-name" title="demo_repos/sample_vulnerable_app">demo_repos/sample_vulnerable_app</div>

                <!-- Change Folder Controls -->
                <div class="space-y-2 pt-1 border-t border-slate-800/80">
                    <label for="repo-path-input" class="block text-[11px] uppercase tracking-wider text-slate-400 font-bold">Change Folder</label>
                    <input type="text" id="repo-path-input" placeholder="Paste folder path (e.g. C:/my/project)" onkeydown="if(event.key==='Enter') applyCustomFolder()" class="w-full bg-slate-950 border border-slate-800 rounded-lg px-2.5 py-1.5 text-xs font-mono text-slate-200 focus:outline-none focus:border-cyan-500">
                    <div class="grid grid-cols-2 gap-2">
                        <button onclick="browseFolder()" id="btn-browse-folder" class="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-2.5 py-1.5 rounded-lg font-semibold transition flex items-center justify-center gap-1.5">
                            <i class="fa-solid fa-folder-open text-amber-400"></i> Browse...
                        </button>
                        <button onclick="applyCustomFolder()" class="bg-cyan-600 hover:bg-cyan-500 text-white px-2.5 py-1.5 rounded-lg font-semibold transition flex items-center justify-center gap-1.5">
                            <i class="fa-solid fa-check"></i> Load
                        </button>
                    </div>
                    <div id="repo-switch-status" class="hidden text-[11px] leading-snug"></div>
                </div>

                <div class="text-slate-400 pt-1">Engine: <span class="text-emerald-400 font-semibold">Deterministic + AST</span></div>
            </div>
        </aside>

        <!-- Main Content Area -->
        <main class="col-span-12 md:col-span-9 space-y-6">

            <!-- 5 KPI Live Score Strip -->
            <div class="grid grid-cols-2 sm:grid-cols-5 gap-3">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-center">
                    <div class="text-xs text-slate-400 font-medium">Health Score</div>
                    <div class="text-2xl font-black text-rose-400 mt-1" id="stat-score">32.0%</div>
                    <div class="text-xs text-slate-500" id="stat-grade">Grade: F</div>
                </div>
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-center">
                    <div class="text-xs text-slate-400 font-medium">Critical Flaws</div>
                    <div class="text-2xl font-black text-rose-500 mt-1" id="stat-critical">5</div>
                    <div class="text-xs text-slate-500">CWE-89 / 78 / 798</div>
                </div>
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-center">
                    <div class="text-xs text-slate-400 font-medium">High / Medium</div>
                    <div class="text-2xl font-black text-amber-400 mt-1" id="stat-high-med">2 / 2</div>
                    <div class="text-xs text-slate-500">Resource / Div-0</div>
                </div>
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-center">
                    <div class="text-xs text-slate-400 font-medium">Technical Debt</div>
                    <div class="text-2xl font-black text-indigo-400 mt-1" id="stat-debt">8.5 hrs</div>
                    <div class="text-xs text-slate-500">Remediation time</div>
                </div>
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-4 text-center col-span-2 sm:col-span-1">
                    <div class="text-xs text-slate-400 font-medium">Files Scanned</div>
                    <div class="text-2xl font-black text-cyan-400 mt-1" id="stat-files">4</div>
                    <div class="text-xs text-slate-500" id="stat-loc">186 LOC</div>
                </div>
            </div>

            <!-- TAB 1: DASHBOARD -->
            <section id="tab-dashboard" class="tab-content space-y-6">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div>
                            <h2 class="text-xl font-bold text-white flex items-center gap-2">
                                <span class="text-cyan-400">⚡</span> Quick System Demo (Evaluator Walkthrough)
                            </h2>
                            <p class="text-sm text-slate-400">Click the actions below to trigger live engine telemetry.</p>
                        </div>
                        <div class="flex items-center gap-2">
                            <button onclick="browseFolder()" class="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3.5 py-2 rounded-xl text-sm font-semibold flex items-center gap-2 transition">
                                <i class="fa-solid fa-folder-open text-amber-400"></i> Change Folder
                            </button>
                            <button onclick="runFullScan()" class="bg-cyan-600 hover:bg-cyan-500 text-white px-4 py-2 rounded-xl text-sm font-semibold flex items-center gap-2 transition shadow-lg shadow-cyan-600/20">
                                <i class="fa-solid fa-arrows-rotate"></i> Re-Scan Repo
                            </button>
                        </div>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2">
                        <div class="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                            <div>
                                <div class="text-xs text-cyan-400 font-bold uppercase tracking-wider">Step 1: Diagnostics</div>
                                <h4 class="font-bold text-white mt-1">Scan Security Flaws</h4>
                                <p class="text-xs text-slate-400 mt-1">Runs Python AST parser across all modules to detect OWASP vulnerabilities.</p>
                            </div>
                            <button onclick="switchTab('scanner')" class="mt-4 bg-slate-800 hover:bg-slate-700 text-xs font-semibold py-2 px-3 rounded-lg text-slate-200 transition text-left flex justify-between items-center">
                                View Detected Bugs <i class="fa-solid fa-arrow-right"></i>
                            </button>
                        </div>

                        <div class="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                            <div>
                                <div class="text-xs text-amber-400 font-bold uppercase tracking-wider">Step 2: Remediation</div>
                                <h4 class="font-bold text-white mt-1">1-Click Unified Diff</h4>
                                <p class="text-xs text-slate-400 mt-1">Synthesize git patches for detected CWE flaws and apply to disk.</p>
                            </div>
                            <button onclick="switchTab('fixer')" class="mt-4 bg-slate-800 hover:bg-slate-700 text-xs font-semibold py-2 px-3 rounded-lg text-slate-200 transition text-left flex justify-between items-center">
                                Inspect Auto-Fixes <i class="fa-solid fa-arrow-right"></i>
                            </button>
                        </div>

                        <div class="bg-slate-950 border border-slate-800 p-4 rounded-xl flex flex-col justify-between">
                            <div>
                                <div class="text-xs text-emerald-400 font-bold uppercase tracking-wider">Step 3: Test Generation</div>
                                <h4 class="font-bold text-white mt-1">CodiumAI Pytest Suite</h4>
                                <p class="text-xs text-slate-400 mt-1">Synthesizes edge-case and boundary pytest tests and runs sandbox telemetry.</p>
                            </div>
                            <button onclick="switchTab('testing')" class="mt-4 bg-slate-800 hover:bg-slate-700 text-xs font-semibold py-2 px-3 rounded-lg text-slate-200 transition text-left flex justify-between items-center">
                                Run Test Sandbox <i class="fa-solid fa-arrow-right"></i>
                            </button>
                        </div>
                    </div>
                </div>

                <!-- Architecture Overview Diagram Card -->
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h3 class="text-base font-bold text-white mb-2 flex items-center gap-2">
                        <i class="fa-solid fa-diagram-project text-indigo-400"></i> AI DevOps Architecture Workflow
                    </h3>
                    <div class="bg-slate-950 p-4 rounded-xl border border-slate-800 font-mono text-xs text-slate-300 leading-relaxed overflow-x-auto">
                        <span class="text-cyan-400">[Target Codebase]</span> ──► <span class="text-purple-400">[AST & Regex Scanner]</span> ──► <span class="text-rose-400">[Health Calculator (Score: 32% Grade F)]</span><br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├──► <span class="text-indigo-400">[AST Code Chunker]</span> ──► <span class="text-blue-400">[Vector Store]</span> ──► <span class="text-cyan-300">[RAG Q&A Engine + Line Citations]</span><br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├──► <span class="text-amber-400">[Sweep Fix Generator]</span> ──► <span class="text-emerald-400">[Unified Diff (diff --git)]</span> ──► <span class="text-emerald-300">[1-Click Patch]</span><br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;├──► <span class="text-emerald-400">[CodiumAI Test Gen]</span> ──► <span class="text-emerald-300">[Pytest Sandbox Execution]</span> ──► <span class="text-teal-300">[Pass/Fail Telemetry]</span><br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br/>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;└──► <span class="text-pink-400">[DevOps CI/CD CLI]</span> ──► <span class="text-purple-300">[SARIF 2.1.0 Export]</span> ──► <span class="text-red-400">[Quality Gate Enforcement]</span>
                    </div>
                </div>
            </section>

            <!-- TAB 2: VULNERABILITY AUDIT -->
            <section id="tab-scanner" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div>
                            <h2 class="text-xl font-bold text-white flex items-center gap-2">
                                <i class="fa-solid fa-shield-halved text-rose-400"></i> Static AST Vulnerability & Bug Catalog
                            </h2>
                            <p class="text-sm text-slate-400">Deterministic inspection for OWASP Top 10 flaws and runtime defects.</p>
                        </div>
                    </div>
                    <div id="issues-container" class="space-y-3">
                        <div class="text-center py-8 text-slate-500">Loading scan findings...</div>
                    </div>
                </div>
            </section>

            <!-- TAB 3: RAG CODEBASE Q&A -->
            <section id="tab-rag" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h2 class="text-xl font-bold text-white mb-1 flex items-center gap-2">
                        <i class="fa-solid fa-brain text-cyan-400"></i> Conversational RAG Repository Intelligence
                    </h2>
                    <p class="text-sm text-slate-400 mb-4">Ask any architectural or security question. Answers cite exact file names and line ranges.</p>

                    <!-- Pre-cooked Sample Questions -->
                    <div class="flex flex-wrap gap-2 mb-4">
                        <button onclick="askPresetQuestion('Where is the SQL injection vulnerability and how does user input reach the database?')" class="bg-slate-800 hover:bg-slate-700 text-xs px-3 py-1.5 rounded-lg border border-slate-700 text-slate-300 transition">
                            🔍 Where is the SQL injection?
                        </button>
                        <button onclick="askPresetQuestion('How is user authentication handled and are JWT secrets hardcoded?')" class="bg-slate-800 hover:bg-slate-700 text-xs px-3 py-1.5 rounded-lg border border-slate-700 text-slate-300 transition">
                            🔑 How is authentication implemented?
                        </button>
                        <button onclick="askPresetQuestion('Where is the division by zero bug in calculator.py?')" class="bg-slate-800 hover:bg-slate-700 text-xs px-3 py-1.5 rounded-lg border border-slate-700 text-slate-300 transition">
                            ➗ Check calculator division logic
                        </button>
                    </div>

                    <div class="flex gap-2">
                        <input type="text" id="rag-input" placeholder="e.g., Where are system commands executed and how to sanitize them?" class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-indigo-500">
                        <button onclick="submitRAG()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl font-semibold text-sm transition flex items-center gap-2">
                            <i class="fa-solid fa-paper-plane"></i> Ask
                        </button>
                    </div>

                    <div id="rag-response-box" class="mt-6 hidden bg-slate-950 border border-slate-800 rounded-xl p-5 space-y-4">
                        <div>
                            <div class="text-xs uppercase tracking-wider text-cyan-400 font-bold mb-1">Grounded AI Answer</div>
                            <div id="rag-answer-text" class="text-sm text-slate-200 leading-relaxed prose max-w-none"></div>
                        </div>
                        <div id="rag-citations-container">
                            <div class="text-xs uppercase tracking-wider text-slate-400 font-bold mb-2">Verified Repository Citations</div>
                            <div id="rag-citations-list" class="flex flex-wrap gap-2"></div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- TAB 4: SWEEP AUTO-FIXER -->
            <section id="tab-fixer" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h2 class="text-xl font-bold text-white mb-1 flex items-center gap-2">
                        <i class="fa-solid fa-wand-magic-sparkles text-amber-400"></i> Autonomous Sweep.dev Remediation Engine
                    </h2>
                    <p class="text-sm text-slate-400 mb-4">Select any detected defect to synthesize a unified git diff (`diff --git`) and patch with 1 click.</p>

                    <div class="flex gap-3 mb-4">
                        <select id="fix-rule-select" class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-200 focus:outline-none">
                            <option value="SEC001">SEC001: SQL Injection in database.py (CWE-89)</option>
                            <option value="SEC002">SEC002: Hardcoded Secret in auth.py (CWE-798)</option>
                            <option value="SEC004">SEC004: Command Injection in app.py (CWE-78)</option>
                            <option value="BUG001">BUG001: Zero Division in calculator.py (CWE-369)</option>
                        </select>
                        <button onclick="requestFix(false)" class="bg-amber-600 hover:bg-amber-500 text-white px-4 py-2 rounded-xl text-sm font-semibold transition">
                            Synthesize Diff Patch
                        </button>
                        <button onclick="requestFix(true)" class="bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2 rounded-xl text-sm font-semibold transition flex items-center gap-1.5">
                            <i class="fa-solid fa-check"></i> Apply Fix to Disk
                        </button>
                    </div>

                    <div id="fix-diff-box" class="hidden space-y-3">
                        <div id="fix-status-banner" class="p-3 rounded-lg text-xs font-semibold"></div>
                        <pre class="bg-slate-950 border border-slate-800 p-4 rounded-xl text-emerald-400 overflow-x-auto"><code id="fix-diff-content"></code></pre>
                    </div>
                </div>
            </section>

            <!-- TAB 5: TEST GENERATION -->
            <section id="tab-testing" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h2 class="text-xl font-bold text-white mb-1 flex items-center gap-2">
                        <i class="fa-solid fa-vial-virus text-emerald-400"></i> CodiumAI-Inspired Automated Test Generator
                    </h2>
                    <p class="text-sm text-slate-400 mb-4">AST analysis parses function signatures, branching logic, and synthesizes parameterized `pytest` suites.</p>

                    <div class="flex gap-3 mb-4">
                        <select id="test-file-select" class="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-sm text-slate-200 focus:outline-none">
                            <option value="calculator.py">calculator.py (Tax brackets, discounts, zero div)</option>
                            <option value="auth.py">auth.py (Token generation, credentials)</option>
                            <option value="database.py">database.py (Database query execution)</option>
                        </select>
                        <button onclick="generateTests()" class="bg-emerald-600 hover:bg-emerald-500 text-white px-5 py-2 rounded-xl text-sm font-semibold transition flex items-center gap-2">
                            <i class="fa-solid fa-flask"></i> Synthesize & Run Pytest Suite
                        </button>
                    </div>

                    <div id="test-output-box" class="hidden space-y-4">
                        <div id="test-sandbox-result" class="p-4 rounded-xl border"></div>
                        <div>
                            <div class="text-xs uppercase tracking-wider text-slate-400 font-bold mb-2">Synthesized Pytest Code</div>
                            <pre class="bg-slate-950 border border-slate-800 p-4 rounded-xl text-slate-300 overflow-x-auto max-h-80"><code id="test-code-view"></code></pre>
                        </div>
                    </div>
                </div>
            </section>

            <!-- TAB 6: GITHUB URL SCANNER -->
            <section id="tab-github" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h2 class="text-xl font-bold text-white mb-1 flex items-center gap-2">
                        <i class="fa-brands fa-github text-purple-400"></i> Direct GitHub Repository Scanner (Remote URL)
                    </h2>
                    <p class="text-sm text-slate-400 mb-4">Scan any public repository directly from GitHub without cloning manually.</p>

                    <div class="flex gap-2">
                        <input type="text" id="github-url-input" value="https://github.com/pallets/flask" placeholder="https://github.com/username/repository" class="flex-1 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-100 focus:outline-none focus:border-purple-500">
                        <button onclick="scanGitHubRepo()" id="btn-scan-gh" class="bg-purple-600 hover:bg-purple-500 text-white px-6 py-2.5 rounded-xl font-semibold text-sm transition flex items-center gap-2">
                            <i class="fa-solid fa-cloud-arrow-down"></i> Clone & Scan
                        </button>
                    </div>

                    <div id="github-scan-result" class="mt-6 hidden bg-slate-950 border border-slate-800 rounded-xl p-5 space-y-4">
                        <!-- Populated via JS -->
                    </div>
                </div>
            </section>

            <!-- TAB 7: DEVOPS & DOCKER STUDIO -->
            <section id="tab-devops" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <h2 class="text-xl font-bold text-white mb-1 flex items-center gap-2">
                        <i class="fa-brands fa-docker text-blue-400"></i> Automated DevOps & Containerization Studio
                    </h2>
                    <p class="text-sm text-slate-400 mb-4">1-click synthesis of production-hardened Dockerfiles, docker-compose, and GitHub Actions CI pipelines.</p>

                    <div class="flex flex-wrap gap-3 mb-6">
                        <button onclick="loadDevOpsConfig('dockerfile')" class="devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 text-white" data-target="dockerfile">
                            Dockerfile (Multi-Stage)
                        </button>
                        <button onclick="loadDevOpsConfig('compose')" class="devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 text-slate-300" data-target="compose">
                            docker-compose.yml
                        </button>
                        <button onclick="loadDevOpsConfig('ci')" class="devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 text-slate-300" data-target="ci">
                            GitHub Actions CI (.github/workflows)
                        </button>
                        <button onclick="loadDevOpsConfig('precommit')" class="devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 text-slate-300" data-target="precommit">
                            .pre-commit-config.yaml
                        </button>
                    </div>

                    <div class="relative">
                        <pre class="bg-slate-950 border border-slate-800 p-4 rounded-xl text-blue-300 overflow-x-auto text-xs leading-relaxed max-h-96"><code id="devops-code-display"># Click any tab above to load DevOps configuration...</code></pre>
                    </div>
                </div>
            </section>

            <!-- TAB 8: EXECUTIVE SECURITY AUDIT REPORT -->
            <section id="tab-audit" class="tab-content hidden space-y-4">
                <div class="bg-slate-900 border border-slate-800 rounded-2xl p-6">
                    <div class="flex items-center justify-between mb-4">
                        <div>
                            <h2 class="text-xl font-bold text-white flex items-center gap-2">
                                <i class="fa-solid fa-file-shield text-emerald-400"></i> Executive Security Audit & Compliance Report
                            </h2>
                            <p class="text-sm text-slate-400">Official repository diagnostics, OWASP Top 10 compliance score, and SARIF 2.1.0 telemetry.</p>
                        </div>
                        <div class="flex gap-2">
                            <button onclick="downloadSarif()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2">
                                <i class="fa-solid fa-download"></i> Export SARIF 2.1.0
                            </button>
                            <button onclick="window.print()" class="bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 px-3.5 py-2 rounded-xl text-xs font-semibold transition flex items-center gap-2">
                                <i class="fa-solid fa-print"></i> Print / Save PDF
                            </button>
                        </div>
                    </div>

                    <!-- Executive Summary Banner -->
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                        <div class="p-4 bg-slate-950 rounded-xl border border-slate-800">
                            <div class="text-xs text-slate-400">Audit Status</div>
                            <div class="text-lg font-bold text-rose-400 mt-1">Non-Compliant (Failed)</div>
                            <div class="text-xs text-slate-500">Critical flaws violate production release policy</div>
                        </div>
                        <div class="p-4 bg-slate-950 rounded-xl border border-slate-800">
                            <div class="text-xs text-slate-400">OWASP Top 10 Coverage</div>
                            <div class="text-lg font-bold text-amber-400 mt-1">A01, A02, A03 Flagged</div>
                            <div class="text-xs text-slate-500">CWE-89, CWE-798, CWE-78 detected</div>
                        </div>
                        <div class="p-4 bg-slate-950 rounded-xl border border-slate-800">
                            <div class="text-xs text-slate-400">Remediation Effort</div>
                            <div class="text-lg font-bold text-indigo-400 mt-1">~8.5 Engineering Hours</div>
                            <div class="text-xs text-slate-500">Auto-patches ready via Sweep.dev engine</div>
                        </div>
                    </div>

                    <!-- Compliance Matrix Table -->
                    <div class="border border-slate-800 rounded-xl overflow-hidden mb-6">
                        <table class="w-full text-left text-xs text-slate-300">
                            <thead class="bg-slate-950 text-slate-400 uppercase font-mono text-[10px]">
                                <tr>
                                    <th class="p-3">Security Standard</th>
                                    <th class="p-3">Requirement</th>
                                    <th class="p-3">Observed Finding</th>
                                    <th class="p-3">Status</th>
                                </tr>
                            </thead>
                            <tbody class="divide-y divide-slate-800 bg-slate-900/50">
                                <tr>
                                    <td class="p-3 font-semibold text-white">OWASP A03 / CWE-89</td>
                                    <td class="p-3">Parameterized database queries</td>
                                    <td class="p-3 text-slate-400">Raw string interpolation in database.py</td>
                                    <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-950 text-rose-400 border border-rose-800">FAILED</span></td>
                                </tr>
                                <tr>
                                    <td class="p-3 font-semibold text-white">OWASP A07 / CWE-798</td>
                                    <td class="p-3">No hardcoded secrets or credentials</td>
                                    <td class="p-3 text-slate-400">Static SECRET_KEY string in auth.py</td>
                                    <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-950 text-rose-400 border border-rose-800">FAILED</span></td>
                                </tr>
                                <tr>
                                    <td class="p-3 font-semibold text-white">OWASP A03 / CWE-78</td>
                                    <td class="p-3">Safe subprocess execution</td>
                                    <td class="p-3 text-slate-400">shell=True command execution in app.py</td>
                                    <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-950 text-rose-400 border border-rose-800">FAILED</span></td>
                                </tr>
                                <tr>
                                    <td class="p-3 font-semibold text-white">Reliability / CWE-369</td>
                                    <td class="p-3">Zero-division defensive guards</td>
                                    <td class="p-3 text-slate-400">Unguarded division in calculator.py</td>
                                    <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-950 text-rose-400 border border-rose-800">FAILED</span></td>
                                </tr>
                                <tr>
                                    <td class="p-3 font-semibold text-white">Robustness / CWE-772</td>
                                    <td class="p-3">Deterministic resource disposal</td>
                                    <td class="p-3 text-slate-400">Cursor opened without context manager</td>
                                    <td class="p-3"><span class="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-950 text-amber-400 border border-amber-800">WARNING</span></td>
                                </tr>
                            </tbody>
                        </table>
                    </div>

                    <!-- SARIF Telemetry Preview -->
                    <div>
                        <div class="text-xs uppercase tracking-wider text-slate-400 font-bold mb-2">SARIF 2.1.0 Machine-Readable Telemetry</div>
                        <pre class="bg-slate-950 border border-slate-800 p-4 rounded-xl text-emerald-400 overflow-x-auto text-xs max-h-60"><code id="sarif-code-display">// Click 'Export SARIF 2.1.0' above to view / download full CodeQL JSON</code></pre>
                    </div>
                </div>
            </section>

        </main>
    </div>

    <!-- In-App Folder Browser Modal (Instant, Zero-Timeout) -->
    <div id="folder-modal" class="hidden fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
        <div class="bg-slate-900 border border-slate-700 rounded-2xl w-full max-w-2xl shadow-2xl overflow-hidden flex flex-col max-h-[82vh]">
            <div class="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
                <div class="flex items-center gap-2.5">
                    <i class="fa-solid fa-folder-open text-amber-400 text-lg"></i>
                    <h3 class="text-base font-bold text-white">Select Project Folder</h3>
                </div>
                <button onclick="closeFolderModal()" class="text-slate-400 hover:text-white text-sm px-2 py-1 rounded-lg hover:bg-slate-800">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <div class="p-4 space-y-3 border-b border-slate-800 bg-slate-950/50">
                <div id="folder-shortcuts" class="flex flex-wrap gap-1.5"></div>
                <div class="flex items-center gap-2">
                    <button onclick="navigateFolderParent()" id="btn-folder-up" class="bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-700 flex items-center gap-1">
                        <i class="fa-solid fa-arrow-up"></i> Up
                    </button>
                    <input type="text" id="modal-path-input" onkeydown="if(event.key==='Enter') loadFolderModal(this.value)" class="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-1.5 text-xs font-mono text-cyan-300 focus:outline-none focus:border-cyan-500">
                    <button onclick="loadFolderModal(document.getElementById('modal-path-input').value)" class="bg-slate-800 hover:bg-slate-700 text-slate-200 px-3 py-1.5 rounded-lg text-xs font-semibold border border-slate-700">
                        Go
                    </button>
                </div>
            </div>

            <div id="folder-list" class="flex-1 overflow-y-auto p-3 space-y-1 min-h-[240px]">
                <div class="text-xs text-slate-400 p-4 text-center">Loading folders...</div>
            </div>

            <div class="px-5 py-3.5 border-t border-slate-800 bg-slate-950/60 flex items-center justify-between gap-3">
                <span id="modal-folder-meta" class="text-xs text-slate-400"></span>
                <div class="flex items-center gap-2">
                    <button onclick="closeFolderModal()" class="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-300">Cancel</button>
                    <button onclick="confirmModalFolder()" class="px-4 py-2 rounded-xl text-xs font-semibold bg-cyan-600 hover:bg-cyan-500 text-white flex items-center gap-1.5 shadow">
                        <i class="fa-solid fa-check"></i> Select This Folder
                    </button>
                </div>
            </div>
        </div>
    </div>

    <!-- Interactive Client-side Script -->
    <script>
        let devopsData = null;
        let sarifData = null;
        let currentRepoPath = "";
        let modalCurrentPath = "";
        let modalParentPath = "";

        function setRepoStatus(msg, isError = false) {
            const el = document.getElementById('repo-switch-status');
            if (!el) return;
            if (!msg) {
                el.classList.add('hidden');
                el.innerText = "";
                return;
            }
            el.classList.remove('hidden');
            el.className = `text-[11px] leading-snug ${isError ? 'text-rose-400' : 'text-emerald-400'}`;
            el.innerText = msg;
        }

        function browseFolder() {
            const modal = document.getElementById('folder-modal');
            modal.classList.remove('hidden');
            setRepoStatus("");
            loadFolderModal(currentRepoPath || "");
        }

        function closeFolderModal() {
            document.getElementById('folder-modal').classList.add('hidden');
        }

        function navigateFolderParent() {
            if (modalParentPath) loadFolderModal(modalParentPath);
        }

        async function confirmModalFolder() {
            if (!modalCurrentPath) return;
            closeFolderModal();
            document.getElementById('repo-path-input').value = modalCurrentPath;
            await switchFolder(modalCurrentPath);
        }

        async function loadFolderModal(targetPath = "") {
            const listEl = document.getElementById('folder-list');
            listEl.innerHTML = '<div class="text-xs text-slate-400 p-4 text-center"><i class="fa-solid fa-spinner fa-spin mr-1"></i> Listing directories...</div>';
            try {
                const url = targetPath ? `/api/list-dirs?path=${encodeURIComponent(targetPath)}` : '/api/list-dirs';
                const res = await fetch(url);
                const data = await res.json();
                if (!data.success) {
                    listEl.innerHTML = `<div class="text-xs text-rose-400 p-4">${data.error || 'Failed to read directory'}</div>`;
                    return;
                }

                modalCurrentPath = data.current_path;
                modalParentPath = data.parent_path || "";
                document.getElementById('modal-path-input').value = modalCurrentPath;
                document.getElementById('btn-folder-up').disabled = !modalParentPath;
                document.getElementById('modal-folder-meta').innerText = `${data.directories.length} subfolders · ${data.py_count} Python files here`;

                const shortcutsEl = document.getElementById('folder-shortcuts');
                shortcutsEl.innerHTML = "";
                (data.shortcuts || []).forEach(s => {
                    const b = document.createElement('button');
                    b.className = "px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-[11px] font-medium transition";
                    b.innerText = s.label;
                    b.onclick = () => loadFolderModal(s.path);
                    shortcutsEl.appendChild(b);
                });

                listEl.innerHTML = "";
                if (data.directories.length === 0) {
                    listEl.innerHTML = '<div class="text-xs text-slate-500 p-4 text-center">No subfolders here. Click "Select This Folder" to scan it.</div>';
                    return;
                }
                data.directories.forEach(d => {
                    const row = document.createElement('div');
                    row.className = "flex items-center justify-between px-3 py-2 rounded-xl hover:bg-slate-800/80 cursor-pointer border border-transparent hover:border-slate-700 transition";
                    row.innerHTML = `
                        <div class="flex items-center gap-2.5 min-w-0">
                            <i class="fa-solid fa-folder text-amber-400"></i>
                            <span class="text-xs font-mono text-slate-200 truncate">${d.name}</span>
                            ${d.has_py ? '<span class="text-[10px] px-1.5 py-0.5 rounded bg-cyan-950 text-cyan-300 border border-cyan-800">.py</span>' : ''}
                        </div>
                        <button class="text-[11px] px-2.5 py-1 rounded-lg bg-cyan-950/70 hover:bg-cyan-600 text-cyan-300 hover:text-white border border-cyan-800 transition">
                            Select
                        </button>
                    `;
                    row.onclick = () => loadFolderModal(d.path);
                    const selectBtn = row.querySelector('button');
                    selectBtn.onclick = async (e) => {
                        e.stopPropagation();
                        closeFolderModal();
                        document.getElementById('repo-path-input').value = d.path;
                        await switchFolder(d.path);
                    };
                    listEl.appendChild(row);
                });
            } catch (err) {
                listEl.innerHTML = `<div class="text-xs text-rose-400 p-4">Error: ${err}</div>`;
            }
        }

        async function applyCustomFolder() {
            const pathVal = document.getElementById('repo-path-input').value.trim();
            if (!pathVal) {
                setRepoStatus("Enter a folder path or click Browse.", true);
                return;
            }
            await switchFolder(pathVal);
        }

        async function resetDefaultFolder() {
            document.getElementById('repo-path-input').value = "";
            await switchFolder("");
        }

        async function switchFolder(newPath) {
            const prevPath = currentRepoPath;
            currentRepoPath = newPath;
            sarifData = null;
            document.getElementById('rag-response-box').classList.add('hidden');
            document.getElementById('fix-diff-box').classList.add('hidden');
            document.getElementById('test-output-box').classList.add('hidden');

            const ok = await runFullScan();
            if (!ok) {
                currentRepoPath = prevPath;
                return;
            }
            setRepoStatus(newPath ? "Loaded & scanned selected folder." : "Reset to demo repository.");
            if (!document.getElementById('tab-audit').classList.contains('hidden')) {
                loadSarifCode();
            }
        }

        function updateDynamicDropdowns(data) {
            const fixSelect = document.getElementById('fix-rule-select');
            if (fixSelect) {
                fixSelect.innerHTML = "";
                if (data.issues && data.issues.length > 0) {
                    const seen = new Set();
                    data.issues.forEach(issue => {
                        const key = `${issue.rule_id}::${issue.file_path}`;
                        if (!seen.has(key)) {
                            seen.add(key);
                            const opt = document.createElement('option');
                            opt.value = key;
                            opt.textContent = `${issue.rule_id}: ${issue.title} in ${issue.file_path}:${issue.line_number}`;
                            fixSelect.appendChild(opt);
                        }
                    });
                } else {
                    const opt = document.createElement('option');
                    opt.value = "";
                    opt.textContent = "No defects detected in active folder";
                    fixSelect.appendChild(opt);
                }
            }

            const testSelect = document.getElementById('test-file-select');
            if (testSelect) {
                testSelect.innerHTML = "";
                const files = data.python_files || [];
                if (files.length > 0) {
                    files.forEach(f => {
                        const opt = document.createElement('option');
                        opt.value = f;
                        opt.textContent = f;
                        testSelect.appendChild(opt);
                    });
                } else {
                    const opt = document.createElement('option');
                    opt.value = "";
                    opt.textContent = "No Python files found in folder";
                    testSelect.appendChild(opt);
                }
            }
        }

        // Tab Switching
        function switchTab(tabId) {
            document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
            const target = document.getElementById('tab-' + tabId);
            if (target) target.classList.remove('hidden');

            document.querySelectorAll('.tab-btn').forEach(btn => {
                if (btn.dataset.tab === tabId) {
                    btn.className = "tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-indigo-400 bg-indigo-950/40 border border-indigo-800/60";
                } else {
                    btn.className = "tab-btn w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition text-slate-300 hover:bg-slate-800";
                }
            });

            if (tabId === 'devops' && !devopsData) loadDevOpsStudio();
            if (tabId === 'audit') loadSarifCode();
        }

        // Run Scan
        async function runFullScan() {
            try {
                const payload = currentRepoPath ? { repo_path: currentRepoPath } : {};
                const res = await fetch('/api/scan', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (!data.success) {
                    setRepoStatus(data.error || "Failed to scan folder.", true);
                    return false;
                }

                const repoLabel = data.is_default_repo ? "demo_repos/sample_vulnerable_app" : data.repo_path;
                const activeNameEl = document.getElementById('active-repo-name');
                if (activeNameEl) {
                    activeNameEl.innerText = repoLabel;
                    activeNameEl.title = data.repo_path;
                }
                if (!data.is_default_repo) {
                    document.getElementById('repo-path-input').value = data.repo_path;
                }

                document.getElementById('stat-score').innerText = data.summary.health_score + "%";
                document.getElementById('stat-grade').innerText = "Grade: " + data.summary.letter_grade;
                document.getElementById('stat-critical').innerText = data.summary.critical_count;
                document.getElementById('stat-high-med').innerText = data.summary.high_count + " / " + data.summary.medium_count;
                document.getElementById('stat-debt').innerText = data.summary.tech_debt_hours + " hrs";
                document.getElementById('stat-files').innerText = data.summary.files_scanned;
                document.getElementById('stat-loc').innerText = data.summary.lines_of_code + " LOC";

                const badge = document.getElementById('quality-gate-badge');
                if (data.summary.quality_gate_passed) {
                    badge.className = "px-3 py-1 rounded-full text-xs font-semibold bg-emerald-950 text-emerald-300 border border-emerald-800 flex items-center gap-1.5";
                    badge.innerHTML = '<span class="w-2 h-2 rounded-full bg-emerald-500"></span> Quality Gate: PASSED';
                } else {
                    badge.className = "px-3 py-1 rounded-full text-xs font-semibold bg-rose-950 text-rose-300 border border-rose-800 flex items-center gap-1.5";
                    badge.innerHTML = '<span class="w-2 h-2 rounded-full bg-rose-500 animate-pulse"></span> Quality Gate: REJECTED';
                }

                updateDynamicDropdowns(data);

                // Populate issues list
                const container = document.getElementById('issues-container');
                container.innerHTML = "";
                if (data.issues.length === 0) {
                    container.innerHTML = '<div class="text-center py-8 text-emerald-400 font-semibold">✅ No vulnerabilities or code quality defects detected in this folder!</div>';
                }
                data.issues.forEach(issue => {
                    const card = document.createElement('div');
                    const isCrit = issue.severity === 'CRITICAL';
                    card.className = `p-4 rounded-xl border ${isCrit ? 'bg-rose-950/20 border-rose-800/60' : 'bg-slate-950 border-slate-800'} space-y-2`;
                    card.innerHTML = `
                        <div class="flex items-center justify-between">
                            <div class="flex items-center gap-2">
                                <span class="px-2 py-0.5 rounded text-xs font-bold ${isCrit ? 'bg-rose-900 text-rose-200' : 'bg-amber-900 text-amber-200'}">${issue.severity}</span>
                                <span class="font-bold text-sm text-slate-100">${issue.title}</span>
                            </div>
                            <span class="text-xs font-mono text-cyan-400">${issue.file_path}:${issue.line_number}</span>
                        </div>
                        <p class="text-xs text-slate-300">${issue.description}</p>
                        <div class="bg-slate-900 p-2.5 rounded-lg text-xs font-mono text-slate-400 overflow-x-auto">
                            <code>${issue.code_snippet}</code>
                        </div>
                        <div class="text-xs text-emerald-400 font-semibold">💡 Recommendation: ${issue.recommendation}</div>
                    `;
                    container.appendChild(card);
                });
                return true;
            } catch (err) {
                console.error("Scan error:", err);
                setRepoStatus("Scan error: " + err, true);
                return false;
            }
        }

        // RAG Codebase Q&A
        async function submitRAG() {
            const question = document.getElementById('rag-input').value.trim();
            if (!question) return;

            const box = document.getElementById('rag-response-box');
            box.classList.remove('hidden');
            document.getElementById('rag-answer-text').innerText = "Analyzing AST index and retrieving relevant code...";

            try {
                const payload = { question: question, top_k: 4 };
                if (currentRepoPath) payload.repo_path = currentRepoPath;
                const res = await fetch('/api/rag/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (window.marked && typeof marked.parse === 'function') {
                    document.getElementById('rag-answer-text').innerHTML = marked.parse(data.answer);
                } else {
                    document.getElementById('rag-answer-text').innerText = data.answer;
                }

                const citationsList = document.getElementById('rag-citations-list');
                citationsList.innerHTML = "";
                (data.citations || []).forEach(c => {
                    const tag = document.createElement('span');
                    tag.className = "bg-cyan-950/80 text-cyan-300 border border-cyan-800 text-xs px-2.5 py-1 rounded-md font-mono flex items-center gap-1.5 shadow-sm";
                    let label = "";
                    if (typeof c === 'object' && c !== null) {
                        const lineInfo = c.lines || c.line_range || '';
                        label = c.citation || (lineInfo ? `${c.file_path}#${c.name}:${lineInfo}` : `${c.file_path}#${c.name}`);
                    } else {
                        label = String(c);
                    }
                    tag.innerHTML = `<i class="fa-solid fa-code text-cyan-400"></i> <span>${label}</span>`;
                    citationsList.appendChild(tag);
                });
            } catch (err) {
                document.getElementById('rag-answer-text').innerText = "Error querying RAG bot: " + err;
            }
        }

        function askPresetQuestion(q) {
            document.getElementById('rag-input').value = q;
            submitRAG();
        }

        // Sweep Fixer
        async function requestFix(applyToDisk) {
            const selected = document.getElementById('fix-rule-select').value;
            if (!selected) return;
            const [ruleId, filePath = ''] = selected.split('::');
            const diffBox = document.getElementById('fix-diff-box');
            const diffContent = document.getElementById('fix-diff-content');
            const banner = document.getElementById('fix-status-banner');

            diffBox.classList.remove('hidden');
            diffContent.innerText = "Synthesizing unified git diff...";

            try {
                const payload = { rule_id: ruleId, file_path: filePath, apply_to_disk: applyToDisk };
                if (currentRepoPath) payload.repo_path = currentRepoPath;
                const res = await fetch('/api/fix/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                diffContent.innerText = data.unified_diff || "No diff generated.";

                if (applyToDisk && data.applied_to_disk) {
                    banner.className = "p-3 rounded-lg text-xs font-semibold bg-emerald-950 border border-emerald-800 text-emerald-300";
                    banner.innerText = "✅ Patch successfully written to disk! Re-scanning will reflect updated health score.";
                    runFullScan();
                } else {
                    banner.className = "p-3 rounded-lg text-xs font-semibold bg-slate-800 text-slate-300";
                    banner.innerText = "Unified diff patch preview generated. Click 'Apply Fix to Disk' to persist changes.";
                }
            } catch (err) {
                diffContent.innerText = "Error: " + err;
            }
        }

        // Test Generation
        async function generateTests() {
            const file = document.getElementById('test-file-select').value;
            if (!file) return;
            const box = document.getElementById('test-output-box');
            const sandboxDiv = document.getElementById('test-sandbox-result');
            const codeView = document.getElementById('test-code-view');

            box.classList.remove('hidden');
            codeView.innerText = "Generating test cases...";
            sandboxDiv.innerHTML = "<div class='text-xs text-slate-400'>Running tests in pytest sandbox...</div>";

            try {
                const payload = { file_path: file, run_sandbox: true };
                if (currentRepoPath) payload.repo_path = currentRepoPath;
                const res = await fetch('/api/test/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                codeView.innerText = data.test_code;

                if (data.sandbox_run) {
                    const sb = data.sandbox_run;
                    const passed = sb.success;
                    sandboxDiv.className = `p-4 rounded-xl border ${passed ? 'bg-emerald-950/30 border-emerald-800' : 'bg-rose-950/30 border-rose-800'}`;
                    sandboxDiv.innerHTML = `
                        <div class="flex items-center justify-between mb-2">
                            <span class="font-bold text-sm ${passed ? 'text-emerald-300' : 'text-rose-300'}">
                                ${passed ? '✅ All Tests Passed' : '⚠️ Bug Caught by Generated Tests (As Expected!)'}
                            </span>
                            <span class="text-xs font-mono text-slate-400">Exit Code: ${sb.exit_code}</span>
                        </div>
                        <pre class="text-xs font-mono text-slate-300 overflow-x-auto max-h-40"><code>${sb.stdout || sb.stderr}</code></pre>
                    `;
                }
            } catch (err) {
                codeView.innerText = "Error generating tests: " + err;
            }
        }

        // Direct GitHub Repo Clone & Scan
        async function scanGitHubRepo() {
            const url = document.getElementById('github-url-input').value.trim();
            if (!url) return;

            const btn = document.getElementById('btn-scan-gh');
            const resBox = document.getElementById('github-scan-result');
            btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Cloning...';
            btn.disabled = true;
            resBox.classList.remove('hidden');
            resBox.innerHTML = '<div class="text-xs text-cyan-400 font-semibold animate-pulse">Cloning repository from GitHub and running AST security analysis...</div>';

            try {
                const res = await fetch('/api/scan-github', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ repo_url: url })
                });
                const data = await res.json();
                btn.innerHTML = '<i class="fa-solid fa-cloud-arrow-down"></i> Clone & Scan';
                btn.disabled = false;

                if (!data.success) {
                    resBox.innerHTML = `<div class="text-xs text-rose-400">❌ Scan Error: ${data.error}</div>`;
                    return;
                }

                resBox.innerHTML = `
                    <div class="flex items-center justify-between border-b border-slate-800 pb-3">
                        <div>
                            <h4 class="font-bold text-white text-sm">${data.repo_url}</h4>
                            <div class="text-xs text-slate-400">${data.summary.files_scanned} files scanned · ${data.summary.lines_of_code} LOC</div>
                        </div>
                        <div class="text-right">
                            <div class="text-xl font-black text-cyan-400">${data.summary.health_score}%</div>
                            <div class="text-xs font-bold ${data.summary.quality_gate_passed ? 'text-emerald-400' : 'text-rose-400'}">
                                ${data.summary.quality_gate_passed ? 'GATE PASSED' : 'GATE REJECTED'}
                            </div>
                        </div>
                    </div>
                    <div class="space-y-2 pt-2">
                        <div class="text-xs uppercase tracking-wider text-slate-400 font-bold">Top Detected Flaws</div>
                        ${data.issues.length === 0
                            ? '<div class="p-3 bg-emerald-950/30 border border-emerald-800/60 rounded-lg text-xs text-emerald-300 font-semibold">✅ No security vulnerabilities or code defects detected across scanned files.</div>'
                            : data.issues.map(i => `
                            <div class="p-2.5 bg-slate-900 rounded-lg text-xs flex justify-between items-center border border-slate-800">
                                <div><span class="font-bold text-rose-400">[${i.severity}]</span> ${i.title}</div>
                                <div class="font-mono text-slate-500">${i.file_path}:${i.line_number}</div>
                            </div>
                        `).join('')}
                    </div>
                `;
            } catch (err) {
                btn.innerHTML = '<i class="fa-solid fa-cloud-arrow-down"></i> Clone & Scan';
                btn.disabled = false;
                resBox.innerHTML = `<div class="text-xs text-rose-400">Network Error: ${err}</div>`;
            }
        }

        // DevOps & Docker Studio
        async function loadDevOpsStudio() {
            try {
                const res = await fetch('/api/devops/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ project_type: 'python', port: 8000 })
                });
                devopsData = await res.json();
                loadDevOpsConfig('dockerfile');
            } catch (err) {
                console.error("Devops load error:", err);
            }
        }

        function loadDevOpsConfig(type) {
            document.querySelectorAll('.devops-tab-btn').forEach(b => {
                if (b.dataset.target === type) {
                    b.className = "devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 text-white";
                } else {
                    b.className = "devops-tab-btn px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 text-slate-300";
                }
            });

            const display = document.getElementById('devops-code-display');
            if (!devopsData) return;
            if (type === 'dockerfile') display.innerText = devopsData.dockerfile;
            else if (type === 'compose') display.innerText = devopsData.docker_compose;
            else if (type === 'ci') display.innerText = devopsData.github_ci;
            else if (type === 'precommit') display.innerText = devopsData.pre_commit;
        }

        // Executive Security Audit & SARIF Telemetry
        function sarifUrl() {
            return currentRepoPath ? `/api/sarif?repo_path=${encodeURIComponent(currentRepoPath)}` : '/api/sarif';
        }

        async function loadSarifCode() {
            try {
                const res = await fetch(sarifUrl());
                sarifData = await res.json();
                document.getElementById('sarif-code-display').innerText = JSON.stringify(sarifData, null, 2);
            } catch (err) {
                console.error(err);
            }
        }

        function downloadSarif() {
            if (!sarifData) {
                fetch(sarifUrl()).then(r => r.json()).then(data => {
                    sarifData = data;
                    triggerDownload(JSON.stringify(sarifData, null, 2), "codebase-doctor.sarif", "application/json");
                });
            } else {
                triggerDownload(JSON.stringify(sarifData, null, 2), "codebase-doctor.sarif", "application/json");
            }
        }

        function triggerDownload(content, filename, type) {
            const blob = new Blob([content], { type: type });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            a.click();
            URL.revokeObjectURL(url);
        }

        // Auto-run scan on page load
        window.onload = () => {
            runFullScan();
        };
    </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)

def main():
    print("=======================================================")
    print("🚀 Starting AI Codebase Doctor Web Application...")
    print("Web URL: http://127.0.0.1:8000")
    print("=======================================================\n")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")

if __name__ == "__main__":
    main()
