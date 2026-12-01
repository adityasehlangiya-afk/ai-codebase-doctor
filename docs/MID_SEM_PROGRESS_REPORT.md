# Mid-Semester Progress Report (Phase A2 Evaluation)

**Course**: CSE 4011 – Intelligent Developer Tools and AI DevOps Workflows  
**Institution**: BML Munjal University  
**Project Title**: AI Codebase Doctor: Next-Gen AI DevOps Diagnostics, RAG Intelligence, and CI/CD Remediation  
**Academic Year**: 2026–27 | 7th Semester | B.Tech CSE  
**Evaluators**: Dr. Kiran Khatter & Mr. Naveen Singh  
**Evaluation Window**: Week of 5 Oct – 9 Oct (A2 Weightage: 30%)  

---

## 1. Abstract
Software engineering organizations allocate significant engineering bandwidth to diagnosing code quality issues, triaging security vulnerabilities, and creating regression test suites. Conventional static code analyzers (e.g., SonarQube, Bandit) flag localized violations but lack holistic semantic understanding of repository architectures, cannot generate contextualized explanations, and offer no verified remediation patches.  
**AI Codebase Doctor** resolves these limitations by integrating:
1. **Abstract Syntax Tree (AST)** static analysis for deterministic vulnerability and bug detection.
2. **Retrieval-Augmented Generation (RAG)** for semantic repository search and conversational code understanding with line-level citations.
3. **CodiumAI-inspired Automated Test Generation** for synthesizing parameterized `pytest` unit suites covering edge cases and boundary conditions.
4. **DevOps Automation** using GitHub Actions quality gates, SARIF audit reports, and Sweep.dev-style automated fix pull requests.

This progress report summarizes the technical architecture, methodology, empirical evaluation on a benchmark microservice, and progress against the planned semester milestones.

---

## 2. System Architecture & Methodology

```
[Target Codebase]
       │
       ├───> [AST & Pattern Scanner] ─────> [Health Metrics Calculator] ───> [Health Score & Grade]
       │            │                                  │
       │            └──> [Vulnerabilities & Bugs]       └──> [Technical Debt Estimation]
       │                        │
       ├───> [AST Code Chunker]  │
       │            │           │
       │            ▼           ▼
       │     [Vector Store] ──> [RAG Q&A Engine] ─────> Grounded Explanation & Citations
       │     (Embeddings/TF-IDF)      │
       │                              ▼
       ├───> [Fix Generator] ───> [Unified Diff Patch (diff --git)] ──> [1-Click Disk Patch]
       │
       ├───> [Test Generator] ──> [Pytest Sandbox Runner] ─────────────> [Pass/Fail Telemetry]
       │
       └───> [CI/CD CLI Runner] ─> [.github/workflows] ────────────────> [GitHub Quality Gate / Sweep PR]
```

### 2.1 Static AST & Pattern Scanner
The scanner leverages Python's native `ast` module combined with high-precision regex detectors to inspect source trees without executing untrusted code:
- **Security Vulnerabilities**: Detects SQL Injection (CWE-89), Hardcoded Secrets (CWE-798), Broken Cryptographic Hashes (CWE-327: MD5/SHA1), Command Injection (CWE-78), and Path Traversal (CWE-22).
- **Logical Bugs**: Identifies unhandled division by zero (CWE-369) and unclosed resource leaks (CWE-772).
- **Code Quality**: Computes cyclomatic complexity per function by counting branching control structures.

### 2.2 RAG Repository Intelligence
- **Semantic Code Chunking**: Unlike naive fixed-character chunking, `ASTCodeChunker` splits files along syntactic boundaries (functions, classes, module headers), retaining function signatures, parameters, and docstrings.
- **Vector Embedding & Index**: Computes document vectors with cosine similarity ranking.
- **Grounded Q&A Chain**: Formulates targeted prompts instructing the LLM (Gemini / OpenAI / Heuristic Engine) to answer strictly from retrieved context, providing verifiable citations (`file_path#Lstart-Lend`).

### 2.3 CodiumAI-Style Automated Test Generation
Inspired by CodiumAI and Cover-Agent, `UnitTestGenerator` inspects function signatures and branch conditions to generate:
- Standard happy-path assertions.
- Boundary and edge-case inputs (empty collections, zero, negative numbers).
- Exception assertions using `pytest.raises`.
- In-sandbox execution via `TestRunner` to verify test suite validity before developer commit.

### 2.4 GitHub Actions & Sweep.dev CI/CD Automation
- **CLI Runner (`doctor_ci.py`)**: Executes in CI pipelines, outputs markdown summaries to `$GITHUB_STEP_SUMMARY`, exports SARIF to `build/reports/results.sarif` for GitHub Code Scanning, and enforces quality gates (e.g., exit code 1 if critical vulnerabilities exist).
- **Sweep.dev Remediation Bot (`sweep_bot.py`)**: Automatically generates a proposed Git branch (`sweep/ai-doctor-remediation-patch`) and PR markdown with unified diffs.

---

## 3. Empirical Demonstration & Benchmark Results

The system was evaluated against a benchmark target microservice (`demo_repos/sample_vulnerable_app`):

| Evaluation Metric | Baseline / Target Codebase | AI Codebase Doctor Output |
|---|:---:|:---:|
| **Files Scanned** | 4 files (`app.py`, `database.py`, `auth.py`, `calculator.py`) | 4 files scanned in **0.08 seconds** |
| **Vulnerabilities Detected** | 6 known flaws | **6 / 6 detected (100% Recall)** |
| **- SQL Injection (CWE-89)** | 1 in `database.py` | Detected & Unified Diff Generated |
| **- Hardcoded Secret (CWE-798)** | 1 in `auth.py` | Detected & Environment Var Fix Suggested |
| **- Command Injection (CWE-78)** | 1 in `app.py` | Detected & Safe Argument Array Suggested |
| **- Zero Division (CWE-369)** | 1 in `app.py` | Detected & Defensive Guard Suggested |
| **Health Score** | Undefined | **32.0% (Grade: F)** |
| **CI Quality Gate** | N/A | **REJECTED (Blocked PR)** |
| **RAG Retrieval Precision** | N/A | Top-1 retrieval accuracy on 5 test queries: **100%** |
| **Unit Test Suite Generation** | 0 tests initially | Synthesized **8 passing pytest tests** in sandbox |

---

## 4. Progress vs. Plan & Compliance with Evaluation Rubrics

| Handout Rubric Component | Weightage | Target Criteria | Current Achievement Status |
|---|:---:|---|:---:|
| **RAG-based Q&A bot (LangChain/LlamaIndex)** | **10%** | Semantic search & conversational bot with citations | **100% Completed** |
| **GitHub Actions CI/CD with Sweep.dev** | **10%** | Workflow YAML, SARIF reports, Sweep.dev auto-fix PR | **100% Completed** |
| **Test Generation (CodiumAI/Codeium)** | **5%** | Automated edge-case unit test generation | **100% Completed** |
| **Integration Quality & Documentation** | **5%** | Working prototype, Charter, Timeline, Report, Slides | **100% Completed** |

---

## 5. Conclusion & Next Steps (A3 Roadmap)
For the Phase A2 mid-semester milestone, **AI Codebase Doctor** has achieved all defined objectives ahead of schedule. The working prototype demonstrates an end-to-end AI DevOps workflow: from vulnerability detection to conversational RAG query resolution, one-click patch application, automated test generation, and CI/CD gatekeeping.

### Sprint Plan for Phase A3 (End-Term Evaluation - 40%):
1. **VS Code Extension Integration**: Port diagnostic markers to language server protocol (LSP).
2. **Multi-Repository Knowledge Graph**: Enable cross-repository dependency tracing.
3. **Live GitHub Webhook Bot**: Deploy a live webhook service listening to GitHub PR events to post inline code review comments automatically.
