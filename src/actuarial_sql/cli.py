"""CLI for Local LM Studio Actuarial SQL Analyst."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from .engine import create_demo_actuarial_db, run_actuarial_query
from .report import generate_html_report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Privacy-First Local LM Studio Actuarial NL-to-SQL Analyst")
    parser.add_argument("--question", default="Show loss ratio by line of business", help="Natural language actuarial question")
    parser.add_argument("--lm-studio", action="store_true", help="Use local LM Studio to generate SQL")
    parser.add_argument("--lm-studio-url", default="http://localhost:1234/v1")
    parser.add_argument("--model", default="local-model")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    conn = create_demo_actuarial_db()
    res = run_actuarial_query(conn, args.question, use_lm_studio=args.lm_studio, base_url=args.lm_studio_url, model=args.model)
    print(f"=== Actuarial SQL Analyst [{res.mode}] ===")
    print(f"  Q: {res.question}")
    print(f"  SQL: {res.sql}")
    print("  " + " | ".join(res.columns))
    for r in res.rows:
        print("  " + " | ".join(str(x) for x in r))
    if args.report is not None:
        generate_html_report(res, output_path=args.report)
        print(f"Saved HTML report to {args.report}")
    return 0
