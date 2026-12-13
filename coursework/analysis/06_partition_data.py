"""Step 06. Assign eligible games to splits within each release year.

Run with: python3 -B analysis/06_partition_data.py
"""

import csv
from collections import Counter, defaultdict
from datetime import date
from fractions import Fraction
from math import ceil
from random import Random

from project_paths import PREPARATION
from clean_data import OUTPUT as CLEANED_DATA

MIN_REVIEWS = 100
TOP_SHARE = Fraction(1, 10)
SPLIT_SEED = 950
TRAIN_SHARE = 0.70
VALIDATION_SHARE = 0.15


def read_eligible_games():
    """Group eligible games by release year before random assignment."""
    cohorts = defaultdict(list)
    missing_dates = 0
    with CLEANED_DATA.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if not row["positive"] or not row["negative"]:
                continue
            positive = int(row["positive"])
            total = positive + int(row["negative"])
            if total < MIN_REVIEWS:
                continue
            if not row["release_date"]:
                missing_dates += 1
                continue

            year = date.fromisoformat(row["release_date"]).year
            # Exact ratios keep ties intact even when vote totals differ.
            cohorts[year].append((row["appid"], Fraction(positive, total)))

    return cohorts, missing_dates


def assign_splits(cohorts):
    """Shuffle by year so major release cohorts appear in all three splits."""
    rng = Random(SPLIT_SEED)
    for year in sorted(cohorts):
        # Sort by ID before shuffling so CSV row order cannot change assignments.
        games = sorted(cohorts[year], key=lambda game: game[0])
        rng.shuffle(games)
        train_end = round(len(games) * TRAIN_SHARE)
        validation_end = round(len(games) * (TRAIN_SHARE + VALIDATION_SHARE))
        for split, members in (
            ("train", games[:train_end]),
            ("validation", games[train_end:validation_end]),
            ("test", games[validation_end:]),
        ):
            for appid, rate in members:
                yield appid, year, split, rate


def main():
    cohorts, missing_dates = read_eligible_games()
    games = list(assign_splits(cohorts))
    train_rates = sorted((rate for _, _, split, rate in games if split == "train"), reverse=True)
    if not train_rates:
        raise ValueError("No eligible training games. Check the cleaned CSV and release cutoffs.")

    # Calibrate on training games only. Apply the same threshold to later
    # cohorts so validation and test prevalence can differ from 10%.
    cutoff = train_rates[ceil(len(train_rates) * TOP_SHARE) - 1]
    counts = Counter()
    positives = Counter()
    year_counts = defaultdict(Counter)

    directory = PREPARATION
    directory.mkdir(parents=True, exist_ok=True)
    manifest = directory / "06_game_partitions.csv"
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["appid", "split", "high_reception"])
        for appid, year, split, rate in games:
            label = int(rate >= cutoff)
            writer.writerow([appid, split, label])
            counts[split] += 1
            positives[split] += label
            year_counts[year][split] += 1

    report = [
        "# Step 06 — 数据切分", "",
        f"纳入正负面评论合计至少 {MIN_REVIEWS} 条且有发行日期的游戏，共 **{len(games):,}** 款。"
        f"另有 {missing_dates:,} 款达到评论门槛但缺少日期。", "",
        f"各游戏的评论与商店属性均来自 2025 年 3 月快照。"
        f"在每个发行年份内用固定随机种子 {SPLIT_SEED} 打乱游戏，"
        f"按约 {TRAIN_SHARE:.0%}、{VALIDATION_SHARE:.0%}、"
        f"{1 - TRAIN_SHARE - VALIDATION_SHARE:.0%} 划分。"
        "各年份独立取整，样本很少的年份可能只进入部分集合。"
        "评价范围为同一快照中达到评论门槛的游戏。", "",
        f"好评率门槛取训练组排名前 10% 边界的评分，精确值为 "
        f"`{cutoff.numerator}/{cutoff.denominator}`（约 {float(cutoff):.4%}）。"
        "门槛处同分的游戏一并纳入。同一门槛应用到三个集合。", "",
        "| 集合 | 游戏数 | 占切分总样本 | 高口碑数 | 组内高口碑比例 |",
        "|---|---:|---:|---:|---:|",
    ]
    for split in ("train", "validation", "test"):
        share = f"{positives[split] / counts[split]:.2%}" if counts[split] else "—"
        report.append(
            f"| {split} | {counts[split]:,} | {counts[split] / len(games):.2%} | "
            f"{positives[split]:,} | {share} |"
        )
    report.extend([
        "", "## 各发行年份的样本数", "",
        "| 发行年份 | 训练集 | 验证集 | 测试集 |",
        "|---|---:|---:|---:|",
    ])
    for year, sizes in sorted(year_counts.items()):
        report.append(f"| {year} | {sizes['train']:,} | {sizes['validation']:,} | {sizes['test']:,} |")
    report.extend([
        "", "按 `appid` 将 `06_game_partitions.csv` 与清洗数据匹配。"
        "特征处理在训练集拟合，验证集用于选择模型，测试集用于最终评价。"
        "评论计数和好评率参与样本筛选及标签计算。它们应从模型输入中排除。", "",
    ])
    report_path = directory / "06_partition_report.md"
    report_path.write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print(f"Wrote {manifest} and {report_path}")


if __name__ == "__main__":
    main()
