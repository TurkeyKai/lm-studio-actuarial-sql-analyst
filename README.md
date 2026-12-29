# Privacy-First Local LM Studio Actuarial SQL Analyst (`lm-studio-actuarial-sql-analyst`)

> **Beginner-Friendly Bilingual Guide (English Primary + 中文详解)**  
> A **zero-dependency** local **Natural-Language-to-SQL** actuarial portfolio analyst powered by Python's built-in `sqlite3` and **LM Studio (`http://localhost:1234/v1`)** — ask plain English/Chinese questions about loss ratios by line of business or Canadian province, protected by a strict **read-only `SELECT` SQL safety guard** and automatic offline fallback.  
> 零依赖本地隐私优先的**自然语言转 SQL 精算组合分析师**：基于 Python 内置 SQLite 与本地 **LM Studio**，直接用自然语言查询各险种与加拿大各省的赔付率（Loss Ratio），内置严格只读 `SELECT` 安全防护与离线回退。

---

## Step-by-Step Quickstart | 零基础分步运行指南

```bash
git clone https://github.com/TurkeyKai/lm-studio-actuarial-sql-analyst.git
cd lm-studio-actuarial-sql-analyst
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m actuarial_sql --report docs/sample_sql_report.html
open docs/sample_sql_report.html
```

---

## Author | 作者

**Kai Teng (滕凯)** — Honours B.Sc. Specialist in Actuarial Science, University of Toronto · SOA Affiliate Member · [Portfolio](https://turkeykai.github.io)
