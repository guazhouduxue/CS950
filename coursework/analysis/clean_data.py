"""Step 04: clean the March 2025 Steam snapshot without changing the source.

Run: python3 analysis/clean_data.py
The output keeps one row per AppID and records every rule in an audit file.
"""
from __future__ import annotations

import ast
import csv
import json
import math
from collections import Counter
from datetime import date

from project_paths import ROOT, RAW, CLEANED, PREPARATION
SOURCE = RAW / "games_march2025_cleaned.csv"
OUTPUT = CLEANED
AUDIT = PREPARATION / "cleaning_audit.json"
REPORT = PREPARATION / "04_cleaning_report.md"
SNAPSHOT_END = date(2025, 3, 31)
FIELDS = [
    "appid", "name", "release_date", "price", "dlc_count", "achievements",
    "genres", "supported_languages", "windows", "mac", "linux",
    "positive", "negative", "num_reviews_total", "pct_pos_total",
    "metacritic_score", "estimated_owners", "median_playtime_forever",
]
COUNT_FIELDS = ("dlc_count", "achievements", "positive", "negative", "num_reviews_total", "median_playtime_forever")


def clean_nonnegative(value: str, *, integer: bool = False) -> str:
    """Return a numeric value or an empty cell for missing/sentinel values."""
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(parsed) or parsed < 0 or (integer and not parsed.is_integer()):
        return ""
    return value


def clean_list(value: str) -> str:
    """CSV stores lists as text; parse them before treating items as features."""
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return ""
    if not isinstance(parsed, list) or not parsed or not all(isinstance(item, str) for item in parsed):
        return ""
    return repr(parsed)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    PREPARATION.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    seen = set()
    with SOURCE.open(encoding="utf-8-sig", newline="") as source, OUTPUT.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=FIELDS)
        writer.writeheader()
        for raw in csv.DictReader(source):
            counts["source_rows"] += 1
            appid = raw["appid"].strip()
            # AppID identifies the unit of analysis. Keep the first occurrence
            # and record any removal so the final sample size is reproducible.
            if not appid or appid in seen:
                counts["excluded_missing_or_duplicate_id"] += 1
                continue
            seen.add(appid)
            row = {field: raw[field].strip() for field in FIELDS}

            try:
                released = date.fromisoformat(row["release_date"])
                if released > SNAPSHOT_END:
                    raise ValueError("release after snapshot")
            except ValueError:
                row["release_date"] = ""
                counts["invalid_release_date"] += 1

            for field in ("price", "metacritic_score", "pct_pos_total", *COUNT_FIELDS):
                cleaned = clean_nonnegative(row[field], integer=field in COUNT_FIELDS)
                if cleaned != row[field]:
                    counts[f"invalid_{field}"] += 1
                row[field] = cleaned
            # Percentages are bounded by 100. A zero Metacritic score usually
            # denotes no published score, so preserve the raw value for audit.
            if row["pct_pos_total"] and float(row["pct_pos_total"]) > 100:
                row["pct_pos_total"] = ""
                counts["invalid_pct_pos_total"] += 1
            if row["metacritic_score"] and float(row["metacritic_score"]) > 100:
                row["metacritic_score"] = ""
                counts["invalid_metacritic_score"] += 1

            for field in ("genres", "supported_languages"):
                cleaned = clean_list(row[field])
                if not cleaned:
                    counts[f"missing_or_invalid_{field}"] += 1
                row[field] = cleaned
            for field in ("windows", "mac", "linux"):
                if row[field].lower() not in ("true", "false"):
                    row[field] = ""
                    counts[f"invalid_{field}"] += 1

            # Keep source-reported total and the two vote counts separately.
            # They often differ, so the total measures attention while the
            # two vote counts define the reception ratio.
            if row["positive"] and row["negative"]:
                votes = int(row["positive"]) + int(row["negative"])
                if votes == 0:
                    counts["zero_positive_negative_total"] += 1
                if row["num_reviews_total"] and votes != int(row["num_reviews_total"]):
                    counts["reported_total_differs_from_votes"] += 1
            # Zero playtime may mean no observed activity or unavailable data.
            # Keep the zero in this cleaned file and decide its use in Step 07.
            if row["median_playtime_forever"] == "0":
                counts["zero_median_playtime_retained"] += 1
            writer.writerow(row)
            counts["output_rows"] += 1

    audit = {
        "source": str(SOURCE.relative_to(ROOT)),
        "output": str(OUTPUT.relative_to(ROOT)),
        "integration": "No join. The 2025 snapshot is the main dataset; the 2024 snapshot is reserved for a separate robustness check.",
        "rules": {
            "id": "One row per AppID; exclude missing or duplicate IDs.",
            "date": "Set malformed dates or dates after 2025-03-31 to missing.",
            "numeric": "Set negative, non-finite, and invalid count values to missing. In particular, -1 is a missing sentinel.",
            "lists": "Parse genres and language lists; empty or malformed lists become missing.",
            "votes": "Keep positive and negative counts for reception; keep num_reviews_total separately for attention.",
            "zero_values": "Preserve zero price, votes, and playtime; their interpretation depends on the field.",
        },
        "counts": dict(counts),
    }
    AUDIT.write_text(json.dumps(audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = [
        "# Step 04 — Data Cleaning & Integration", "",
        f"输入为 `{SOURCE.relative_to(ROOT)}`，输出为 `{OUTPUT.relative_to(ROOT)}`。原始文件保持不变。清洗前 {counts['source_rows']:,} 行，清洗后 {counts['output_rows']:,} 行。详细规则和计数见 `cleaning_audit.json`。", "",
        "| 检查或处理 | 记录数 | 决策 |", "|---|---:|---|",
        f"| 缺失或重复 AppID | {counts['excluded_missing_or_duplicate_id']:,} | 排除整行 |",
        f"| 无效发布日期 | {counts['invalid_release_date']:,} | 日期设为空 |",
        f"| 无效 `num_reviews_total` | {counts['invalid_num_reviews_total']:,} | `-1` 等无效值设为空 |",
        f"| 无效 `pct_pos_total` | {counts['invalid_pct_pos_total']:,} | 设为空；口碑另由正负面评论计算 |",
        f"| 空或无效 `genres` | {counts['missing_or_invalid_genres']:,} | 设为空，待特征处理 |",
        f"| 空或无效 `supported_languages` | {counts['missing_or_invalid_supported_languages']:,} | 设为空，待特征处理 |",
        f"| 评论总数与正负面评论合计不同 | {counts['reported_total_differs_from_votes']:,} | 两种口径分别保留 |",
        f"| 游玩时长中位数为零 | {counts['zero_median_playtime_retained']:,} | 原值保留，待特征处理 |",
        "", "## 数据整合", "",
        "主分析只使用 2025 年 3 月快照，因此本步没有跨文件合并。2024 年 5 月快照留作单独的稳健性检查；如使用它，需按 AppID 匹配并先核对两个快照的字段口径。", "",
        "## 下一步", "",
        "Step 05 在清洗后的数据上做探索性分析。Step 06 为预测任务保留独立测试集；凡需从数据估计的插补、缩放、类别编码等步骤，留在 Step 07，仅用训练集拟合。", "",
    ]
    REPORT.write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {OUTPUT}, {AUDIT}, and {REPORT}")


if __name__ == "__main__":
    main()
