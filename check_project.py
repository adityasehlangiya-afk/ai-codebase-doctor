"""Quick full end-to-end health check for AI Codebase Doctor."""
import sys
sys.path.insert(0, ".")

results = {}

try:
    from ai_codebase_doctor.scanner.ast_analyzer import ASTCodeAnalyzer
    from ai_codebase_doctor.scanner.health_metrics import HealthMetricsCalculator
    repo = "demo_repos/sample_vulnerable_app"
    analyzer = ASTCodeAnalyzer(repo)
    issues = analyzer.scan_repository()
    summary = HealthMetricsCalculator.calculate(issues)
    results["1. Scanner"] = f"OK - {summary.total_issues} issues, {summary.critical_count} critical, Health={summary.health_score}% ({summary.letter_grade})"
except Exception as e:
    results["1. Scanner"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.rag.retriever import CodebaseRetriever
    retriever = CodebaseRetriever(repo)
    retriever.index_repository()
    results["2. RAG Indexer"] = f"OK - {retriever.indexed_files_count} files, {retriever.total_chunks_count} chunks"
except Exception as e:
    results["2. RAG Indexer"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.rag.qa_bot import CodebaseQABot
    qa = CodebaseQABot(retriever)
    r = qa.answer_question("Where is SQL injection?", top_k=3)
    results["3. RAG Q&A Bot"] = f"OK - {len(r['citations'])} citations returned"
except Exception as e:
    results["3. RAG Q&A Bot"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.fixer.fix_generator import CodeFixGenerator
    sql_issue = next((i for i in issues if i.rule_id == "SEC001"), None)
    if sql_issue:
        fixer = CodeFixGenerator(repo)
        fix = fixer.generate_fix_for_issue(sql_issue)
        results["4. Fix Generator"] = f"OK - diff has {len(fix['unified_diff'].splitlines())} lines"
    else:
        results["4. Fix Generator"] = "SKIP - no SEC001 issue found"
except Exception as e:
    results["4. Fix Generator"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.testing.test_generator import UnitTestGenerator
    gen = UnitTestGenerator(repo)
    r = gen.generate_tests_for_file("calculator.py")
    count = r["test_code"].count("def test_")
    results["5. Test Generator"] = f"OK - {count} test functions generated"
except Exception as e:
    results["5. Test Generator"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.testing.test_runner import TestRunner
    gen_result = gen.generate_tests_for_file("calculator.py")
    run = TestRunner.run_test_code(gen_result["test_code"], repo)
    results["6. Test Runner"] = f"{'OK' if run['success'] else 'FAILED'} - exit_code={run['exit_code']}"
except Exception as e:
    results["6. Test Runner"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.cicd.sweep_bot import SweepRemediationBot
    sweep = SweepRemediationBot(repo)
    pr = sweep.generate_automated_pull_request(issues)
    results["7. Sweep Bot"] = f"OK - branch={pr['branch_name']}, remediations={pr['remediations_count']}"
except Exception as e:
    results["7. Sweep Bot"] = f"FAILED - {e}"

try:
    from ai_codebase_doctor.llm.provider import LLMProvider
    llm = LLMProvider(provider="offline_expert")
    r = llm.generate("explain SQL injection")
    results["8. LLM Provider"] = f"OK - provider={llm.provider}, response_len={len(r)}"
except Exception as e:
    results["8. LLM Provider"] = f"FAILED - {e}"

print("\n" + "="*55)
print("   AI CODEBASE DOCTOR - FULL COMPONENT STATUS CHECK")
print("="*55)
all_ok = True
for name, status in results.items():
    icon = "[OK]" if status.startswith("OK") or status.startswith("SKIP") else "[FAIL]"
    if "[FAIL]" in icon:
        all_ok = False
    print(f"  {icon}  {name}: {status}")

print("="*55)
if all_ok:
    print("  RESULT: ALL SYSTEMS OPERATIONAL - Project Running 100%")
else:
    print("  RESULT: SOME COMPONENTS NEED ATTENTION")
print("="*55 + "\n")
