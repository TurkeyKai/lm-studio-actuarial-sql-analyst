"""Warm editorial HTML + SVG report for Local LM Studio Actuarial SQL Analyst."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .engine import SQLQueryResult


def _bar_svg(res: SQLQueryResult) -> str:
    if not res.rows or len(res.columns) < 2:
        return '<svg viewBox="0 0 600 80" width="100%" xmlns="http://www.w3.org/2000/svg"><rect width="600" height="80" rx="12" fill="#fffcf8" stroke="#efd8c2"/></svg>'
    vals = []
    for row in res.rows:
        try:
            vals.append((str(row[0]), float(row[-1])))
        except (TypeError, ValueError):
            vals.append((str(row[0]), 0.0))
    w, h = 720, 44 + len(vals) * 42
    max_v = max((abs(v) for _, v in vals), default=100.0) or 1.0
    bars = []
    for idx, (lbl, v) in enumerate(vals):
        y = 20 + idx * 42
        bw = (max(0.0, v) / max_v) * 420
        bars.append(
            f'<text x="16" y="{y + 18}" font-size="13" fill="#3d2b1f" font-weight="700">{lbl}</text>'
            f'<rect x="155" y="{y + 4}" width="{max(8.0, bw):.1f}" height="22" rx="6" fill="#c2410c"/>'
            f'<text x="{163 + max(8.0, bw):.1f}" y="{y + 19}" font-size="12" fill="#7c2d12" font-weight="700">{v:.1f}</text>'
        )
    return f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg"><rect width="{w}" height="{h}" rx="12" fill="#fffcf8" stroke="#efd8c2"/>{"".join(bars)}</svg>'


def generate_html_report(res: SQLQueryResult, output_path: Optional[Path] = None) -> str:
    ths = "".join(f"<th>{c}</th>" for c in res.columns)
    trs = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in res.rows)
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>Local LM Studio Actuarial SQL Analyst</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:linear-gradient(135deg,#fdfaf5,#fff4e6,#fae8d0);color:#3d2b1f;margin:0;padding:32px;}}
.wrap{{max-width:960px;margin:0 auto;background:#fffcf8;border:1px solid #efd8c2;border-radius:18px;padding:32px;}}
h1{{color:#7c2d12;margin-top:0;}} h2{{color:#9a3412;border-bottom:1px solid #efd8c2;padding-bottom:6px;}}
pre{{background:#fff7ed;border:1px solid #fed7aa;padding:12px 16px;border-radius:10px;overflow-x:auto;color:#7c2d12;}}
table{{width:100%;border-collapse:collapse;margin-top:12px;}} th,td{{padding:9px 12px;border-bottom:1px solid #f3e2cf;text-align:left;}} th{{background:#fff4e6;color:#7c2d12;}}
</style></head><body><div class="wrap">
<h1>Privacy-First Local LM Studio Actuarial SQL Analyst</h1>
<p><strong>Question:</strong> {res.question} &nbsp;|&nbsp; <strong>Engine Mode:</strong> <code>{res.mode}</code></p>
<pre>{res.sql}</pre>
<h2>Visual Metric Comparison ({res.columns[-1] if res.columns else ''})</h2>
{_bar_svg(res)}
<h2>SQLite Query Results</h2>
<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>
</div></body></html>"""
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
    return html
