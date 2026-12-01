# Project Charter & Synopsis: AI Codebase Doctor

**Course**: CSE 4011 – Intelligent Developer Tools and AI DevOps Workflows  
**Academic Year**: 2026–27 | 7th Semester | B.Tech CSE  
**Course Faculty**: Dr. Kiran Khatter & Mr. Naveen Singh  
**Evaluation Phase**: A2 – Project Phase Evaluation 2 (Mid-Term Examination)  

---

## 1. Project Title & Executive Summary
- **Project Title**: **AI Codebase Doctor: Next-Gen AI-Powered Codebase Diagnostics, RAG Repository Intelligence, and Autonomous DevOps Remediation**
- **Executive Summary**:  
  Modern software engineering teams dedicate over 50% of developer cycles to triaging software defects, reviewing legacy architectures, and crafting regression test suites. Traditional static analysis tools (e.g., SonarQube, Bandit) output isolated alert messages without providing holistic architectural context or concrete, verified fix diffs.  
  **AI Codebase Doctor** bridges static AST analysis, Retrieval-Augmented Generation (RAG), and modern CI/CD automation. It parses repositories to detect vulnerabilities (OWASP Top 10), logical bugs, and maintainability antipatterns; constructs a semantic code index for conversational Q&A with exact line citations; automates unit test generation (inspired by CodiumAI); and integrates directly into GitHub Actions with Sweep.dev-style automated fix pull requests.

---

## 2. Problem Definition & Objectives
### Problem Statement:
Developers face a fragmented workflow when identifying and fixing bugs:
1. Traditional linters produce high false-positive rates with zero architectural understanding.
2. Understanding cross-file dependencies and impact analysis requires slow manual code navigation.
3. Writing comprehensive unit test suites covering edge cases and boundary conditions is time-consuming and often deferred.
4. Integrating AI fix proposals safely into production pipelines requires deterministic quality gates and verifiable diffs.

### Core Objectives:
1. **Intelligent Codebase Diagnostics**: Implement multi-layer AST and pattern analysis to detect OWASP vulnerabilities (SQL Injection, Hardcoded Secrets, Command Injection, Path Traversal) and logical defects (Zero Division, Resource Leaks).
2. **RAG-Grounded Codebase Intelligence**: Build an AST-aware code chunking and vector retrieval pipeline (LangChain/ChromaDB architecture) providing conversational Q&A with line citations.
3. **Automated Test Generation (CodiumAI Style)**: Automatically synthesize parameterized `pytest` test suites covering happy paths, edge cases, and boundary conditions with in-sandbox verification.
4. **DevOps & CI/CD Automation**: Provide a turnkey GitHub Actions workflow (`.github/workflows/codebase_doctor.yml`), export SARIF and Markdown PR comments, and simulate Sweep.dev automated PR fix branches.

---

## 3. Scope & Deliverables Matrix
| Phase | Milestone | Deliverable | Status |
|---|---|---|:---:|
| **A1** | Problem Formulation & Tool Setup | Project Charter, AST Parser Setup, Static Scanner Baseline | Complete ✅ |
| **A2 (Current)** | Mid-Sem Prototype & Tool Integration | RAG Vector Index, CodiumAI Test Engine, GitHub Actions CI/CD, Sweep Bot, Interactive Streamlit Dashboard | Complete ✅ |
| **A3 (Final)** | End-Term Full DevOps Solution | VS Code Extension, Multi-Repo Support, Autonomous PR Commenting Bot | Scheduled ⏳ |

---

## 4. Team Responsibility Matrix
| Team Member | Core Focus & Responsibilities | Mid-Sem Contribution |
|---|---|:---:|
| **Member 1 (Lead Developer)** | System Architecture, AST Analyzer, Rule Engine, Health Scoring | 100% |
| **Member 2 (AI/RAG Specialist)** | AST Code Chunker, Vector Store, LangChain RAG Q&A Engine | 100% |
| **Member 3 (DevOps & Test Engineer)** | GitHub Actions CI/CD Pipeline, SARIF Export, CodiumAI Test Generator, Streamlit UI | 100% |

---

## 5. Technology Stack
- **Languages & Frameworks**: Python 3.11, Streamlit, Pytest, AST, GitPython
- **AI & RAG**: Google Gemini API, OpenAI API, Sentence-Transformers, Scikit-Learn (TF-IDF Cosine Similarity), LangChain-style RAG Chaining
- **DevOps & CI/CD**: GitHub Actions, SARIF standard, Sweep.dev PR Bot workflow, Ubuntu CI runners
