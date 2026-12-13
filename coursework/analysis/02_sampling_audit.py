"""Step 02: audit data collection, coverage, and selection bias.

Run from any directory: python3 analysis/02_sampling_audit.py
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from project_paths import ROOT, RAW, PREPARATION
DATA = RAW
OUT = PREPARATION
FILES = {
    "2024 full": DATA / "games_may2024_full.csv",
    "2024 cleaned": DATA / "games_may2024_cleaned.csv",
    "2025 full": DATA / "games_march2025_full.csv",
    "2025 cleaned": DATA / "games_march2025_cleaned.csv",
}
MIN_REVIEWS = 100
POSITIVE_THRESHOLD = 0.80


def integer(value: str) -> int | None:
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def read_ids(path: Path) -> set[str]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        return {row.get("appid") or row.get("AppID", "") for row in rows}


def percentage(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator:.1%}" if denominator else "—"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ids = {name: read_ids(path) for name, path in FILES.items()}
    counts = Counter()
    groups = defaultdict(Counter)
    with FILES["2025 cleaned"].open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            counts["all"] += 1
            try:
                released = date.fromisoformat(row["release_date"])
                cohort = str(released.year)
            except ValueError:
                cohort = "date unavailable"
            positive = integer(row["positive"])
            negative = integer(row["negative"])
            reviews = positive + negative if positive is not None and negative is not None and positive >= 0 and negative >= 0 else None
            price = row["price"].strip()
            price_group = "free" if price in ("0", "0.0") else "paid/other"
            for group_name, group_value in (("year", cohort), ("price", price_group)):
                groups[group_name, group_value]["all"] += 1
            if reviews is None or reviews == 0:
                counts["no_valid_review_components"] += 1
                continue
            counts["any_reviews"] += 1
            if reviews < MIN_REVIEWS:
                counts["1_to_99_reviews"] += 1
                continue
            counts["eligible"] += 1
            high_reception = positive / reviews >= POSITIVE_THRESHOLD
            if high_reception:
                counts["high_reception"] += 1
            for group_name, group_value in (("year", cohort), ("price", price_group)):
                groups[group_name, group_value]["eligible"] += 1
                groups[group_name, group_value]["high_reception"] += high_reception

    with (OUT / "02_sampling_groups.csv").open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["group_type", "group", "all_games", "eligible_games", "eligible_share", "high_reception_games", "high_reception_share_among_eligible"])
        for (group_type, group), c in sorted(groups.items()):
            writer.writerow([group_type, group, c["all"], c["eligible"], percentage(c["eligible"], c["all"]), c["high_reception"], percentage(c["high_reception"], c["eligible"])])

    lines = [
        "# Step 02 — Data Collection & Sampling",
        "",
        "## 数据来源与分析单位",
        "",
        "数据来自 Kaggle 的 Steam Games Dataset 2025 页面。其说明称，数据由 Steam 商店页面、Steam API 和 SteamSpy 汇集，2025 年 3 月版提供 full 与 cleaned 两份快照；cleaned 去除了重复及 playtest 版本。每行按 Steam AppID 表示一个条目，分析时将其视为一款游戏。来源页面：https://www.kaggle.com/dsv/11017460",
        "",
        "## 文件覆盖",
        "",
        "| 文件 | 不重复 AppID 数 | 同月 full 中有、cleaned 中没有的 AppID 数 |",
        "|---|---:|---:|",
        f"| 2024 full | {len(ids['2024 full']):,} | — |",
        f"| 2024 cleaned | {len(ids['2024 cleaned']):,} | {len(ids['2024 full'] - ids['2024 cleaned']):,} |",
        f"| 2025 full | {len(ids['2025 full']):,} | — |",
        f"| 2025 cleaned | {len(ids['2025 cleaned']):,} | {len(ids['2025 full'] - ids['2025 cleaned']):,} |",
        "",
        f"2024 与 2025 cleaned 共有 **{len(ids['2024 cleaned'] & ids['2025 cleaned']):,}** 个 AppID。主分析采用 2025 cleaned，因此研究总体是**该快照收录的 Steam 游戏条目**，并不能自动推广到所有游戏或所有平台。",
        "",
        "## 口碑标签的样本选择",
        "",
        f"从 {counts['all']:,} 条 2025 cleaned 记录出发，正负面评论合计为零或不可计算的有 **{counts['no_valid_review_components']:,}** 条；有 1–99 条评论的有 **{counts['1_to_99_reviews']:,}** 条。按至少 {MIN_REVIEWS} 条评论的临时规则，进入口碑模型的有 **{counts['eligible']:,}** 条，占全部游戏 **{percentage(counts['eligible'], counts['all'])}**。其中好评比例至少 {POSITIVE_THRESHOLD:.0%} 的有 **{counts['high_reception']:,}** 条，占合格样本 **{percentage(counts['high_reception'], counts['eligible'])}**。",
        "",
        "少评论游戏可能包含大量新作、小众作品或低曝光游戏。只在合格样本上训练和评价，得到的模型结论仅适用于这种有足够评论的游戏。下表检查筛选比例是否随发行年份和价格组而变化。",
        "",
        "| 组别 | 全部 | 合格 | 合格比例 | 合格样本中高口碑比例 |",
        "|---|---:|---:|---:|---:|",
    ]
    for (kind, label), c in sorted(groups.items()):
        if kind == "year" and (not label.isdigit() or int(label) < 2020):
            continue
        lines.append(f"| {label} | {c['all']:,} | {c['eligible']:,} | {percentage(c['eligible'], c['all'])} | {percentage(c['high_reception'], c['eligible'])} |")
    lines += [
        "",
        "## 采样与可推广性",
        "",
        "本项目使用现成平台快照，未自行从所有游戏随机抽样。Steam 上架游戏、第三方收集覆盖范围以及 cleaned 版的过滤都会影响样本构成。评论由自愿评价的玩家产生，好评比例不能代表所有玩家。100 条评论门槛进一步选择了较有曝光的游戏；模型评价应明确限定在这批游戏上。",
        "",
        "下一步在 Step 03 检查各字段类型、取值和缺失机制；Step 04 再固定清洗规则。",
    ]
    (OUT / "02_sampling_audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUT / '02_sampling_audit.md'}")
    print(f"Wrote {OUT / '02_sampling_groups.csv'}")


if __name__ == "__main__":
    main()
