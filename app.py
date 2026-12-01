"""
AI Codebase Doctor - Interactive Developer Dashboard.
Every click stays on the same page and shows a plain-language result.
"""
import ast
import json
import os
import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ai_codebase_doctor.scanner.ast_analyzer import ASTCodeAnalyzer
from ai_codebase_doctor.scanner.health_metrics import HealthMetricsCalculator
from ai_codebase_doctor.scanner.rules import Severity
from ai_codebase_doctor.rag.retriever import CodebaseRetriever
from ai_codebase_doctor.rag.qa_bot import CodebaseQABot
from ai_codebase_doctor.fixer.fix_generator import CodeFixGenerator
from ai_codebase_doctor.testing.test_generator import UnitTestGenerator
from ai_codebase_doctor.testing.test_runner import TestRunner
from ai_codebase_doctor.cicd.sweep_bot import SweepRemediationBot
from ai_codebase_doctor.cicd.doctor_ci import generate_markdown_report, generate_sarif
from ai_codebase_doctor.llm.provider import LLMProvider

st.set_page_config(
    page_title="AI Codebase Doctor",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGES = [
    "▶️ Live Demo",
    "🩺 Scan findings",
    "🧠 Ask the code",
    "🩹 Apply a fix",
    "🧪 Generate tests",
    "✨ Playground",
    "🚀 CI/CD",
    "🎓 Slides",
]

st.markdown(
    """
<style>
    .main-title {
        font-size: 2.1rem; font-weight: 800;
        background: linear-gradient(90deg, #3b82f6, #8b5cf6, #ec4899);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .sub-title { color: #94a3b8; margin-bottom: 10px; }
    div[data-testid="stSidebar"] button {
        text-align: left; justify-content: flex-start;
    }
    .result-ok {
        background: #064e3b; border: 2px solid #34d399; border-radius: 12px;
        padding: 14px 16px; color: #ecfdf5; margin: 10px 0 16px 0;
    }
    .result-warn {
        background: #78350f; border: 2px solid #fbbf24; border-radius: 12px;
        padding: 14px 16px; color: #fffbeb; margin: 10px 0 16px 0;
    }
    .result-err {
        background: #7f1d1d; border: 2px solid #f87171; border-radius: 12px;
        padding: 14px 16px; color: #fef2f2; margin: 10px 0 16px 0;
    }
    .hint {
        background: #0f172a; border-left: 5px solid #38bdf8; border-radius: 8px;
        padding: 12px 14px; color: #e2e8f0; margin-bottom: 12px;
    }
</style>
""",
    unsafe_allow_html=True,
)


def init_state():
    defaults = {
        "page": "▶️ Live Demo",
        "last_action": None,
        "rag_history": [],
        "generated_test_code": None,
        "test_module": None,
        "test_run_result": None,
        "custom_generated_tests": None,
        "ast_inspect_result": None,
        "sweep_pr": None,
        "sarif_text": None,
        "applied_fixes": [],
        "demo_scan_open": True,
        "demo_rag": None,
        "demo_fix": None,
        "demo_tests": None,
        "demo_pytest": None,
        "demo_pr": None,
        "fix_preview": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def say(title: str, detail: str, kind: str = "ok"):
    st.session_state.last_action = {"title": title, "detail": detail, "kind": kind}
    try:
        icon = "✅" if kind == "ok" else "⚠️" if kind == "warn" else "❌"
        st.toast(f"{icon} {title}", icon=icon)
    except Exception:
        pass


def show_last_action():
    action = st.session_state.last_action
    if not action:
        return
    css = {"ok": "result-ok", "warn": "result-warn", "err": "result-err"}.get(action["kind"], "result-ok")
    st.markdown(
        f'<div class="{css}"><b>What just happened:</b> {action["title"]}<br/>{action["detail"]}</div>',
        unsafe_allow_html=True,
    )


def score_strip(summary):
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Health score", f"{summary.health_score}% ({summary.letter_grade})")
    c2.metric("Critical bugs", summary.critical_count)
    c3.metric("High / Medium", f"{summary.high_count} / {summary.medium_count}")
    c4.metric("Tech debt", f"{summary.tech_debt_hours} hrs")
    c5.metric("Quality gate", "PASSED" if summary.quality_gate_passed else "REJECTED")


@st.cache_resource(show_spinner=False)
def get_retriever(repo_path: str):
    retriever = CodebaseRetriever(repo_path)
    retriever.index_repository()
    return retriever


init_state()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.markdown("### 🩺 AI Codebase Doctor")
st.sidebar.caption("Pick a page on the left. Click a button. The answer appears on this page — it will not jump away.")

demo_repo_path = ROOT_DIR / "demo_repos" / "sample_vulnerable_app"
repo_choice = st.sidebar.radio(
    "Repository",
    ["Sample Vulnerable App (demo)", "Custom folder"],
    index=0,
)
if repo_choice.startswith("Sample"):
    selected_repo = str(demo_repo_path)
    st.sidebar.success("Using demo_repos/sample_vulnerable_app")
else:
    selected_repo = st.sidebar.text_input("Folder path", str(ROOT_DIR))

st.sidebar.markdown("---")
default_provider_idx = 1 if os.getenv("GEMINI_API_KEY") else 0
provider_choice = st.sidebar.selectbox(
    "AI engine",
    [
        "Offline Heuristic Engine (no API key)",
        "Google Gemini API",
        "OpenAI API",
    ],
    index=default_provider_idx,
)
api_key = ""
if "Gemini" in provider_choice:
    api_key = st.sidebar.text_input("Gemini API Key", type="password", value=os.getenv("GEMINI_API_KEY", ""))
    provider_name = "gemini"
elif "OpenAI" in provider_choice:
    api_key = st.sidebar.text_input("OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
    provider_name = "openai"
else:
    provider_name = "offline_expert"
    st.sidebar.info("Offline mode works without internet. Best for a live class demo.")

llm_instance = LLMProvider(provider=provider_name, api_key=api_key)

st.sidebar.markdown("---")
st.sidebar.markdown("**Go to a page**")
for page_name in PAGES:
    is_here = st.session_state.page == page_name
    if st.sidebar.button(
        page_name,
        use_container_width=True,
        type="primary" if is_here else "secondary",
        key=f"nav_{page_name}",
    ):
        st.session_state.page = page_name
        st.rerun()

st.sidebar.markdown("---")
if st.sidebar.button("🔄 Re-scan repository", use_container_width=True):
    get_retriever.clear()
    say("Scan refreshed", "Python files were read again. Health numbers at the top are updated.", "ok")
    st.rerun()

if st.sidebar.button("🧹 Clear click results", use_container_width=True):
    for key in [
        "rag_history",
        "generated_test_code",
        "test_run_result",
        "custom_generated_tests",
        "ast_inspect_result",
        "sweep_pr",
        "sarif_text",
        "demo_rag",
        "demo_fix",
        "demo_tests",
        "demo_pytest",
        "demo_pr",
        "fix_preview",
    ]:
        st.session_state[key] = [] if key == "rag_history" else None
    st.session_state.last_action = None
    st.rerun()

# ---------------------------------------------------------------------------
# Scan (always live so metrics match disk)
# ---------------------------------------------------------------------------
st.markdown('<div class="main-title">🩺 AI Codebase Doctor</div>', unsafe_allow_html=True)
st.markdown(
    f'<div class="sub-title">You are on: <b>{st.session_state.page}</b> · Click a green/blue button. The result stays here.</div>',
    unsafe_allow_html=True,
)

with st.spinner("Reading .py files and scoring the repository..."):
    analyzer = ASTCodeAnalyzer(selected_repo)
    issues = analyzer.scan_repository()
    summary = HealthMetricsCalculator.calculate(issues)
    retriever = get_retriever(selected_repo)
    qa_bot = CodebaseQABot(retriever, llm=llm_instance)
    fixer = CodeFixGenerator(selected_repo, llm=llm_instance)
    test_gen = UnitTestGenerator(selected_repo, llm=llm_instance)
    sweep_bot = SweepRemediationBot(selected_repo)

score_strip(summary)
st.caption(
    "These 5 numbers are live. The demo app is *supposed* to fail the quality gate "
    f"(health {summary.health_score}%, {summary.critical_count} critical issues)."
)
show_last_action()
st.markdown("---")

page = st.session_state.page

# =========================================================================
# LIVE DEMO — one page, click → result underneath
# =========================================================================
if page == "▶️ Live Demo":
    st.markdown("### Show the whole project in 6 clicks")
    st.markdown(
        '<div class="hint">'
        "<b>For the evaluator:</b> stay on this page. Click steps 1 → 6 in order. "
        "Each click prints a result in a green/yellow box under that step."
        "</div>",
        unsafe_allow_html=True,
    )

    st.markdown("#### Step 1 — What did the scanner find?")
    st.write("The engine already scanned the demo app. Click to reveal the findings in plain English.")
    if st.button("1️⃣ Show scan findings", type="primary"):
        st.session_state.demo_scan_open = True
        say(
            "Scanner ran on the demo app",
            f"Health {summary.health_score}% ({summary.letter_grade}). "
            f"{len(issues)} issues. Quality gate REJECTED because critical bugs exist.",
            "warn" if not summary.quality_gate_passed else "ok",
        )
        st.rerun()

    if st.session_state.demo_scan_open:
        st.success(
            f"**Scanner output:** {len(issues)} issues · "
            f"{summary.critical_count} critical · {summary.high_count} high · "
            f"gate {'PASSED' if summary.quality_gate_passed else 'REJECTED'}."
        )
        for issue in issues[:6]:
            st.write(
                f"- **[{issue.severity.value}]** `{issue.file_path}:{issue.line_number}` — {issue.title}"
            )
        if len(issues) > 6:
            st.caption(f"...and {len(issues) - 6} more. Open **Scan findings** in the sidebar for the full list.")

    st.markdown("---")
    st.markdown("#### Step 2 — Ask the RAG bot a question")
    st.write("This searches the indexed functions and answers with file + line citations.")
    if st.button("2️⃣ Ask: Where is the SQL injection?", type="primary"):
        q = "Where are SQL queries executed and are there SQL injection vulnerabilities?"
        with st.spinner("Searching the code index..."):
            st.session_state.demo_rag = qa_bot.answer_question(q, top_k=4)
        say("RAG answered your question", "The answer and cited files are shown under Step 2.", "ok")
        st.rerun()

    if st.session_state.demo_rag:
        rag = st.session_state.demo_rag
        st.success(f"**Question asked:** {rag['question']}")
        st.markdown(rag["answer"])
        st.markdown("**Files the bot used:**")
        for cit in rag.get("citations", []):
            st.code(
                f"{cit['file_path']}  {cit['name']}  {cit['lines']}  (similarity {cit['score']})\n\n{cit['snippet']}",
                language="python",
            )

    st.markdown("---")
    st.markdown("#### Step 3 — Preview an automatic fix")
    st.write("Picks the first issue and shows a git diff. Does **not** change files yet.")
    if st.button("3️⃣ Show a fix diff", type="primary"):
        if not issues:
            say("Nothing to fix", "The repository has no remaining issues.", "ok")
        else:
            target = issues[0]
            preview = fixer.generate_fix_for_issue(target)
            preview["issue_title"] = f"{target.title} in {target.file_path}:{target.line_number}"
            st.session_state.demo_fix = preview
            say("Fix preview ready", f"Showing a patch for {target.file_path}. Files are unchanged until you apply.", "ok")
        st.rerun()

    if st.session_state.demo_fix:
        fx = st.session_state.demo_fix
        if fx.get("success"):
            st.success(f"**Fix preview for:** {fx.get('issue_title', fx.get('file_path'))}")
            st.markdown(fx.get("explanation", ""))
            st.code(fx.get("unified_diff") or "# in-place replacement", language="diff")
            st.caption("To actually write this to disk, open **Apply a fix** in the sidebar.")
        else:
            st.error(fx.get("error", "Could not build a fix."))

    st.markdown("---")
    st.markdown("#### Step 4 — Generate unit tests")
    st.write("Builds a pytest suite for `calculator.py` (CodiumAI-style).")
    if st.button("4️⃣ Generate tests for calculator.py", type="primary"):
        with st.spinner("Writing pytest cases..."):
            gen = test_gen.generate_tests_for_file("calculator.py")
        st.session_state.demo_tests = gen
        if gen.get("success"):
            say("Tests generated", "A pytest file is shown under Step 4. Next, run it.", "ok")
        else:
            say("Test generation failed", gen.get("error", "Unknown error"), "err")
        st.rerun()

    if st.session_state.demo_tests:
        gen = st.session_state.demo_tests
        if gen.get("success"):
            st.success("**Generated pytest suite for calculator.py**")
            st.code(gen["test_code"], language="python")
        else:
            st.error(gen.get("error"))

    st.markdown("---")
    st.markdown("#### Step 5 — Run those tests")
    st.write("Executes pytest in a sandbox. Failures are expected on a vulnerable demo.")
    if st.button("5️⃣ Run pytest now", type="primary"):
        code = None
        if st.session_state.demo_tests and st.session_state.demo_tests.get("success"):
            code = st.session_state.demo_tests["test_code"]
        elif st.session_state.generated_test_code:
            code = st.session_state.generated_test_code
        if not code:
            say("Generate tests first", "Click Step 4 before Step 5.", "err")
        else:
            with st.spinner("Running pytest..."):
                run_res = TestRunner.run_test_code(code, selected_repo)
            st.session_state.demo_pytest = run_res
            say(
                "Pytest finished",
                run_res.get("summary", "See output below."),
                "ok" if run_res.get("success") else "warn",
            )
        st.rerun()

    if st.session_state.demo_pytest:
        run_res = st.session_state.demo_pytest
        if run_res.get("success"):
            st.success(run_res.get("summary", "Tests completed."))
        else:
            st.warning(run_res.get("summary", "Some tests failed — that is useful demo output."))
        st.code(run_res.get("stdout") or run_res.get("stderr") or "(no output)", language="text")

    st.markdown("---")
    st.markdown("#### Step 6 — Sweep.dev fix PR (CI/CD)")
    st.write("Builds a pull-request title, body, and diffs the way Sweep.dev would.")
    if st.button("6️⃣ Draft the Sweep.dev PR", type="primary"):
        with st.spinner("Drafting PR..."):
            st.session_state.demo_pr = sweep_bot.generate_automated_pull_request(issues)
        say(
            "Sweep PR drafted",
            f"Branch `{st.session_state.demo_pr.get('branch_name')}`. Body is under Step 6.",
            "ok",
        )
        st.rerun()

    if st.session_state.demo_pr:
        pr = st.session_state.demo_pr
        st.success(f"**Draft PR branch:** `{pr.get('branch_name')}`")
        st.write(f"**Title:** {pr.get('pr_title')}")
        st.markdown(pr.get("pr_body", ""))

# =========================================================================
# SCAN FINDINGS
# =========================================================================
elif page == "🩺 Scan findings":
    st.markdown("### Scanner findings")
    st.markdown(
        '<div class="hint">Open any row. You will see the bad line, why it is dangerous, and a proposed fix. '
        "This list is the live scan — no extra click needed unless you applied a fix.</div>",
        unsafe_allow_html=True,
    )

    f1, f2 = st.columns(2)
    with f1:
        severity_filter = st.selectbox("Severity", ["All", "CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"])
    with f2:
        category_filter = st.selectbox("Category", ["All", "SECURITY", "BUG", "CODE_QUALITY"])

    filtered = issues
    if severity_filter != "All":
        filtered = [i for i in filtered if i.severity.value == severity_filter]
    if category_filter != "All":
        filtered = [i for i in filtered if i.category.value == category_filter]

    st.info(f"**This view:** {len(filtered)} of {len(issues)} issues.")

    if not filtered:
        st.success("No issues match this filter. Set both dropdowns to All.")
    for issue in filtered:
        with st.expander(
            f"[{issue.severity.value}] {issue.title} — {issue.file_path}:{issue.line_number}",
            expanded=(issue.severity == Severity.CRITICAL),
        ):
            st.markdown(f"**What this means:** {issue.description}")
            st.markdown(f"**What to do:** `{issue.recommendation}`")
            if issue.cwe_id:
                st.markdown(f"**CWE:** `{issue.cwe_id}` · **Rule:** `{issue.rule_id}`")
            st.markdown("**Vulnerable code:**")
            st.code(issue.code_snippet, language="python")
            if issue.suggested_fix:
                st.markdown("**Proposed fix:**")
                st.code(issue.suggested_fix, language="python")
            st.caption("To write the fix into the file, go to **Apply a fix** in the sidebar.")

# =========================================================================
# ASK THE CODE
# =========================================================================
elif page == "🧠 Ask the code":
    st.markdown("### Ask the indexed repository")
    st.markdown(
        '<div class="hint">Click <b>one</b> question button. The bot answers on this same page with file citations. '
        "You can also type a custom question and press Ask.</div>",
        unsafe_allow_html=True,
    )

    SAMPLE_QUESTIONS = [
        ("SQL injection?", "Where are SQL queries executed and are there SQL injection vulnerabilities?"),
        ("Secrets & passwords?", "How is password hashing and authentication implemented, and what are the security risks?"),
        ("Division by zero?", "Analyze calculate_discount_tier for unhandled boundary conditions or division by zero."),
        ("List all bugs", "List all security vulnerabilities found across the repository with their file locations."),
    ]

    cols = st.columns(4)
    asked = None
    for col, (label, question) in zip(cols, SAMPLE_QUESTIONS):
        if col.button(label, use_container_width=True, type="primary"):
            asked = question

    custom = st.text_input("Or type your own question")
    if st.button("Ask RAG assistant", type="primary") and custom.strip():
        asked = custom.strip()

    if asked:
        with st.spinner("Searching indexed functions..."):
            result = qa_bot.answer_question(asked, top_k=4)
        history = list(st.session_state.rag_history)
        history.insert(0, result)
        st.session_state.rag_history = history[:6]
        say("RAG answer ready", f"Question: “{asked}”. Scroll this page — the answer is below.", "ok")
        st.rerun()

    if not st.session_state.rag_history:
        st.warning("No answer yet. Click a blue button above.")
    else:
        latest = st.session_state.rag_history[0]
        st.success(f"**Latest question:** {latest['question']}")
        st.markdown("#### Answer")
        st.markdown(latest["answer"])
        st.markdown("#### Cited files")
        if not latest.get("citations"):
            st.warning("No code chunks were retrieved.")
        for cit in latest.get("citations", []):
            with st.expander(
                f"{cit['file_path']} → {cit['name']} ({cit['lines']})  similarity {cit['score']}",
                expanded=True,
            ):
                st.code(cit["snippet"], language="python")
        if len(st.session_state.rag_history) > 1:
            st.markdown("#### Earlier questions")
            for older in st.session_state.rag_history[1:]:
                with st.expander(f"Q: {older['question']}"):
                    st.markdown(older["answer"])

# =========================================================================
# APPLY A FIX
# =========================================================================
elif page == "🩹 Apply a fix":
    st.markdown("### Apply a patch to a real file")
    st.markdown(
        '<div class="hint">1) Choose an issue. 2) Read the diff. 3) Click <b>Write this fix to disk</b>. '
        "You will see a green confirmation and the health score at the top will change after the next scan.</div>",
        unsafe_allow_html=True,
    )

    if st.session_state.applied_fixes:
        st.success("Already written this session:\n\n" + "\n".join(f"- {x}" for x in st.session_state.applied_fixes))

    if not issues:
        st.success("No issues left. The repository is clean.")
    else:
        labels = {
            f"[{i.severity.value}] {i.title}  ({i.file_path}:{i.line_number})": i for i in issues
        }
        chosen = st.selectbox("Choose one issue", list(labels.keys()))
        target = labels[chosen]
        preview = fixer.generate_fix_for_issue(target)

        if not preview.get("success"):
            st.error(preview.get("error", "Could not build a fix."))
        else:
            st.markdown(preview.get("explanation", ""))
            st.markdown("**Diff that will be applied:**")
            st.code(preview.get("unified_diff") or "# in-place replacement", language="diff")

            if st.button("Write this fix to disk", type="primary"):
                ok = fixer.apply_fix(target)
                if ok:
                    note = f"{target.file_path}:{target.line_number} — {target.title}"
                    st.session_state.applied_fixes = st.session_state.applied_fixes + [note]
                    get_retriever.clear()
                    say(
                        "File updated",
                        f"Wrote a fix into `{target.file_path}`. Health numbers at the top are from a fresh scan.",
                        "ok",
                    )
                else:
                    say("Fix failed", "The file could not be written. Check permissions.", "err")
                st.rerun()

# =========================================================================
# GENERATE TESTS
# =========================================================================
elif page == "🧪 Generate tests":
    st.markdown("### Generate and run pytest")
    st.markdown(
        '<div class="hint">Click <b>Generate</b> — the test file appears below and stays. '
        "Then click <b>Run pytest</b> — stdout stays on this page.</div>",
        unsafe_allow_html=True,
    )

    target_repo_path = Path(selected_repo)
    discovered = []
    if target_repo_path.exists():
        for p in target_repo_path.rglob("*.py"):
            if not any(ign in p.parts for ign in ["__pycache__", ".venv", "venv", "tests", ".git"]):
                discovered.append(str(p.relative_to(target_repo_path)))
    if not discovered:
        discovered = ["calculator.py"]

    chosen_file = st.selectbox("File to test", discovered)

    if st.button("Generate unit tests", type="primary"):
        with st.spinner(f"Writing tests for {chosen_file}..."):
            gen_res = test_gen.generate_tests_for_file(chosen_file)
        if gen_res.get("success"):
            st.session_state.generated_test_code = gen_res["test_code"]
            st.session_state.test_module = chosen_file
            st.session_state.test_run_result = None
            say("Tests generated", f"Suite for `{chosen_file}` is below. Next click Run pytest.", "ok")
        else:
            st.session_state.generated_test_code = None
            say("Generation failed", gen_res.get("error", "Unknown error"), "err")
        st.rerun()

    if not st.session_state.generated_test_code:
        st.warning("No tests yet. Choose a file and click **Generate unit tests**.")
    else:
        st.success(f"**Generated for:** `{st.session_state.test_module}`")
        edited = st.text_area("You can edit before running", value=st.session_state.generated_test_code, height=280)
        if st.button("Run pytest", type="primary"):
            with st.spinner("Running pytest..."):
                run_res = TestRunner.run_test_code(edited, selected_repo)
            st.session_state.test_run_result = run_res
            say(
                "Pytest finished",
                run_res.get("summary", "See output below."),
                "ok" if run_res.get("success") else "warn",
            )
            st.rerun()

        if st.session_state.test_run_result:
            run_res = st.session_state.test_run_result
            if run_res.get("success"):
                st.success(run_res.get("summary", "Tests completed."))
            else:
                st.warning(run_res.get("summary", "Some tests failed (normal on the demo app)."))
            st.markdown("**Pytest output:**")
            st.code(run_res.get("stdout") or run_res.get("stderr") or "(no output)", language="text")

# =========================================================================
# PLAYGROUND
# =========================================================================
elif page == "✨ Playground":
    st.markdown("### Paste Python — inspect AST or generate tests")
    st.markdown(
        '<div class="hint">Button 1 lists functions it found. Button 2 writes tests. Both stay on this page.</div>',
        unsafe_allow_html=True,
    )

    default_code = '''def transfer_balance(sender_balance: float, recipient_balance: float, transfer_amount: float):
    """Transfers money between two accounts."""
    if transfer_amount <= 0:
        raise ValueError("Transfer amount must be strictly positive")
    if sender_balance < transfer_amount:
        raise ValueError("Insufficient sender funds")
    return {
        "sender": sender_balance - transfer_amount,
        "recipient": recipient_balance + transfer_amount,
    }
'''
    snippet = st.text_area("Python snippet", value=default_code, height=220)

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Inspect AST", type="primary", use_container_width=True):
            try:
                tree = ast.parse(snippet)
                funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
                lines = [f"Parsed OK. Found {len(funcs)} function(s)."]
                for fn in funcs:
                    params = [a.arg for a in fn.args.args]
                    doc = ast.get_docstring(fn) or "no docstring"
                    lines.append(f"- `{fn.name}({', '.join(params)})` — {doc}")
                if not funcs:
                    lines.append("No `def` functions. Paste a function and try again.")
                st.session_state.ast_inspect_result = "\n".join(lines)
                say("AST inspect finished", f"Found {len(funcs)} function(s).", "ok")
            except Exception as exc:
                st.session_state.ast_inspect_result = f"Parse error: {exc}"
                say("Could not parse", str(exc), "err")
            st.rerun()
    with b2:
        if st.button("Generate tests for snippet", use_container_width=True):
            with st.spinner("Writing tests..."):
                st.session_state.custom_generated_tests = test_gen.generate_tests_from_code(
                    "custom_module", snippet
                )
            say("Playground tests ready", "Generated pytest is shown below.", "ok")
            st.rerun()

    if st.session_state.ast_inspect_result:
        st.markdown("#### AST result")
        st.success(st.session_state.ast_inspect_result)
    else:
        st.caption("AST result appears here after Inspect AST.")

    if st.session_state.custom_generated_tests:
        st.markdown("#### Generated tests")
        st.code(st.session_state.custom_generated_tests, language="python")
    else:
        st.caption("Generated tests appear here after Generate tests.")

# =========================================================================
# CI/CD
# =========================================================================
elif page == "🚀 CI/CD":
    st.markdown("### GitHub Actions + Sweep.dev")
    st.markdown(
        '<div class="hint">Left = real workflow file. Right = PR comment from this scan. '
        "Buttons below export SARIF and draft a Sweep PR — output stays here.</div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        st.markdown("#### Workflow file")
        workflow_path = ROOT_DIR / ".github" / "workflows" / "codebase_doctor.yml"
        if workflow_path.exists():
            st.code(workflow_path.read_text(encoding="utf-8"), language="yaml")
    with right:
        st.markdown("#### PR comment from current scan")
        st.markdown(generate_markdown_report(summary, issues, Path(selected_repo)))

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Build SARIF report", type="primary", use_container_width=True):
            st.session_state.sarif_text = json.dumps(generate_sarif(issues, Path(selected_repo)), indent=2)
            say("SARIF ready", "JSON is shown below. You can download it.", "ok")
            st.rerun()
    with c2:
        if st.button("Draft Sweep.dev fix PR", type="primary", use_container_width=True):
            with st.spinner("Drafting PR..."):
                st.session_state.sweep_pr = sweep_bot.generate_automated_pull_request(issues)
            pr = st.session_state.sweep_pr
            say("Sweep PR drafted", f"Branch `{pr.get('branch_name')}`. Scroll down.", "ok")
            st.rerun()

    if st.session_state.sarif_text:
        st.markdown("#### SARIF output")
        st.code(st.session_state.sarif_text[:4000], language="json")
        st.download_button("Download codebase-doctor.sarif", st.session_state.sarif_text, file_name="codebase-doctor.sarif")
    else:
        st.caption("Click **Build SARIF report** to show JSON here.")

    if st.session_state.sweep_pr:
        pr = st.session_state.sweep_pr
        st.markdown("#### Sweep.dev PR")
        st.success(f"Branch: `{pr.get('branch_name')}`")
        st.write(f"**Title:** {pr.get('pr_title')}")
        st.markdown(pr.get("pr_body", ""))
    else:
        st.caption("Click **Draft Sweep.dev fix PR** to show the PR here.")

# =========================================================================
# SLIDES
# =========================================================================
else:
    st.markdown("### Mid-semester slides")
    st.caption("Move the slider. The slide text changes immediately under it.")

    r1, r2 = st.columns(2)
    with r1:
        st.markdown(
            """
        #### A2 checklist
        - [x] C6 Progress vs Plan
        - [x] C7 Technical Understanding
        - [x] C8 Problem Solving
        - [x] C9 Documentation
        - [x] C10 Individual & Team Contribution
        """
        )
    with r2:
        st.markdown(
            """
        #### Files in `docs/`
        - PROJECT_CHARTER.md
        - PROJECT_TIMELINE.md
        - MID_SEM_PROGRESS_REPORT.md
        - MID_SEM_PRESENTATION_SLIDES.md
        """
        )

    slide_num = st.slider("Slide", 1, 8, 1)
    slides = {
        1: ("Title & Team", "**Project:** AI Codebase Doctor\n\n**Course:** CSE 4011 Intelligent Developer Tools and AI DevOps Workflows"),
        2: ("Problem", "Developers spend most of their time finding bugs, reading legacy code, and writing tests. This tool scans, explains, fixes, and tests in one place."),
        3: ("Architecture", "1. AST scanner (OWASP / CWE)\n2. RAG index of functions\n3. Fix diffs\n4. Pytest generation\n5. GitHub Actions + Sweep PR"),
        4: ("RAG (10%)", "AST-aware chunks, vector search, answers with `file.py#L12` citations."),
        5: ("Tests (5%)", "Happy path, edge cases, `pytest.raises`, sandbox runner."),
        6: ("CI/CD (10%)", "Quality gate, SARIF, Sweep.dev-style fix PR."),
        7: ("Live demo", "Use the **Live Demo** page: 6 buttons, each prints a result underneath."),
        8: ("Roadmap", "IDE extension, multi-repo, inline PR review comments."),
    }
    title, body = slides[slide_num]
    st.success(f"Showing **Slide {slide_num}: {title}** because the slider is on {slide_num}.")
    st.markdown(body)
