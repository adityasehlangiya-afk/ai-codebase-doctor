"""
Health Score, Severity Aggregation, and Technical Debt Calculator.
"""
from typing import List, Dict, Any
from pydantic import BaseModel
from ai_codebase_doctor.scanner.rules import Issue, Severity, Category
from ai_codebase_doctor.config import DEFAULT_PASSING_HEALTH_SCORE, MAX_ALLOWED_CRITICAL_BUGS

class ScanSummary(BaseModel):
    health_score: float
    letter_grade: str
    total_issues: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    security_count: int
    bug_count: int
    quality_count: int
    tech_debt_hours: float
    quality_gate_passed: bool
    quality_gate_reasons: List[str]

class HealthMetricsCalculator:
    SEVERITY_DEDUCTIONS = {
        Severity.CRITICAL: 25.0,
        Severity.HIGH: 12.0,
        Severity.MEDIUM: 5.0,
        Severity.LOW: 2.0,
        Severity.INFO: 0.5
    }

    TECH_DEBT_HOURS = {
        Severity.CRITICAL: 4.0,
        Severity.HIGH: 2.5,
        Severity.MEDIUM: 1.0,
        Severity.LOW: 0.5,
        Severity.INFO: 0.2
    }

    @classmethod
    def calculate(cls, issues: List[Issue]) -> ScanSummary:
        crit = sum(1 for i in issues if i.severity == Severity.CRITICAL)
        high = sum(1 for i in issues if i.severity == Severity.HIGH)
        med = sum(1 for i in issues if i.severity == Severity.MEDIUM)
        low = sum(1 for i in issues if i.severity == Severity.LOW)
        info = sum(1 for i in issues if i.severity == Severity.INFO)

        sec = sum(1 for i in issues if i.category == Category.SECURITY)
        bugs = sum(1 for i in issues if i.category == Category.BUG)
        qual = sum(1 for i in issues if i.category == Category.CODE_QUALITY)

        # Base score 100, deducted per issue
        penalty = (
            crit * cls.SEVERITY_DEDUCTIONS[Severity.CRITICAL] +
            high * cls.SEVERITY_DEDUCTIONS[Severity.HIGH] +
            med * cls.SEVERITY_DEDUCTIONS[Severity.MEDIUM] +
            low * cls.SEVERITY_DEDUCTIONS[Severity.LOW] +
            info * cls.SEVERITY_DEDUCTIONS[Severity.INFO]
        )
        score = max(0.0, round(100.0 - penalty, 1))

        # Letter Grade
        if score >= 90:
            grade = "A+"
        elif score >= 80:
            grade = "A"
        elif score >= 70:
            grade = "B"
        elif score >= 55:
            grade = "C"
        elif score >= 40:
            grade = "D"
        else:
            grade = "F"

        # Tech Debt in developer hours
        debt = (
            crit * cls.TECH_DEBT_HOURS[Severity.CRITICAL] +
            high * cls.TECH_DEBT_HOURS[Severity.HIGH] +
            med * cls.TECH_DEBT_HOURS[Severity.MEDIUM] +
            low * cls.TECH_DEBT_HOURS[Severity.LOW] +
            info * cls.TECH_DEBT_HOURS[Severity.INFO]
        )

        # Quality Gate Check
        reasons = []
        passed = True
        if crit > MAX_ALLOWED_CRITICAL_BUGS:
            passed = False
            reasons.append(f"Found {crit} CRITICAL vulnerabilities (Threshold: {MAX_ALLOWED_CRITICAL_BUGS}).")
        if score < DEFAULT_PASSING_HEALTH_SCORE:
            passed = False
            reasons.append(f"Overall health score {score}% is below required {DEFAULT_PASSING_HEALTH_SCORE}%.")

        return ScanSummary(
            health_score=score,
            letter_grade=grade,
            total_issues=len(issues),
            critical_count=crit,
            high_count=high,
            medium_count=med,
            low_count=low,
            info_count=info,
            security_count=sec,
            bug_count=bugs,
            quality_count=qual,
            tech_debt_hours=round(debt, 1),
            quality_gate_passed=passed,
            quality_gate_reasons=reasons
        )
