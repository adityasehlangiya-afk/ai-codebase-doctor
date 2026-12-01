# 🩺 AI Codebase Doctor

> **Next-Generation AI-Augmented Codebase Diagnostics, RAG Repository Intelligence, and Autonomous DevOps CI/CD Remediation.**  
> *Developed for BMU CSE 4011: Intelligent Developer Tools and AI DevOps Workflows (Academic Year 2026–27)*

---

## 🌟 Overview & Key Capabilities

**AI Codebase Doctor** is an end-to-end AI DevOps platform designed to transform software quality, security, and developer productivity:
1. **Deterministic Static AST & Vulnerability Scanner**:
   - Detects OWASP Top 10 security vulnerabilities (SQL Injection CWE-89, Hardcoded Secrets CWE-798, Weak Cryptography CWE-327, Command Injection CWE-78, Path Traversal CWE-22).
   - Identifies algorithmic and runtime defects (ZeroDivisionError CWE-369, unclosed database cursors CWE-772).
   - Computes overall **Health Score (0–100%)**, Letter Grade (**A+ to F**), and Technical Debt estimates.
2. **RAG-Powered Conversational Codebase Intelligence**:
   - AST-aware semantic chunking (functions, classes, modules).
   - Vector index with cosine similarity search.
   - Conversational Code Q&A with verifiable file and line citations (`file.py#L12-L24`).
3. **CodiumAI-Inspired Automated Test Generation**:
   - Synthesizes parameterized `pytest` unit test suites.
   - Covers happy paths, boundary conditions, edge cases, and exception handling.
   - Live in-sandbox execution runner with pass/fail telemetry.
4. **DevOps & CI/CD Automation (Sweep.dev & GitHub Actions)**:
   - Standalone CLI runner `doctor_ci.py` with strict Quality Gate enforcement.
   - SARIF 2.1.0 output for GitHub Security / CodeQL integration.
   - Automated Pull Request comment generator.
   - Sweep.dev-style automated fix PR synthesizer with unified git diffs (`diff --git`).
5. **Interactive Developer Dashboard (`app.py`)**:
   - Sleek, modern Streamlit UI with diagnostics, RAG chat, one-click patch application, test sandbox, and an embedded Mid-Sem presentation deck.

---

## 🚀 Quick Start Guide

### 1. Installation
Ensure Python 3.11+ is installed. Clone or navigate to the repository directory and install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Launch the Interactive Dashboard
Launch the Streamlit web control plane:
```bash
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

### 3. Run the CLI CI/CD Quality Gate Scanner
Test the automated CI scanner against the included sample vulnerable microservice:
```bash
python -m ai_codebase_doctor.cicd.doctor_ci --repo demo_repos/sample_vulnerable_app --quality-gate 75.0
```

---

## 📁 Repository Structure

```
idt project/
├── .github/
│   └── workflows/
│       └── codebase_doctor.yml        # Production GitHub Actions CI/CD workflow
├── ai_codebase_doctor/                # Core AI Codebase Doctor package
│   ├── __init__.py
│   ├── config.py                      # System configuration & thresholds
│   ├── scanner/                       # AST & Pattern scanning engine
│   │   ├── __init__.py
│   │   ├── rules.py                   # OWASP/CWE Rule Catalog & Issue models
│   │   ├── ast_analyzer.py            # Static AST parser & vulnerability detector
│   │   └── health_metrics.py          # 0-100 Health scoring & technical debt
│   ├── rag/                           # RAG Repository Intelligence
│   │   ├── __init__.py
│   │   ├── code_chunker.py            # AST-aware semantic chunking
│   │   ├── vector_store.py            # Embedding vector store & cosine search
│   │   ├── retriever.py               # Repository indexer & context builder
│   │   └── qa_bot.py                  # Grounded Q&A assistant with line citations
│   ├── fixer/                         # Contextual remediation & diffs
│   │   ├── __init__.py
│   │   └── fix_generator.py           # Unified diff patch synthesizer & patcher
│   ├── testing/                       # CodiumAI test generation engine
│   │   ├── __init__.py
│   │   ├── test_generator.py          # Pytest suite synthesizer (edge cases/bounds)
│   │   └── test_runner.py             # Pytest sandbox execution runner
│   ├── cicd/                          # DevOps automation & Sweep bot
│   │   ├── __init__.py
│   │   ├── doctor_ci.py               # CLI runner for GitHub Actions & SARIF
│   │   └── sweep_bot.py               # Sweep.dev automated PR generator
│   └── llm/                           # LLM abstraction layer
│       ├── __init__.py
│       └── provider.py                # Gemini, OpenAI, & Offline Heuristic Engine
├── demo_repos/
│   └── sample_vulnerable_app/         # Showcase microservice for live evaluations
│       ├── app.py                     # Command injection & path traversal
│       ├── database.py                # SQL injection & connection leak
│       ├── auth.py                    # Hardcoded secret & weak MD5 hash
│       ├── calculator.py              # Business logic & edge-case testing target
│       └── README.md
├── docs/                              # Academic Evaluation Deliverables (A2)
│   ├── PROJECT_CHARTER.md             # One-page Project Charter / Synopsis
│   ├── PROJECT_TIMELINE.md            # Progress vs. Plan Timeline
│   ├── MID_SEM_PROGRESS_REPORT.md     # 2-Page Mid-Sem Progress Report
│   └── MID_SEM_PRESENTATION_SLIDES.md # 10-Slide Deck + Speaker Notes + Viva Defense
├── app.py                             # Interactive Streamlit Web Dashboard
├── requirements.txt                   # Dependency manifest
└── README.md                          # Main project documentation
```

---

## 🎓 Academic Compliance (BMU CSE 4011 A2 Rubrics)

| A2 Evaluation Component | Weightage | AI Codebase Doctor Implementation | Status |
|---|:---:|---|:---:|
| **RAG-based Q&A bot (LangChain/LlamaIndex)** | **10%** | AST code chunking, vector indexing, semantic search, grounded Q&A with citations. | **Complete ✅** |
| **GitHub Actions CI/CD with Sweep.dev** | **10%** | `.github/workflows/codebase_doctor.yml`, `doctor_ci.py` SARIF exporter, Sweep PR bot. | **Complete ✅** |
| **Test Generation (CodiumAI/Codeium)** | **5%** | Parameterized `pytest` test generation with edge cases & sandbox runner. | **Complete ✅** |
| **Integration Quality & Documentation** | **5%** | Streamlit UI, Project Charter, Timeline, Mid-Sem Report, Presentation Slides. | **Complete ✅** |

---

## 🔒 Fail-Safe Live Evaluation Mode
AI Codebase Doctor includes a built-in **Offline Heuristic & Expert Engine**. If Wi-Fi is spotty or API rate limits occur during your evaluation, the entire platform continues to function at 100% fidelity without crashing or throwing errors. You can also configure your Google Gemini API key or OpenAI API key in the sidebar for live cloud LLM reasoning.
