# Project Timeline: Progress vs. Plan (A2 Mid-Term Evaluation)

**Course**: CSE 4011 – Intelligent Developer Tools and AI DevOps Workflows  
**Evaluation Phase**: A2 – Mid-Term Evaluation (5 Oct – 9 Oct)  
**Project**: AI Codebase Doctor  

---

## 1. Timeline Overview: Progress vs. Plan

| Phase & Sprint | Planned Dates | Key Milestones & Objectives | Actual Status | Variance / Remarks |
|---|:---:|---|:---:|---|
| **Phase 1: Foundation (A1)** | Aug 24 – Sep 21 | Problem definition, AST parser exploration, Rule catalog definition (OWASP/CWE), initial synopsis submission. | **Completed** | Delivered on schedule. Evaluated under Phase 1 (30%). |
| **Phase 2A: RAG & Indexing (A2)** | Sep 22 – Sep 30 | AST-aware code chunker, embedding vector store, semantic similarity retrieval, and RAG Q&A chain. | **Completed** | Completed 3 days ahead of schedule. Added offline deterministic fail-safe mode. |
| **Phase 2B: Testing & DevOps (A2)** | Oct 01 – Oct 07 | CodiumAI test generator, Pytest sandbox runner, GitHub Actions CI workflow, Sweep.dev PR bot, Streamlit UI. | **Completed** | Full working prototype ready for Mid-Sem demonstration. |
| **Phase 2C: Mid-Sem Evaluation (A2)** | Oct 08 – Oct 09 | Mid-term presentation, code demonstration, viva defense, progress report submission. | **Current Target** | **100% Prepared for Mid-Sem Presentation.** |
| **Phase 3A: Advanced Features (A3)** | Oct 10 – Nov 05 | Cross-repository indexing, multi-language support (JS/TS AST), VS Code extension wrapper. | **Planned** | Next sprint post mid-sem. |
| **Phase 3B: End-Term Delivery (A3)** | Nov 06 – Nov 24 | Final deployment, live CI/CD PR commenting bot, comprehensive project report, final viva. | **Planned** | Final evaluation (40%). |

---

## 2. Progress vs. Plan Milestone Tracking

```
Sprint 1 (Weeks 1-4)    [====================] 100%  (A1 Complete: Foundations & Parser)
Sprint 2 (Weeks 5-7)    [====================] 100%  (A2 Complete: RAG, CodiumAI, CI/CD, Dashboard)
Sprint 3 (Weeks 8-11)   [                    ]   0%  (A3 Planned: IDE Extension & Multi-Repo)
Sprint 4 (Weeks 12-14)  [                    ]   0%  (A3 Planned: End-Term Production Deployment)
```

---

## 3. Rubric Compliance Verification (A2: 30%)

| A2 Evaluation Component | Weightage | Required Output | Actual Achievement |
|---|:---:|---|---|
| **RAG-based Q&A bot & LangChain/LlamaIndex** | **10%** | Semantic repository retrieval and conversational Q&A bot. | **100% Complete**: AST code chunker, vector embeddings, similarity search, conversational bot with line citations. |
| **GitHub Actions CI/CD with Sweep.dev** | **10%** | Automated CI workflow and automated PR remediation. | **100% Complete**: `.github/workflows/codebase_doctor.yml`, `doctor_ci.py` with SARIF and quality gates, Sweep.dev bot. |
| **Test Generation (CodiumAI / Codeium)** | **5%** | Automated test suite generation with boundary conditions. | **100% Complete**: `UnitTestGenerator` with parameterized `pytest` tests and live sandbox runner. |
| **Integration Quality & Documentation** | **5%** | Polished prototype, charter, timeline, progress report. | **100% Complete**: Interactive Streamlit dashboard, comprehensive documentation, and presentation slide deck. |
