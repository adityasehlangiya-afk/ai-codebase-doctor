"""
Full pipeline demo - run all 4 steps on the sample vulnerable app.
"""
import sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(__file__))

REPO = 'demo_repos/sample_vulnerable_app'

# ====== STEP 1: VULNERABILITY SCAN ======
from ai_codebase_doctor.scanner.ast_analyzer import ASTCodeAnalyzer
from ai_codebase_doctor.scanner.health_metrics import HealthMetricsCalculator

analyzer = ASTCodeAnalyzer(REPO)
issues = analyzer.scan_repository()

print('=' * 60)
print('STEP 1: VULNERABILITY SCAN')
print('=' * 60)
for iss in issues:
    sev = iss.severity.value
    print(f"  [{sev}] {iss.file_path}:{iss.line_number} - {iss.rule_id}")
    print(f"           {iss.title}")
    print(f"           {iss.description}")
    print()

health = HealthMetricsCalculator.calculate(issues)
print(f"  Health Score : {health.health_score}/100  Grade: {health.letter_grade}")
print(f"  Critical     : {health.critical_count}")
print(f"  Tech Debt    : {health.tech_debt_hours:.1f} hours")
print(f"  Quality Gate : {'PASSED' if health.quality_gate_passed else 'FAILED'}")
print()

# ====== STEP 2: RAG Q&A ======
from ai_codebase_doctor.rag.retriever import CodebaseRetriever
from ai_codebase_doctor.rag.qa_bot import CodebaseQABot

retriever = CodebaseRetriever(REPO)
retriever.index_repository()
bot = CodebaseQABot(retriever)
answer = bot.answer_question('Where is SQL injection happening in this codebase?')

print('=' * 60)
print('STEP 2: RAG Q&A')
print('=' * 60)
print("  Question: Where is SQL injection happening?")
if isinstance(answer, dict):
    ans_text = answer.get("answer", str(answer))[:600]
    cites = answer.get("citations", [])
else:
    ans_text = str(answer)[:600]
    cites = []
print(f"  Answer  : {ans_text}")
print(f"  Sources : {len(cites)} citations")
for c in cites[:3]:
    print(f"           - {c}")
print()

# ====== STEP 3: AUTO FIX ======
from ai_codebase_doctor.fixer.fix_generator import CodeFixGenerator
fixer = CodeFixGenerator(REPO)
sql_issues = [i for i in issues if 'sql' in i.rule_id.lower() or 'sql' in i.title.lower() or 'injection' in i.title.lower()]
if sql_issues:
    sql_issue = sql_issues[0]
    fix = fixer.generate_fix_for_issue(sql_issue)
    print('=' * 60)
    print('STEP 3: AUTO FIX (for SQL Injection)')
    print('=' * 60)
    print(f"  Issue: {sql_issue.file_path}:{sql_issue.line_number} - {sql_issue.title}")
    print("  Fix diff:")
    if isinstance(fix, dict):
        diff_text = fix.get('diff', fix.get('diff_patch', str(fix)))
    elif isinstance(fix, str):
        diff_text = fix
    else:
        diff_text = str(fix)
    diff_lines = diff_text.split('\n')
    for line in diff_lines[:20]:
        print(f"    {line}")
    if len(diff_lines) > 20:
        print(f"    ... ({len(diff_lines) - 20} more lines)")
else:
    print("  No SQL injection issue found to fix.")
print()

# ====== STEP 4: TEST GENERATION ======
from ai_codebase_doctor.testing.test_generator import UnitTestGenerator
tgen = UnitTestGenerator(REPO)
test_result = tgen.generate_tests_for_file('database.py')

print('=' * 60)
print('STEP 4: TEST GENERATION (for database.py)')
print('=' * 60)
if isinstance(test_result, dict):
    test_code = test_result.get('test_code', test_result.get('code', str(test_result)))
else:
    test_code = str(test_result)
lines = test_code.split('\n')
for l in lines[:30]:
    print(f"    {l}")
if len(lines) > 30:
    print(f"    ... ({len(lines) - 30} more lines)")
print()

print('=' * 60)
print('ALL 4 STEPS COMPLETE - This is the full pipeline.')
print('=' * 60)
