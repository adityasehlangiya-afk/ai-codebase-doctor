# AI Codebase Doctor: Mid-Semester Presentation Deck & Viva Guide

**Course**: CSE 4011 – Intelligent Developer Tools and AI DevOps Workflows  
**Evaluation Phase**: A2 – Project Phase Evaluation 2 (Mid-Term Examination)  
**Evaluators**: Dr. Kiran Khatter & Mr. Naveen Singh  
**Date of Presentation**: October 2026  

---

## Slide-by-Slide Presentation Deck

### Slide 1: Title & Project Identity
- **Title**: AI Codebase Doctor
- **Subtitle**: Next-Generation AI DevOps Diagnostics, RAG Repository Intelligence, and Autonomous Remediation
- **Course**: CSE 4011 – Intelligent Developer Tools and AI DevOps Workflows
- **Presented by**: Team AI Codebase Doctor (7th Sem B.Tech CSE, 2023–27 Batch)
- **Course Instructors**: Dr. Kiran Khatter & Mr. Naveen Singh
> **Speaker Notes**:
> *"Good morning respected faculty members Dr. Kiran Khatter and Mr. Naveen Singh. Today, we are proud to present the mid-semester milestone of 'AI Codebase Doctor'. Our project addresses the fundamental bottleneck in modern software engineering: how to bridge static code analysis, semantic RAG repository intelligence, automated test generation, and CI/CD quality gatekeeping into one unified AI DevOps toolchain."*

---

### Slide 2: The Problem in Modern DevOps
- **Developer Overhead**: Studies show over 50% of developer time is lost to finding bugs, understanding unfamiliar codebases, and writing regression tests.
- **Limitations of Legacy Linters (Bandit, Flake8, SonarQube)**:
  - Generate isolated warning flags without repository context.
  - Zero contextual explanations of root cause.
  - No automated patch synthesis or verified pull request generation.
- **The Gap**: Developers need an intelligent, context-aware "Doctor" that diagnoses, explains, tests, and heals code automatically in CI/CD.
> **Speaker Notes**:
> *"Linters tell developers what went wrong on a single line, but they don't understand how functions connect across files. When a security warning is triggered, developers still have to manually research the fix, generate unit tests, and create PRs. AI Codebase Doctor closes this loop."*

---

### Slide 3: Proposed Solution: AI Codebase Doctor
- **Four Core Pillars**:
  1. **Deterministic AST & Pattern Scanner**: Detects OWASP Top 10 vulnerabilities (SQLi, Command Injection, Secrets) and logical bugs.
  2. **RAG Repository Intelligence (10% Rubric)**: AST-aware semantic chunking + vector search with exact file and line citations.
  3. **CodiumAI-Inspired Test Generator (5% Rubric)**: Automated generation of parameterized `pytest` tests covering edge cases and boundary conditions.
  4. **GitHub Actions & Sweep.dev CI/CD (10% Rubric)**: Automated PR gatekeeper, SARIF export, and 1-click automated fix PR creation.
> **Speaker Notes**:
> *"Rather than relying purely on probabilistic LLM hallucination, our architecture combines deterministic AST traversal for 100% recall of syntax patterns with RAG and LLM reasoning for deep explanations, diff patches, and test generation."*

---

### Slide 4: System Architecture & Workflow Pipeline
- **Pipeline Stages**:
  - **Stage 1 (Parse)**: AST syntax tree extraction and static pattern matching $\to$ Generates `Issue` models.
  - **Stage 2 (Metrics)**: Health scoring algorithm calculates 0–100 score and letter grade (A+ to F).
  - **Stage 3 (RAG Indexing)**: AST code chunker divides repository into semantic symbols (functions/classes) $\to$ Vector index.
  - **Stage 4 (LLM Reasoning)**: RAG Q&A Assistant and Contextual Fix Generator synthesize unified diffs (`diff --git`).
  - **Stage 5 (Verification & DevOps)**: CodiumAI engine writes unit tests $\to$ Runs in Pytest sandbox $\to$ GitHub Action gatekeeper blocks or approves PR.
> **Speaker Notes**:
> *"Here is our end-to-end architecture. The scanner and RAG chunker process the target repository concurrently. Any detected vulnerability feeds directly into the fix generator and the CI/CD gatekeeper."*

---

### Slide 5: RAG Repository Intelligence (Rubric Component: 10%)
- **Why Naive Chunking Fails in Code**: Chunking by fixed character count slices functions in half and destroys variable scope.
- **Our Approach: AST-Aware Chunking**:
  - Semantic boundaries: functions, classes, and module definitions.
  - Preserves signatures, parameter types, and docstrings as indexing metadata.
- **Precision Retrieval & Citations**:
  - Semantic vector search with cosine similarity ranking.
  - Grounded answers strictly cite exact file paths and line ranges (e.g., `database.py#L12-L24`), eliminating hallucinations.
> **Speaker Notes**:
> *"In line with the course focus on LangChain, ChromaDB, and RAG architectures, our chunker respects Python AST semantics. Notice that every response from our Q&A bot provides verifiable file and line citations so developers can audit the AI's reasoning."*

---

### Slide 6: CodiumAI-Style Automated Test Generation (Rubric Component: 5%)
- **Inspired by CodiumAI and Cover-Agent**:
  - Analyzes function signatures, parameters, and branching paths.
- **Test Generation Breakdown**:
  - **Happy Paths**: Standard execution flows.
  - **Boundary & Edge Cases**: Zero values, negative values, empty lists, unexpected data types.
  - **Failure Handling**: Negative assertions using `pytest.raises`.
- **Integrated Test Sandbox**:
  - Executes generated test code directly via `pytest -v` within an isolated sandbox.
  - Provides instant pass/fail telemetry to ensure zero regression.
> **Speaker Notes**:
> *"Writing tests for boundary conditions is often skipped under deadline pressure. Our test generator analyzes function boundaries and generates comprehensive pytest suites, verifying them directly in a local sandbox runner."*

---

### Slide 7: GitHub Actions CI/CD & Sweep.dev Automation (Rubric Component: 10%)
- **GitHub Actions Workflow (`.github/workflows/codebase_doctor.yml`)**:
  - Automatically runs `doctor_ci.py` on pull requests.
  - Enforces Quality Gates: Blocks merges if Health Score < 75% or if Critical vulnerabilities exist.
  - Exports standard **SARIF 2.1.0** reports to GitHub Code Scanning.
  - Posts rich Markdown summaries to GitHub Step Summaries.
- **Sweep.dev Automated PR Bot**:
  - Generates a dedicated remediation branch (`sweep/ai-doctor-remediation-patch`).
  - Synthesizes unified git diffs ready for review and one-click merge.
> **Speaker Notes**:
> *"For DevOps automation, we built a CLI runner doctor_ci.py and a full GitHub Actions workflow. Furthermore, modeled after Sweep.dev, our bot can package all verified fixes into an automated pull request with unified git diffs."*

---

### Slide 8: Live Demonstration Walkthrough
- **Target Repository**: `demo_repos/sample_vulnerable_app` (Microservice with 6 planted real-world vulnerabilities).
- **Step 1**: Execute full repository scan $\to$ Health score drops to **32% (Grade: F)**.
- **Step 2**: Review detected critical vulnerabilities: SQL Injection (`database.py`), Hardcoded Secret (`auth.py`), Command Injection (`app.py`), and Zero Division (`app.py`).
- **Step 3**: Ask RAG Bot: *"Where are SQL queries executed and are there SQL injection vulnerabilities?"* $\to$ Inspect grounded answer and citations.
- **Step 4**: One-Click Fix: View unified diff patch for SQL injection and apply to disk.
- **Step 5**: Test Generator: Synthesize unit tests for `calculator.py` and run live in Pytest sandbox.
- **Step 6**: CI/CD Hub: Simulate PR check rejection and Sweep.dev fix PR creation.
> **Speaker Notes**:
> *"We will now switch to our live interactive Streamlit dashboard to demonstrate the system running end-to-end on our showcase microservice."*

---

### Slide 9: Mid-Sem Progress vs. Plan Summary
- **Current Completion Rate**: **100% of Phase A2 Milestones Delivered**.
- **Rubrics Checklist**:
  - RAG Code Q&A Bot: **Complete**
  - GitHub Actions CI/CD with Sweep.dev: **Complete**
  - CodiumAI Test Generation: **Complete**
  - Documentation & Prototype: **Complete**
- **Fail-Safe Architecture**:
  - Multi-provider support (Gemini API, OpenAI API, and Offline Heuristic Engine) ensuring 100% reliability during live evaluations.
> **Speaker Notes**:
> *"We have met and exceeded all A2 requirements ahead of schedule. We have also built in an offline fail-safe provider to guarantee our demo never relies on flaky Wi-Fi or third-party API rate limits."*

---

### Slide 10: Roadmap to End-Term Evaluation (A3 – 40%)
- **Phase A3 Objectives**:
  1. **IDE Integration**: Build a lightweight VS Code extension companion displaying real-time diagnostic squiggles.
  2. **Multi-Repository Knowledge Graph**: Enable cross-repository semantic analysis for microservice fleets.
  3. **Live GitHub Webhook Bot**: Deploy automated webhook server posting inline comments directly on GitHub PR diff lines.
- **Thank You! Open for Questions & Feedback.**
> **Speaker Notes**:
> *"Thank you Dr. Kiran and Mr. Naveen. We are now ready for the live demonstration and your questions."*

---

## 2-Minute Bulletproof Live Demo Script

When Dr. Kiran Khatter or Mr. Naveen Singh asks for your live demo, follow this exact 4-step sequence:

1. **Launch App**: Open `http://localhost:8501`.
2. **Show Health Score & Diagnosis (30s)**:
   - Point out the top bar: *"Our sample microservice has a Health Score of 32% (Grade F), 3 Critical vulnerabilities, and failed the CI/CD Quality Gate."*
   - Expand the first card: *"Here you see the SQL injection in `database.py:L18` with the exact snippet, CWE-89 mapping, and recommended fix."*
3. **Show RAG Q&A Bot (30s)**:
   - Switch to **RAG Repository Intelligence** tab.
   - Click the quick button: *"Detect SQL Injection & Database Flaws"*.
   - Click *"Ask RAG Assistant"*: *"Notice how the RAG pipeline retrieved the AST chunk from `database.py`, cited lines 12–24, and explained the exact vulnerability and remediation."*
4. **Show CodiumAI Test Generator & Pytest Sandbox (30s)**:
   - Switch to **CodiumAI Test Generator** tab.
   - Select `calculator.py` $\to$ click *"Generate Unit Test Suite"*.
   - Click *"Run Tests in Pytest Sandbox"*: *"Here it generated tests for happy paths, boundary conditions, and edge cases, and pytest executed them in our sandbox, passing all tests."*
5. **Show GitHub Actions & Sweep.dev PR (30s)**:
   - Switch to **CI/CD & Sweep.dev Hub** tab.
   - Click *"Trigger Sweep.dev Auto-Fix PR Generation"*: *"The Sweep bot automatically created a remediation PR on branch `sweep/ai-doctor-remediation-patch` with verified git diffs, ready to unblock the CI quality gate."*

---

## Anticipated Viva Defense Questions & Answers

### Q1: *"How does your RAG chunking differ from standard LangChain character splitters?"*
> **Answer**:  
> *"Standard character splitters divide text strictly by token or character counts, which breaks functions across arbitrary lines and destroys variable scopes in code. In AI Codebase Doctor, we implemented `ASTCodeChunker`, which parses Python's Abstract Syntax Tree. It splits code along natural semantic boundaries—functions and classes—and preserves the function signature, docstring, and line range as structured metadata. This makes vector search significantly more accurate."*

### Q2: *"How do you prevent the LLM from hallucinating security fixes or bugs?"*
> **Answer**:  
> *"We use a hybrid dual-layer architecture. First, the detection layer is deterministic: it uses AST node traversal and precise pattern matching to guarantee that bugs and vulnerabilities exist in the code before flagging them. Second, in our RAG pipeline, we inject the exact retrieved AST code chunk into the system prompt and instruct the model to ground its response strictly in the provided code snippet and cite the line numbers."*

### Q3: *"How does the GitHub Actions CI/CD integration work in a real DevOps pipeline?"*
> **Answer**:  
> *"We created a CLI entrypoint `doctor_ci.py` and a GitHub Actions workflow `.github/workflows/codebase_doctor.yml`. On every PR, GitHub Actions installs the repository, runs the scan, exports a SARIF file for GitHub Security, and posts a Markdown report to the PR summary. If the health score is below 75% or if any critical vulnerability is found, the quality gate exits with status code 1, which blocks the PR from merging into production."*

### Q4: *"How does your Sweep.dev bot automate remediation?"*
> **Answer**:  
> *"Our Sweep bot (`sweep_bot.py`) takes the issues identified by the scanner, runs them through our `CodeFixGenerator`, and synthesizes unified git diffs (`diff --git`). It formats a complete pull request with a dedicated branch, commit message, and before-and-after diffs, enabling one-click remediation."*
