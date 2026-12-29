"""Privacy-first Local LM Studio Natural-Language-to-SQL Actuarial Portfolio Analyst."""

from .engine import (
    SQLQueryResult,
    create_demo_actuarial_db,
    is_safe_readonly_sql,
    nl_to_sql_with_lm_studio,
    run_actuarial_query,
)
from .report import generate_html_report

__all__ = [
    "SQLQueryResult",
    "create_demo_actuarial_db",
    "is_safe_readonly_sql",
    "nl_to_sql_with_lm_studio",
    "run_actuarial_query",
    "generate_html_report",
]
