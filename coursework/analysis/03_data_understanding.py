"""Step 03: inspect raw Steam snapshot fields before modeling.

Run: python3 analysis/03_data_understanding.py
"""
from __future__ import annotations

import ast
import csv
import math
from collections import Counter, defaultdict
from datetime import date

from project_paths import ROOT, RAW, PREPARATION
SOURCE = RAW / "games_march2025_cleaned.csv"
OUT = PREPARATION
NUMERIC = ["price", "required_age", "dlc_count", "achievements", "metacritic_score", "user_score", "positive", "negative", "estimated_owners", "average_playtime_forever", "median_playtime_forever", "peak_ccu", "pct_pos_total", "num_reviews_total"]
LISTS = ["genres", "categories", "supported_languages", "full_audio_languages", "developers", "publishers", "tags"]
BOOLS = ["windows", "mac", "linux"]
FOCUS = ["appid", "release_date", "price", "genres", "supported_languages", "windows", "mac", "linux", "achievements", "dlc_count", "positive", "negative", "num_reviews_total", "pct_pos_total", "metacritic_score"]


def parsed_number(value: str) -> float | None:
    try:
        result = float(value)
    except (ValueError, TypeError):
        return None
    return result if math.isfinite(result) else None


def parsed_list(value: str) -> list | None:
    try:
        result = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return None
    return result if isinstance(result, list) else None


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = defaultdict(Counter)
    values = defaultdict(list)
    genre_counts = Counter()
    ids = set()
    with SOURCE.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        fields = reader.fieldnames or []
        for row in reader:
            summary["all"]["rows"] += 1
            appid = row["appid"]
            if appid in ids:
                summary["appid"]["duplicate"] += 1
            ids.add(appid)
            for field in fields:
                raw = row[field].strip()
                if not raw:
                    summary[field]["empty"] += 1
                if field in NUMERIC:
                    number = parsed_number(raw)
                    if number is None:
                        summary[field]["non_numeric"] += 1
                    elif number < 0:
                        summary[field]["negative"] += 1
                    else:
                        values[field].append(number)
                        if number == 0:
                            summary[field]["zero"] += 1
                elif field in LISTS:
                    items = parsed_list(raw)
                    if items is None:
                        summary[field]["unparseable_list"] += 1
                    elif not items:
                        summary[field]["empty_list"] += 1
                    else:
                        if field == "genres":
                            genre_counts.update(items)
                        if field == "supported_languages":
                            values["language_count"].append(len(items))
                elif field in BOOLS and raw.lower() not in ("true", "false"):
                    summary[field]["invalid_boolean"] += 1
            try:
                released = date.fromisoformat(row["release_date"])
                values["release_year"].append(released.year)
                if released > date(2025, 3, 31):
                    summary["release_date"]["after_snapshot"] += 1
            except ValueError:
                summary["release_date"]["invalid_date"] += 1
            pos, neg = parsed_number(row["positive"]), parsed_number(row["negative"])
            total = parsed_number(row["num_reviews_total"])
            if pos is not None and neg is not None and pos + neg > 0:
                summary["review_components"]["positive_total"] += 1
                if pos + neg >= 100:
                    summary["review_components"]["at_least_100"] += 1
            if total is not None and total >= 0 and pos is not None and neg is not None and total != pos + neg:
                summary["review_components"]["reported_total_differs"] += 1
            if total == -1 and row["pct_pos_total"] == "-1":
                summary["review_components"]["paired_minus_one_sentinels"] += 1
    n = summary["all"]["rows"]
    with (OUT / "03_field_profile.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["field", "type", "empty", "negative", "zero", "empty_list", "unparseable_list", "invalid_boolean", "non_numeric", "valid_min", "valid_max"])
        for field in fields:
            kind = "numeric" if field in NUMERIC else "list" if field in LISTS else "boolean" if field in BOOLS else "date" if field == "release_date" else "text/id"
            nums = values[field]
            c = summary[field]
            writer.writerow([field, kind, c["empty"], c["negative"], c["zero"], c["empty_list"], c["unparseable_list"], c["invalid_boolean"], c["non_numeric"], min(nums) if nums else "", max(nums) if nums else ""])
    lines = [
        "# Step 03 — Data Understanding",
        "",
        f"原始输入为 `{SOURCE.relative_to(ROOT)}`，包含 **{n:,}** 行、**{len(fields)}** 列和 **{len(ids):,}** 个不同 AppID。以下统计在本项目清洗之前直接检查原文件。全部字段见 `03_field_profile.csv`。",
        "",
        "## 关键字段结构与质量",
        "",
        "| 字段 | 类型与用途 | 本轮发现 |",
        "|---|---|---|",
        f"| `appid` | 游戏条目 ID | 重复 {summary['appid']['duplicate']:,} 行 |",
        f"| `release_date` | 日期，控制游戏上市时间 | 格式错误 {summary['release_date']['invalid_date']:,}；晚于快照月底 {summary['release_date']['after_snapshot']:,} |",
        f"| `price` | 数值，候选解释属性 | 负值 {summary['price']['negative']:,}；零值 {summary['price']['zero']:,} |",
        f"| `genres` | 多标签类别，候选解释属性 | 空列表 {summary['genres']['empty_list']:,}；无法解析 {summary['genres']['unparseable_list']:,} |",
        f"| `supported_languages` | 多标签列表，可构造语言数 | 空列表 {summary['supported_languages']['empty_list']:,}；无法解析 {summary['supported_languages']['unparseable_list']:,} |",
        f"| `windows` / `mac` / `linux` | 布尔值，候选解释属性 | 非布尔值分别为 {summary['windows']['invalid_boolean']:,} / {summary['mac']['invalid_boolean']:,} / {summary['linux']['invalid_boolean']:,} |",
        f"| `positive` / `negative` | 玩家评价计数，计算口碑标签 | 正负合计大于 0 的游戏 {summary['review_components']['positive_total']:,}；至少 100 条 {summary['review_components']['at_least_100']:,} |",
        f"| `num_reviews_total` | 报告的评论总数，衡量关注度 | 负值 {summary['num_reviews_total']['negative']:,}；与正负合计不同 {summary['review_components']['reported_total_differs']:,} |",
        f"| `pct_pos_total` | 报告的好评百分比 | 与评论总数同时为 `-1` 的记录 {summary['review_components']['paired_minus_one_sentinels']:,} |",
        f"| `metacritic_score` | 专业评论评分，外部对照 | 非零记录 {len(values['metacritic_score']) - summary['metacritic_score']['zero']:,} |",
        "",
        "## 分布与建模含义",
        "",
        f"发行年份范围为 {min(values['release_year'])}–{max(values['release_year'])}。游戏类型是多标签字段，一款游戏可以同时属于多个类型。最常见类型为：" + "、".join(f"{name} ({count:,})" for name, count in genre_counts.most_common(6)) + "。",
        "",
        "`num_reviews_total` 中的 `-1` 是不可用标记；`positive` 与 `negative` 合计可用于计算口碑，但与报告的总评论数不完全同口径。没有评论的游戏无法估计好评率。`metacritic_score` 的零值应按未评分检查，不能直接视为差评。",
        "",
        "`price`、语言数量、类型和平台是候选解释特征。成就、DLC、价格和语言支持可能在发行后改变；模型若声称预测新游戏发布前的口碑，需要另找发行前快照。当前数据适合研究已发布游戏的横截面关联与分类。",
        "",
        "## 后续清洗决策",
        "",
        "Step 04 将把 `-1` 评论指标设为缺失，解析多标签字段，区分真正零值与不可用值，并为每项排除规则记录行数。Step 06 切分数据后，从样本学习的插补、缩放和编码参数只在训练集上拟合。",
    ]
    (OUT / "03_data_understanding.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / '03_data_understanding.md'}")
    print(f"Wrote {OUT / '03_field_profile.csv'}")


if __name__ == "__main__":
    main()
