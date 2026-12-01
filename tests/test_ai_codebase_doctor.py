"""
Test suite verifying AI Codebase Doctor core components.
"""
import pytest
from pathlib import Path

from ai_codebase_doctor.scanner.ast_analyzer import ASTCodeAnalyzer
from ai_codebase_doctor.scanner.health_metrics import HealthMetricsCalculator
from ai_codebase_doctor.rag.retriever import CodebaseRetriever
from ai_codebase_doctor.rag.qa_bot import CodebaseQABot
from ai_codebase_doctor.fixer.fix_generator import CodeFixGenerator
from ai_codebase_doctor.testing.test_generator import UnitTestGenerator
from ai_codebase_doctor.testing.test_runner import TestRunner
from ai_codebase_doctor.cicd.sweep_bot import SweepRemediationBot

DEMO_DIR = Path(__file__).resolve().parent.parent / "demo_repos" / "sample_vulnerable_app"

def test_ast_scanner_finds_vulnerabilities():
    analyzer = ASTCodeAnalyzer(str(DEMO_DIR))
    issues = analyzer.scan_repository()
    assert len(issues) >= 5
    
    rule_ids = {i.rule_id for i in issues}
    assert "SEC001" in rule_ids  # SQL Injection
    assert "SEC002" in rule_ids  # Hardcoded secret
    assert "SEC004" in rule_ids  # Command Injection

def test_health_metrics_calculation():
    analyzer = ASTCodeAnalyzer(str(DEMO_DIR))
    issues = analyzer.scan_repository()
    summary = HealthMetricsCalculator.calculate(issues)
    
    assert summary.critical_count > 0
    assert summary.health_score < 75.0
    assert summary.quality_gate_passed is False

def test_rag_retrieval_and_qa_bot():
    retriever = CodebaseRetriever(str(DEMO_DIR))
    retriever.index_repository()
    
    assert retriever.indexed_files_count >= 3
    assert retriever.total_chunks_count > 0
    
    qa_bot = CodebaseQABot(retriever)
    result = qa_bot.answer_question("Where are SQL queries executed?")
    
    assert "answer" in result
    assert len(result["citations"]) > 0
    assert any("database.py" in c["file_path"] for c in result["citations"])

def test_fix_generator():
    analyzer = ASTCodeAnalyzer(str(DEMO_DIR))
    issues = analyzer.scan_repository()
    sql_issue = next(i for i in issues if i.rule_id == "SEC001")
    
    fixer = CodeFixGenerator(str(DEMO_DIR))
    fix_res = fixer.generate_fix_for_issue(sql_issue)
    
    assert fix_res["success"] is True
    assert "unified_diff" in fix_res

def test_unit_test_generator_and_sandbox_runner():
    generator = UnitTestGenerator(str(DEMO_DIR))
    gen_res = generator.generate_tests_for_file("calculator.py")
    
    assert gen_res["success"] is True
    assert "def test_" in gen_res["test_code"]
    
    # Run in sandbox
    run_res = TestRunner.run_test_code(gen_res["test_code"], str(DEMO_DIR))
    assert run_res["exit_code"] == 0
    assert run_res["success"] is True

def test_sweep_bot_pull_request_generation():
    analyzer = ASTCodeAnalyzer(str(DEMO_DIR))
    issues = analyzer.scan_repository()
    
    sweep_bot = SweepRemediationBot(str(DEMO_DIR))
    pr = sweep_bot.generate_automated_pull_request(issues)
    
    assert "sweep/ai-doctor-remediation-patch" in pr["branch_name"]
    assert "Sweep.dev" in pr["pr_body"]
    assert pr["remediations_count"] > 0
