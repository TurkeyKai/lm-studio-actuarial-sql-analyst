"""Zero-dependency SQLite Actuarial NL-to-SQL Analyst with Read-Only Guard & LM Studio."""

from __future__ import annotations

import json
import re
import sqlite3
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, List, Tuple


@dataclass(frozen=True)
class SQLQueryResult:
    question: str
    sql: str
    mode: str
    columns: List[str]
    rows: List[Tuple[Any, ...]]


SCHEMA_SQL = """
CREATE TABLE policies (
    policy_id TEXT PRIMARY KEY,
    line_of_business TEXT NOT NULL,
    province TEXT NOT NULL,
    earned_premium REAL NOT NULL,
    incurred_loss REAL NOT NULL,
    claim_count INTEGER NOT NULL
);
"""

DEMO_ROWS = [
    ("POL-101", "Auto", "ON", 2200.0, 1450.0, 1),
    ("POL-102", "Auto", "ON", 1950.0, 3100.0, 2),
    ("POL-103", "Auto", "BC", 2400.0, 900.0, 1),
    ("POL-104", "Property", "ON", 1600.0, 420.0, 0),
    ("POL-105", "Property", "AB", 1850.0, 2900.0, 1),
    ("POL-106", "Property", "QC", 1300.0, 500.0, 1),
    ("POL-107", "Life", "ON", 1100.0, 0.0, 0),
    ("POL-108", "Life", "BC", 1250.0, 0.0, 0),
    ("POL-109", "Commercial", "ON", 8500.0, 6100.0, 2),
    ("POL-110", "Commercial", "AB", 7200.0, 4800.0, 1),
]

FORBIDDEN_SQL = re.compile(r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|ATTACH|DETACH|PRAGMA|CREATE|REPLACE|VACUUM)\b", re.IGNORECASE)


def create_demo_actuarial_db(db_path: str = ":memory:") -> sqlite3.Connection:
    """Create a local SQLite actuarial portfolio database pre-populated with Canadian P&C/Life policies."""
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL)
    conn.executemany("INSERT INTO policies VALUES (?, ?, ?, ?, ?, ?)", DEMO_ROWS)
    conn.commit()
    return conn


def is_safe_readonly_sql(sql: str) -> bool:
    """Enforce strict single-statement SELECT-only safety guard against mutating SQL."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        return False
    if ";" in cleaned:
        return False
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return False
    if FORBIDDEN_SQL.search(cleaned):
        return False
    return True


def _deterministic_nl_to_sql(question: str) -> str:
    q = question.lower()
    if "province" in q or "ontario" in q or "region" in q:
        return (
            "SELECT province, COUNT(*) AS policies, ROUND(SUM(earned_premium), 2) AS earned_premium, "
            "ROUND(SUM(incurred_loss), 2) AS incurred_loss, "
            "ROUND(100.0 * SUM(incurred_loss) / SUM(earned_premium), 1) AS loss_ratio_pct "
            "FROM policies GROUP BY province ORDER BY loss_ratio_pct DESC"
        )
    if "top" in q or "worst" in q or "largest" in q:
        return (
            "SELECT policy_id, line_of_business, province, earned_premium, incurred_loss, "
            "ROUND(100.0 * incurred_loss / earned_premium, 1) AS loss_ratio_pct "
            "FROM policies ORDER BY incurred_loss DESC LIMIT 5"
        )
    return (
        "SELECT line_of_business, COUNT(*) AS policies, ROUND(SUM(earned_premium), 2) AS earned_premium, "
        "ROUND(SUM(incurred_loss), 2) AS incurred_loss, "
        "ROUND(100.0 * SUM(incurred_loss) / SUM(earned_premium), 1) AS loss_ratio_pct "
        "FROM policies GROUP BY line_of_business ORDER BY loss_ratio_pct DESC"
    )


def nl_to_sql_with_lm_studio(
    question: str,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 8.0,
) -> Tuple[str, str]:
    """Translate an actuarial English/Chinese question into safe read-only SQLite SQL via LM Studio."""
    if not question.strip():
        raise ValueError("question must be non-empty")

    prompt = (
        "Return ONLY one valid SQLite SELECT query (no markdown fences) for table "
        "`policies(policy_id, line_of_business, province, earned_premium, incurred_loss, claim_count)`. "
        f"Question: {question}"
    )
    payload = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.0, "max_tokens": 160}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            raw = data["choices"][0]["message"]["content"].strip()
            raw = re.sub(r"^```sql\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
            if is_safe_readonly_sql(raw):
                return raw, "lm_studio_live"
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        pass
    return _deterministic_nl_to_sql(question), "offline_fallback"


def run_actuarial_query(
    conn: sqlite3.Connection,
    question: str,
    use_lm_studio: bool = False,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
) -> SQLQueryResult:
    """Generate safe SQL (via LM Studio or offline fallback), validate read-only, and execute on SQLite."""
    if use_lm_studio:
        sql, mode = nl_to_sql_with_lm_studio(question, base_url=base_url, model=model)
    else:
        sql, mode = _deterministic_nl_to_sql(question), "offline_fallback"

    if not is_safe_readonly_sql(sql):
        raise ValueError(f"Blocked unsafe SQL statement: {sql}")

    cur = conn.execute(sql)
    cols = [d[0] for d in (cur.description or [])]
    rows = cur.fetchall()
    return SQLQueryResult(question=question, sql=sql, mode=mode, columns=cols, rows=rows)
