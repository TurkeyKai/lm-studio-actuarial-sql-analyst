"""Unit tests for actuarial_sql."""

from __future__ import annotations

import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from actuarial_sql import (
    create_demo_actuarial_db,
    generate_html_report,
    is_safe_readonly_sql,
    nl_to_sql_with_lm_studio,
    run_actuarial_query,
)


class _MockHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_MockHTTPResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class TestActuarialSQL(unittest.TestCase):
    def test_readonly_sql_guard_blocks_mutations(self) -> None:
        self.assertTrue(is_safe_readonly_sql("SELECT line_of_business, SUM(earned_premium) FROM policies GROUP BY 1"))
        self.assertFalse(is_safe_readonly_sql("DROP TABLE policies"))
        self.assertFalse(is_safe_readonly_sql("DELETE FROM policies WHERE 1=1"))
        self.assertFalse(is_safe_readonly_sql("SELECT * FROM policies; DROP TABLE policies"))

    def test_offline_lob_loss_ratio_query(self) -> None:
        conn = create_demo_actuarial_db()
        res = run_actuarial_query(conn, "Show loss ratio by line of business", use_lm_studio=False)
        self.assertEqual(res.mode, "offline_fallback")
        self.assertEqual(len(res.rows), 4)
        self.assertIn("loss_ratio_pct", res.columns)

    def test_offline_province_query(self) -> None:
        conn = create_demo_actuarial_db()
        res = run_actuarial_query(conn, "Compare earned premium and loss ratio by province", use_lm_studio=False)
        provinces = {r[0] for r in res.rows}
        self.assertEqual(provinces, {"ON", "BC", "AB", "QC"})

    def test_lm_studio_live_mock_and_unsafe_sql_rejection_fallback(self) -> None:
        good_resp = _MockHTTPResponse({"choices": [{"message": {"content": "SELECT province, COUNT(*) FROM policies GROUP BY province"}}]})
        with patch("urllib.request.urlopen", return_value=good_resp):
            sql, mode = nl_to_sql_with_lm_studio("count policies by province")
        self.assertEqual(mode, "lm_studio_live")
        self.assertTrue(sql.startswith("SELECT"))

        # Malicious/mutating SQL from LLM must be rejected and safely fall back
        bad_resp = _MockHTTPResponse({"choices": [{"message": {"content": "DROP TABLE policies;"}}]})
        with patch("urllib.request.urlopen", return_value=bad_resp):
            sql_fb, mode_fb = nl_to_sql_with_lm_studio("show loss ratio by line")
        self.assertEqual(mode_fb, "offline_fallback")
        self.assertTrue(is_safe_readonly_sql(sql_fb))

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            _, mode_err = nl_to_sql_with_lm_studio("show top losses")
        self.assertEqual(mode_err, "offline_fallback")

    def test_empty_question_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            nl_to_sql_with_lm_studio("   ")

    def test_warm_svg_html_report_generation(self) -> None:
        conn = create_demo_actuarial_db()
        res = run_actuarial_query(conn, "Show loss ratio by line of business", use_lm_studio=False)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sql_report.html"
            doc = generate_html_report(res, output_path=out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", doc)
            self.assertIn("Actuarial SQL Analyst", doc)


if __name__ == "__main__":
    unittest.main()
