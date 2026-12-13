"""Step 05. Describe the cleaned Steam snapshot before fitting any models."""

from __future__ import annotations

import ast
import csv
from collections import defaultdict
from statistics import median, quantiles

from clean_data import OUTPUT as CLEANED_DATA

from project_paths import EXPLORATION as OUTPUT_DIR
MIN_REVIEWS = 100
HIGH_RECEPTION = 0.80
MIN_GENRE_SAMPLE = 100


def read_groups() -> tuple[dict, int, int]:
    """Collect one observation per eligible game in each applicable group."""
    groups = defaultdict(list)
    total_games = 0
    with CLEANED_DATA.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            total_games += 1
            # Both counts must be present. A blank count carries no evidence
            # about votes, while an explicit zero is a valid count.
            if not row["positive"] or not row["negative"]:
                continue
            positive, negative = int(row["positive"]), int(row["negative"])
            review_count = positive + negative
            if review_count < MIN_REVIEWS:
                continue

            rate = positive / review_count
            groups["overall", "All eligible games"].append(rate)

            # Fixed, readable ranges describe the snapshot. They are not
            # learned bins or feature transformations for a future model.
            price = float(row["price"]) if row["price"] else None
            if price is None:
                price_band = "Missing"
            elif price == 0:
                price_band = "0"
            elif price < 10:
                price_band = ">0–<10"
            elif price < 20:
                price_band = "10–<20"
            else:
                price_band = "20+"
            groups["price", price_band].append(rate)

            languages = set(ast.literal_eval(row["supported_languages"])) if row["supported_languages"] else set()
            language_count = len(languages)
            language_band = "Missing"
            if language_count:
                language_band = "1" if language_count == 1 else "2–4" if language_count < 5 else "5+"
            groups["languages", language_band].append(rate)

            platforms = [row[key].lower() for key in ("windows", "mac", "linux")]
            platform_band = "Missing" if "" in platforms else str(platforms.count("true"))
            groups["platforms", platform_band].append(rate)
            groups["release_year", row["release_date"][:4] or "Missing"].append(rate)

            # A game can belong to several genres. Deduplication prevents a
            # repeated genre label from counting the same game twice.
            genres = set(ast.literal_eval(row["genres"])) if row["genres"] else {"Missing"}
            for genre in genres:
                groups["genre", genre].append(rate)

    return groups, total_games, len(groups["overall", "All eligible games"])


def summarize(groups: dict) -> list[dict]:
    rows = []
    for (feature, group), rates in sorted(groups.items()):
        high_reception_games = sum(rate >= HIGH_RECEPTION for rate in rates)
        rows.append({
            "feature": feature,
            "group": group,
            "games": len(rates),
            "median_positive_share": median(rates),
            "high_reception_games": high_reception_games,
            "high_reception_share": high_reception_games / len(rates),
        })
    return rows


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    groups, total_games, eligible = read_groups()
    rates = groups["overall", "All eligible games"]
    rows = summarize(groups)
    overall = next(row for row in rows if row["feature"] == "overall")
    quartiles = quantiles(rates, n=4, method="inclusive")

    csv_path = OUTPUT_DIR / "05_eda_groups.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(overall))
        writer.writeheader()
        writer.writerows(rows)

    # Equal-width bins make the distribution easy to read. Put 100% in the
    # final bin and put values on other boundaries in the bin to their right.
    bins = [0] * 10
    for rate in rates:
        bins[min(int(rate * 10), 9)] += 1
    lines = [
        "# Step 05 — 探索性数据分析", "",
        f"使用清洗后的 2025 年 3 月快照。{total_games:,} 款游戏中，"
        f"{eligible:,} 款达到至少 {MIN_REVIEWS} 条正负面评论的门槛。"
        f"其中 {overall['high_reception_games']:,} 款的好评率达到 {HIGH_RECEPTION:.0%}"
        f"（占合格样本 {overall['high_reception_share']:.1%}）。", "",
        f"每款游戏的好评率为正面评论数除以正负面评论合计。每款游戏计一次。"
        f"好评率的第 25、50、75 百分位分别为 {quartiles[0]:.1%}、"
        f"{quartiles[1]:.1%}、{quartiles[2]:.1%}。", "",
        "## 好评率分布", "",
        "条形长度按样本最多的区间缩放。区间包含左端点，最后一档也包含 100%。", "",
        "```text",
    ]
    for index, count in enumerate(bins):
        label = f"{index * 10:>2}%–{(index + 1) * 10:>3}%"
        bar = "█" * round(30 * count / max(bins))
        lines.append(f"{label}  {count:>6,}  {count / eligible:>5.1%}  {bar}")
    lines.extend([
        "```", "", "## 游戏属性与口碑", "",
        "下表展示各组的好评率中位数，以及该组内达到 80% 好评率的游戏比例。"
        "类型可重叠，报告展示样本最多的八个类型（每组至少 100 款）。发行年份展示 2020 年起的组别。"
        "所有分组及样本量见 `05_eda_groups.csv`。", "",
        "| 属性 | 组别 | 游戏数 | 好评率中位数 | 高口碑游戏比例 |",
        "|---|---|---:|---:|---:|",
    ])
    common_genres = sorted(
        (row for row in rows if row["feature"] == "genre"
         and row["group"] != "Missing" and row["games"] >= MIN_GENRE_SAMPLE),
        key=lambda row: -row["games"],
    )[:8]
    labels = {"price": "快照价格", "languages": "支持语言数", "platforms": "支持平台数",
              "release_year": "发行年份", "genre": "类型"}
    for feature, label in labels.items():
        selected = common_genres if feature == "genre" else [
            row for row in rows if row["feature"] == feature
            and (feature != "release_year" or row["group"] >= "2020")
        ]
        for row in selected:
            lines.append(f"| {label} | {row['group']} | {row['games']:,} | "
                         f"{row['median_positive_share']:.1%} | {row['high_reception_share']:.1%} |")
    lines.extend([
        "", "## 分析范围", "",
        "组间比较基于整份快照的合格样本，尚未控制发行年份、类型和其他属性。"
        "这些描述性差异可用于提出假设。由于已查看全样本汇总，后续切分应记录本步的探索范围。"
        "特征筛选和数据转换参数应按训练数据确定，测试集结果用于最终评价。", "",
    ])
    report_path = OUTPUT_DIR / "05_exploratory_analysis.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Processed {eligible:,} eligible games out of {total_games:,}.")
    print(f"Wrote {report_path} and {csv_path}")


if __name__ == "__main__":
    main()
