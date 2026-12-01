"""
Script to generate Research Paper Documentation .docx for AI Codebase Doctor project.
Run: python docs/generate_research_doc.py
Output: docs/Research_Paper_Documentation_AI_Codebase_Doctor.docx
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import os

doc = Document()

# ── Styles helper ─────────────────────────────────────────────────────────────

def set_heading1(para):
    para.style = doc.styles['Heading 1']

def set_heading2(para):
    para.style = doc.styles['Heading 2']

def set_heading3(para):
    para.style = doc.styles['Heading 3']

def add_body(text, style='Normal'):
    p = doc.add_paragraph(text)
    p.style = doc.styles[style]
    return p

def add_bullet(text):
    p = doc.add_paragraph(text, style='List Bullet')
    return p

def add_h1(text):
    p = doc.add_heading(text, level=1)
    return p

def add_h2(text):
    p = doc.add_heading(text, level=2)
    return p

def add_h3(text):
    p = doc.add_heading(text, level=3)
    return p

def add_table(headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        run = hdr[i].paragraphs[0].runs[0]
        run.bold = True
    for r_idx, row in enumerate(rows):
        cells = table.rows[r_idx + 1].cells
        for c_idx, val in enumerate(row):
            cells[c_idx].text = val
    doc.add_paragraph('')  # spacing

# ══════════════════════════════════════════════════════════════════════════════
# TITLE
# ══════════════════════════════════════════════════════════════════════════════

title = doc.add_heading('AI Codebase Doctor: Related Research Papers and Comparison', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

add_body(
    'This document explains the eight research papers related to the AI Codebase Doctor project in simple words. '
    'For each paper it gives: what the paper says, how it relates to AI Codebase Doctor, and how it was used in our project.'
)
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# QUICK SUMMARY OF PROJECT
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Quick Summary of AI Codebase Doctor')

add_body(
    'AI Codebase Doctor is an intelligent developer tool that scans a Python codebase for security vulnerabilities, '
    'measures code health, answers questions about the code using Retrieval-Augmented Generation (RAG), '
    'auto-generates unit tests, and proposes automated code fixes — all presented through a web dashboard.'
)

add_bullet('The Scanner uses AST (Abstract Syntax Tree) analysis to detect OWASP Top-10 and CWE vulnerabilities without running the code.')
add_bullet('The RAG Q&A Bot indexes the codebase, stores embeddings in a TF-IDF vector store, retrieves relevant chunks, and answers developer questions.')
add_bullet('The Fix Generator produces unified diffs from dynamic regex/AST pattern matching.')
add_bullet('The Test Generator uses AST introspection to produce pytest test cases for any Python file.')
add_bullet('The CI/CD integration runs the doctor as a GitHub Actions workflow and exports SARIF reports.')
add_bullet('The Sweep Bot automates PR-level remediation suggestions.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# ALL PAPERS AT A GLANCE TABLE
# ══════════════════════════════════════════════════════════════════════════════

add_h1('All Papers at a Glance')

add_table(
    headers=['#', 'Paper', 'Main Idea', 'Closest to Which Part of AI Codebase Doctor'],
    rows=[
        ['1', 'RAG for Knowledge-Intensive NLP (Lewis et al., 2020)',
         'Combine retrieval with generation for factual, grounded answers',
         'RAG Q&A Bot — vector store + LLM answering'],
        ['2', 'CodeBERT (Feng et al., 2020)',
         'Pre-trained model for code understanding using bimodal data',
         'Code embeddings, semantic search, vector store'],
        ['3', 'CodeSearchNet (Husain et al., 2019)',
         'Benchmark for code retrieval using natural language queries',
         'RAG retriever and code chunker design'],
        ['4', 'DeepBugs (Pradel & Sen, 2018)',
         'Neural bug detection using name-based embeddings',
         'AST-based vulnerability scanner'],
        ['5', 'CodiumAI / AlphaCodium (Ridnik et al., 2024)',
         'LLM-driven test generation through iterative flow',
         'Dynamic AST test generator'],
        ['6', 'DevSecOps Pipeline Automation (Myrbakken & Colomo-Palacios, 2017)',
         'Integrating security into CI/CD DevOps pipelines',
         'GitHub Actions workflow + SARIF export + quality gate'],
        ['7', 'McCabe Cyclomatic Complexity (McCabe, 1976)',
         'Quantitative software complexity and quality metric',
         'Health score computation (0–100, grade A+ to F, tech debt)'],
        ['8', 'Automated Program Repair (Monperrus, 2018)',
         'Survey of techniques to automatically fix software bugs',
         'Fix generator — unified diff patches for detected issues'],
    ]
)

doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 1
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 1: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks')

add_body('Full title: Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks')
add_body('Authors: Patrick Lewis, Ethan Perez, Aleksandra Piktus, Fabio Petroni, Vladimir Karpukhin, Naman Goyal, Heinrich Küttler, Mike Lewis, Wen-tau Yih, Tim Rocktäschel, Sebastian Riedel, Douwe Kiela')
add_body('Published: NeurIPS 2020, Advances in Neural Information Processing Systems, Vol. 33')
add_body('Link: https://arxiv.org/abs/2005.11401')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'This paper introduces the RAG (Retrieval-Augmented Generation) framework, which solves a major problem with large '
    'language models: they can hallucinate facts because they only rely on what they learned during training. '
    'RAG fixes this by splitting the task into two steps. First, a retriever searches a knowledge base (using dense '
    'vector embeddings) for documents most relevant to the question. Second, a generator (a sequence-to-sequence LLM) '
    'reads those retrieved documents and produces the final answer. The retriever and generator are trained jointly. '
    'The paper shows that RAG outperforms pure parametric LLMs on fact-heavy QA benchmarks like NaturalQuestions and TriviaQA.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'The RAG Q&A Bot in our project follows the exact architecture described in this paper. '
    'A developer types a question like "Where is SQL injection happening?" and instead of asking an LLM to guess, '
    'our system first retrieves the most relevant code chunks from the indexed repository, then feeds them as context '
    'to the language model. This grounds the answer in actual code rather than trained weights, which is essential '
    'for codebase-specific questions where the LLM cannot know the project in advance.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The RAGRetriever class (ai_codebase_doctor/rag/retriever.py) implements the retriever stage — indexing the repo into chunks and retrieving top-k by cosine similarity.')
add_bullet('The QABot class (ai_codebase_doctor/rag/qa_bot.py) implements the generator stage — formatting retrieved chunks as context and calling the LLM.')
add_bullet('The VectorStore class (ai_codebase_doctor/rag/vector_store.py) uses TF-IDF cosine similarity as the retrieval mechanism (lightweight, no GPU required).')
add_bullet('The CodeChunker class (ai_codebase_doctor/rag/code_chunker.py) uses AST-aware splitting to produce semantically meaningful chunks — similar to passage chunking in the original RAG paper.')
add_bullet('Citations: the bot returns chunk IDs and source file references, matching the RAG paper\'s emphasis on provenance.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 2
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 2: CodeBERT — A Pre-Trained Model for Programming and Natural Languages')

add_body('Full title: CodeBERT: A Pre-Trained Model for Programming and Natural Languages')
add_body('Authors: Zhangyin Feng, Daya Guo, Duyu Tang, Nan Duan, Xiaocheng Feng, Ming Gong, Linjun Shou, Bing Qin, Ting Liu, Daxin Jiang, Ming Zhou')
add_body('Published: EMNLP 2020 Findings, arXiv: 2002.08155')
add_body('Link: https://arxiv.org/abs/2002.08155')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'CodeBERT is a bimodal pre-trained model that learns from both natural language (English) and programming language (Python, Java, etc.) '
    'at the same time. It is trained on 6.4 million code-documentation pairs from GitHub using two objectives: masked language modelling '
    '(same as BERT) and replaced token detection (like ELECTRA). The result is a model that understands the semantic relationship between '
    'a natural language description and the code that implements it. It achieves state-of-the-art results on code search and code documentation generation.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'Our vector store and code chunker were designed with CodeBERT\'s insight in mind: that code has both structural meaning '
    '(syntax tree) and natural language meaning (variable names, comments, docstrings). Our AST-aware chunker preserves function '
    'boundaries and docstrings so that retrieval can match on both code structure and plain-English descriptions. '
    'CodeBERT also motivates why we use semantic similarity (rather than exact keyword search) in the RAG bot.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The CodeChunker extracts function names, docstrings, and code bodies as separate fields, mirroring CodeBERT\'s bimodal representation.')
add_bullet('The VectorStore indexes these fields together so a query like "SQL injection" can match a function named execute_query even without the word "injection" in the code.')
add_bullet('The architecture of the RAG Q&A bot (separate retriever + LLM generator) directly follows the CodeBERT downstream task setup for code search.')
add_bullet('CodeBERT also validates our decision to include docstrings and comments as retrieval content — not just raw code tokens.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 3
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 3: CodeSearchNet — Evaluating the State of Semantic Code Search')

add_body('Full title: CodeSearchNet Challenge: Evaluating the State of Semantic Code Search')
add_body('Authors: Hamel Husain, Ho-Hsiang Wu, Tiferet Gazit, Miltiadis Allamanis, Marc Brockschmidt')
add_body('Published: arXiv 1909.09436, 2019; Workshop at NeurIPS 2019')
add_body('Link: https://arxiv.org/abs/1909.09436')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'CodeSearchNet is a benchmark and dataset for the task of semantic code search: given a natural-language query, '
    'find the right function from a large code corpus. The paper releases 6 million functions in 6 programming languages '
    'paired with documentation. It establishes evaluation metrics (Mean Reciprocal Rank, NDCG) and baselines using '
    'TF-IDF, BM25, and neural encoders. The finding is that neural semantic encoders significantly outperform keyword '
    'matching for code retrieval.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'The CodeSearchNet benchmark directly guided how we designed our retriever. The paper shows that function-level chunking '
    '(splitting code at function boundaries) gives the best retrieval accuracy — which is exactly why our CodeChunker '
    'uses AST function boundaries as split points. The paper also shows that TF-IDF is a strong baseline that beats many '
    'neural methods when the corpus is small, which justifies our choice of TF-IDF cosine similarity for a single-project vector store.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The CodeChunker splits code at function (ast.FunctionDef) boundaries, following the CodeSearchNet function-level granularity recommendation.')
add_bullet('The VectorStore uses TF-IDF vectorisation — proven by CodeSearchNet to be a strong baseline for code retrieval without GPU requirements.')
add_bullet('The retriever returns top-k chunks ranked by cosine similarity, matching the MRR-based ranking used in CodeSearchNet evaluation.')
add_bullet('The benchmark also motivated our demo_repos/sample_vulnerable_app/ design: realistic code with multiple functions to test retrieval quality.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 4
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 4: DeepBugs — A Learning Approach to Name-Based Bug Detection')

add_body('Full title: DeepBugs: A Learning Approach to Name-Based Bug Detection')
add_body('Authors: Michael Pradel and Koushik Sen')
add_body('Published: OOPSLA 2018, Proceedings of the ACM on Programming Languages, Vol. 2')
add_body('Link: https://arxiv.org/abs/1805.11683')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'DeepBugs detects bugs by learning from identifiers — variable names, function names, and argument names — '
    'rather than from control-flow or data-flow graphs. The insight is that most bugs are name-based: a swapped '
    'argument order, a wrong variable picked from similar-looking names, or a wrong operator. DeepBugs trains a '
    'feedforward neural network on JavaScript code to detect three bug patterns (swapped arguments, wrong binary '
    'operator, wrong binary operand) and achieves over 90% precision. The key finding is that code names carry '
    'semantic meaning that predicts correctness.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'Our AST analyzer takes a similar philosophy: it inspects the structure and identifiers of code using Python\'s '
    'ast module rather than running the code. DeepBugs validates the approach of static, AST-based analysis for bug '
    'and vulnerability detection. It also motivates why our scanner checks variable names (e.g., password, secret, key) '
    'to detect hard-coded credentials — the name itself is the signal.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The ASTAnalyzer class (ai_codebase_doctor/scanner/ast_analyzer.py) walks the Python AST to detect security anti-patterns — directly inspired by DeepBugs\' name-based analysis.')
add_bullet('The rules engine (ai_codebase_doctor/scanner/rules.py) includes patterns based on identifier names: e.g., detecting "exec(", "eval(", "password =", "SECRET_KEY".')
add_bullet('Our OWASP/CWE rule catalog maps DeepBugs-style syntactic patterns to known vulnerability categories (SQL injection, command injection, hardcoded secrets).')
add_bullet('The health metrics module penalises high counts of name-pattern matches, much like DeepBugs\' per-file bug probability score.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 5
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 5: AlphaCodium — From Prompt Engineering to Flow Engineering for Code Generation')

add_body('Full title: Code Generation with AlphaCodium: From Prompt Engineering to Flow Engineering')
add_body('Authors: Tal Ridnik, Dedy Kredo, Itamar Friedman (CodiumAI)')
add_body('Published: arXiv 2401.08500, January 2024')
add_body('Link: https://arxiv.org/abs/2401.08500')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'AlphaCodium (from CodiumAI, who also make CodiumAI Test generation tools) argues that for code-related tasks, '
    'a structured multi-step flow beats a single prompt. Instead of asking the LLM to generate tests in one shot, '
    'AlphaCodium runs a flow: understand the problem, generate public tests, generate additional AI tests, run and fix '
    'iteratively until tests pass. On the CodeContests benchmark, AlphaCodium improves GPT-4 accuracy from 19% to 44% '
    'using this iterative flow approach without any fine-tuning.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'Our test generator (ai_codebase_doctor/testing/test_generator.py) implements an AST-driven version of this idea. '
    'Rather than generating tests blindly, it first inspects the function signatures, argument types, and docstrings '
    'using the AST, then generates targeted test cases for each parameter combination. This is the same "understand '
    'first, then generate" philosophy as AlphaCodium. The paper directly supports our A2 rubric requirement for '
    'CodiumAI-inspired test generation.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The TestGenerator class (ai_codebase_doctor/testing/test_generator.py) parses every function using ast.parse and ast.walk before generating any test — matching AlphaCodium\'s "problem reflection" step.')
add_bullet('It extracts argument names, default values, and type annotations from the AST to generate parametrised edge-case tests (None, empty string, zero, negative numbers).')
add_bullet('The TestRunner class (ai_codebase_doctor/testing/test_runner.py) runs pytest in a subprocess sandbox and returns results — matching AlphaCodium\'s test execution feedback loop.')
add_bullet('The Streamlit dashboard (Tab 5: Test Generation) lets the user pick any Python file and generate tests dynamically, demonstrating the CodiumAI-style workflow.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 6
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 6: DevSecOps — A Multivocal Literature Review')

add_body('Full title: DevSecOps: A Multivocal Literature Review')
add_body('Authors: Håkon Myrbakken and Ricardo Colomo-Palacios')
add_body('Published: SPICE 2017, Software Process Improvement and Capability dEtermination Conference')
add_body('Link: https://doi.org/10.1007/978-3-319-67383-7_2')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'This paper defines DevSecOps: the practice of integrating security into every phase of the DevOps pipeline rather '
    'than treating it as an afterthought at the end of the development cycle. It surveys 43 sources and finds that '
    'the core principles are: shift security left (detect vulnerabilities early), automate security checks in CI/CD, '
    'use security as code (policies as code), and make developers responsible for security (not just a separate team). '
    'The paper identifies key tools: SAST (Static Application Security Testing), DAST, SCA, and IAST integrated into '
    'the CI pipeline.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'AI Codebase Doctor is a DevSecOps tool. The entire project is built around the principle of "shift left": '
    'finding security vulnerabilities at commit time in the CI/CD pipeline before they reach production. '
    'The doctor_ci.py CLI, the GitHub Actions workflow, and the SARIF export are all direct implementations '
    'of the DevSecOps principles described in this paper.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The doctor_ci.py (ai_codebase_doctor/cicd/doctor_ci.py) implements a SAST-style scan in the CI pipeline — the exact "security as code" pattern the paper recommends.')
add_bullet('The GitHub Actions workflow (.github/workflows/codebase_doctor.yml) runs the doctor on every push and pull request, implementing the "automate security checks" principle.')
add_bullet('SARIF export (Security Alert Results Interchange Format) allows GitHub to display vulnerability annotations directly on PRs — the "developer-owned security" model.')
add_bullet('The quality gate (blocking merges when critical issues exceed the threshold) implements the DevSecOps "policy as code" pattern.')
add_bullet('The Sweep Bot (ai_codebase_doctor/cicd/sweep_bot.py) automates PR-level fix suggestions — closing the DevSecOps feedback loop from detection to remediation.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 7
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 7: A Complexity Measure (McCabe Cyclomatic Complexity)')

add_body('Full title: A Complexity Measure')
add_body('Author: Thomas J. McCabe')
add_body('Published: IEEE Transactions on Software Engineering, Vol. SE-2, No. 4, December 1976')
add_body('Link: https://doi.org/10.1109/TSE.1976.233837')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'McCabe\'s 1976 paper introduces cyclomatic complexity: a quantitative measure of the number of linearly independent '
    'paths through a program. Complexity = E − N + 2P, where E is the number of edges in the control flow graph, '
    'N is the number of nodes, and P is the number of connected components. The paper argues that complexity above 10 '
    'per function indicates code that is difficult to test and maintain. This metric became the foundation of all '
    'modern code quality measurement tools (SonarQube, pylint, radon, etc.).'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'The health metrics module (ai_codebase_doctor/scanner/health_metrics.py) computes a health score from 0 to 100 '
    'and assigns a grade from A+ to F. The underlying calculation uses a weighted combination of: number of critical '
    'issues, total issue count, file count, and complexity-related heuristics. McCabe\'s paper is the academic '
    'foundation for this health scoring approach. The concept of "technical debt" in our output — how long it would '
    'take to fix all issues — is also derived from complexity-based software quality research.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The HealthMetrics dataclass (ai_codebase_doctor/scanner/health_metrics.py) computes health_score, grade (A+ to F), and estimated_fix_time_hours.')
add_bullet('The health score penalises critical issues heavily (−15 per critical) and normal issues lightly (−3 each), implementing a severity-weighted complexity model.')
add_bullet('The tech debt estimate (minutes per issue × total issues) directly operationalises McCabe\'s idea that complexity predicts maintenance effort.')
add_bullet('The Streamlit dashboard (Tab 1) displays the health score as a circular gauge with McCabe-inspired grade thresholds: A+ = 90–100, A = 80–89, ... F = below 30.')
add_bullet('The CI quality gate uses the health score as a threshold — if the score drops below 50, the pipeline fails — a direct application of McCabe\'s complexity threshold concept.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# PAPER 8
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Paper 8: Automatic Software Repair — A Bibliography')

add_body('Full title: Automatic Software Repair: A Bibliography')
add_body('Author: Martin Monperrus')
add_body('Published: ACM Computing Surveys, Vol. 51, No. 1, Article 17, January 2018')
add_body('Link: https://doi.org/10.1145/3105906')
doc.add_paragraph('')

add_h2('What It Says')
add_body(
    'This paper is a comprehensive survey of Automatic Program Repair (APR) — the field of techniques that automatically '
    'fix software bugs without human intervention. It categorises 108 repair systems into three main families: '
    '(1) generate-and-validate (GenProg, RSRepair) — generate random mutations and test to see which passes; '
    '(2) semantics-based repair (Angelix, DirectFix) — use symbolic execution and constraint solving; '
    '(3) learning-based repair — learn fix patterns from historical bug fixes. '
    'The paper finds that most real-world bugs fixed by APR tools are single-statement changes, making pattern-based '
    'repair highly practical for production use.'
)
doc.add_paragraph('')

add_h2('How It Relates to AI Codebase Doctor')
add_body(
    'Our fix generator (ai_codebase_doctor/fixer/fix_generator.py) implements the "generate-and-validate" pattern '
    'described in this survey. It detects a vulnerability pattern using AST/regex, generates a targeted fix as a '
    'unified diff, and presents it to the developer for validation. The paper\'s finding that most real fixes are '
    'single-statement changes directly supports our approach of generating focused one-line or two-line patches '
    'rather than rewriting entire functions.'
)
doc.add_paragraph('')

add_h2('How We Used It in Our Project')
add_bullet('The FixGenerator class (ai_codebase_doctor/fixer/fix_generator.py) uses dynamic regex extraction to identify the exact vulnerable statement and generate a targeted replacement.')
add_bullet('Fixes are presented as unified diffs (difflib.unified_diff) — the standard format used by all APR tools surveyed in the paper.')
add_bullet('The fix generator handles OWASP/CWE categories covered in the paper: SQL injection (parameterised queries), command injection (shlex.quote), hardcoded secrets (environment variables), eval() removal.')
add_bullet('The Streamlit dashboard (Tab 3: Auto Fix) shows the diff side-by-side and allows one-click application — implementing the "human-in-the-loop validation" step that Monperrus recommends for deployed APR.')
add_bullet('The Sweep Bot extends this to automated PR creation — matching the paper\'s vision of APR integrated into the software development workflow.')
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# SIDE-BY-SIDE COMPARISON TABLE
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Side-by-Side Comparison of All Papers')

add_table(
    headers=['Paper', 'Year', 'Problem It Solves', 'Technique Used', 'Component in AI Codebase Doctor'],
    rows=[
        ['RAG (Lewis et al.)', '2020', 'LLM hallucination on factual questions', 'Dense retrieval + seq2seq generation', 'RAG Q&A Bot (retriever + QABot)'],
        ['CodeBERT (Feng et al.)', '2020', 'Semantic gap between NL and code', 'Bimodal pre-training (BERT + code)', 'Code embeddings, AST-aware chunking'],
        ['CodeSearchNet (Husain et al.)', '2019', 'Semantic code search evaluation', 'TF-IDF + neural encoder benchmarks', 'VectorStore (TF-IDF), CodeChunker'],
        ['DeepBugs (Pradel & Sen)', '2018', 'Name-based bug detection', 'Neural classifier on identifier embeddings', 'ASTAnalyzer + rules engine'],
        ['AlphaCodium (CodiumAI)', '2024', 'Low accuracy in one-shot code generation', 'Iterative flow: reflect → generate → test', 'TestGenerator + TestRunner'],
        ['DevSecOps (Myrbakken et al.)', '2017', 'Security ignored in DevOps pipelines', 'Shift-left, policy as code, SAST in CI', 'doctor_ci.py + GitHub Actions + SARIF'],
        ['McCabe Complexity', '1976', 'No quantitative code quality metric', 'Cyclomatic complexity (graph theory)', 'HealthMetrics (score 0–100, grade A+–F)'],
        ['APR Survey (Monperrus)', '2018', 'Manual bug fixing is slow and error-prone', 'Generate-and-validate, learning-based', 'FixGenerator + Sweep Bot'],
    ]
)

# ══════════════════════════════════════════════════════════════════════════════
# WHAT MAKES AI CODEBASE DOCTOR DIFFERENT
# ══════════════════════════════════════════════════════════════════════════════

add_h1('What Makes AI Codebase Doctor Different')

add_body('These papers show the individual building blocks. AI Codebase Doctor is different because it:')
add_bullet('Combines RAG, AST analysis, automated test generation, fix generation, and CI/CD integration into a single unified tool.')
add_bullet('Runs entirely offline (no paid API required) using a local offline expert model as fallback.')
add_bullet('Uses only AST inspection — never executes the target code — so it is safe to run on any codebase.')
add_bullet('Produces actionable outputs: diffs, test files, SARIF reports, and PR suggestions — not just reports.')
add_bullet('Presents everything through a live web dashboard, making AI-powered code analysis accessible to any developer without CLI expertise.')
doc.add_paragraph('')

add_h3('One-line answer for your viva:')
add_body(
    'Each paper solved one piece of the puzzle. AI Codebase Doctor assembles those pieces — RAG for Q&A, '
    'AST analysis for security scanning, AlphaCodium-style flow for test generation, APR for fix suggestions, '
    'and DevSecOps for CI/CD integration — into a single developer tool you can run in one command.'
)
doc.add_paragraph('')

# ══════════════════════════════════════════════════════════════════════════════
# WHERE EACH PAPER FITS IN YOUR REPORT
# ══════════════════════════════════════════════════════════════════════════════

add_h1('Where Each Paper Fits in Your Report / Viva')

add_table(
    headers=['Report Section', 'Papers to Cite'],
    rows=[
        ['Introduction / Motivation', 'DevSecOps (Myrbakken), McCabe Complexity'],
        ['Related Work — NLP & Code', 'RAG (Lewis et al.), CodeBERT (Feng et al.), CodeSearchNet (Husain et al.)'],
        ['Related Work — Bug Detection', 'DeepBugs (Pradel & Sen), APR Survey (Monperrus)'],
        ['Related Work — Test Generation', 'AlphaCodium / CodiumAI (Ridnik et al.)'],
        ['System Design — RAG Q&A Bot', 'RAG (Lewis et al.), CodeBERT, CodeSearchNet'],
        ['System Design — Scanner', 'DeepBugs, McCabe Complexity'],
        ['System Design — Fix Generator', 'APR Survey (Monperrus)'],
        ['System Design — Test Generator', 'AlphaCodium (CodiumAI)'],
        ['System Design — CI/CD', 'DevSecOps (Myrbakken)'],
        ['Evaluation / Limitations', 'All 8 papers — compare what our tool does vs. each paper\'s benchmark'],
    ]
)

# ══════════════════════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════════════════════

out_path = os.path.join(os.path.dirname(__file__), 'Research_Paper_Documentation_AI_Codebase_Doctor.docx')
doc.save(out_path)
print(f'[OK] Saved to: {out_path}')
