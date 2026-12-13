"""Exploratory analysis of Steam game attention and player reception.

Uses only the Python standard library. Run from any directory with:
    python3 analysis/run_analysis.py
Outputs a markdown report and compact CSV summaries under results/.
"""
from __future__ import annotations

import ast
import csv
import math
import statistics
from collections import Counter
from datetime import date
from pathlib import Path
from clean_data import SOURCE, main as clean_data

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "results" / "games_analysis_ready.csv"
OUTPUT = ROOT / "results"
MIN_REVIEWS_FOR_RECEPTION = 100


def number(value: str) -> float | None:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def parse_list(value: str) -> list[str]:
    try:
        parsed = ast.literal_eval(value)
    except (ValueError, SyntaxError):
        return []
    return parsed if isinstance(parsed, list) else []


def read_games() -> list[dict]:
    games = []
    with INPUT.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            try:
                released = date.fromisoformat(row["release_date"])
            except (ValueError, TypeError):
                released = None
            positive = number(row["positive"])
            negative = number(row["negative"])
            review_count = number(row["num_reviews_total"])
            # Reconstruct the review total from its component counts when possible.
            component_total = positive + negative if positive is not None and negative is not None else None
            if component_total and component_total > 0:
                reception = positive / component_total
            else:
                reception = None
            owners = row["estimated_owners"].split("-")
            owner_midpoint = None
            if len(owners) == 2:
                low, high = number(owners[0]), number(owners[1])
                if low is not None and high is not None and high >= low:
                    owner_midpoint = (low + high) / 2
            games.append({
                "appid": row.get("appid") or row.get("AppID", ""),
                "name": row["name"],
                "release_year": released.year if released else None,
                "release_age_years": (date(2025, 3, 1) - released).days / 365.25 if released else None,
                "price": number(row["price"]),
                "genres": parse_list(row["genres"]),
                "language_count": len(parse_list(row["supported_languages"])) if row["supported_languages"] else None,
                "windows": row["windows"].lower() == "true",
                "mac": row["mac"].lower() == "true",
                "linux": row["linux"].lower() == "true",
                "platform_count": sum(row[k].lower() == "true" for k in ("windows", "mac", "linux")),
                "achievements": number(row["achievements"]),
                "dlc_count": number(row["dlc_count"]),
                "positive": positive,
                "negative": negative,
                "component_reviews": component_total,
                "reported_reviews": review_count,
                "reception": reception,
                "log_reviews": math.log1p(review_count) if review_count is not None and review_count >= 0 else None,
                "owners_midpoint": owner_midpoint,
                # Zero playtime remains in the cleaned file. For this earlier
                # exploratory correlation only, treat it as unavailable because
                # the snapshot cannot distinguish missing telemetry from zero.
                "median_playtime": number(row["median_playtime_forever"]) if row["median_playtime_forever"] not in ("", "0") else None,
            })
    return games


def quantile(values: list[float], fraction: float) -> float | None:
    values = sorted(values)
    if not values:
        return None
    pos = (len(values) - 1) * fraction
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def spearman(x: list[float], y: list[float]) -> float | None:
    if len(x) < 3:
        return None
    def ranks(values: list[float]) -> list[float]:
        order = sorted(range(len(values)), key=values.__getitem__)
        result = [0.0] * len(values)
        i = 0
        while i < len(order):
            j = i + 1
            while j < len(order) and values[order[j]] == values[order[i]]:
                j += 1
            rank = (i + j - 1) / 2 + 1
            for k in range(i, j):
                result[order[k]] = rank
            i = j
        return result
    rx, ry = ranks(x), ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (dx * dy) if dx and dy else None


def correlation_rows(games: list[dict]) -> list[dict]:
    predictors = [
        ("release_age_years", "Years since release"),
        ("price", "Current listed price"),
        ("language_count", "Supported language count"),
        ("platform_count", "Supported platform count"),
        ("achievements", "Achievement count"),
        ("dlc_count", "DLC count"),
        ("median_playtime", "Median lifetime playtime"),
        ("owners_midpoint", "Estimated owners midpoint"),
    ]
    output = []
    for key, label in predictors:
        for target, target_label, min_reviews in [
            ("log_reviews", "log(1 + total reviews)", 0),
            ("reception", "Positive review share", MIN_REVIEWS_FOR_RECEPTION),
        ]:
            pairs = [(g[key], g[target]) for g in games
                     if g[key] is not None and g[target] is not None
                     and (target != "reception" or (g["component_reviews"] or 0) >= min_reviews)]
            rho = spearman([p[0] for p in pairs], [p[1] for p in pairs])
            output.append({"feature": label, "outcome": target_label, "n": len(pairs), "spearman_rho": rho})
    return output


def main() -> None:
    clean_data()
    OUTPUT.mkdir(exist_ok=True)
    games = read_games()
    n = len(games)
    valid_reviews = [g for g in games if g["reported_reviews"] is not None and g["reported_reviews"] >= 0]
    valid_reception = [g for g in games if g["reception"] is not None]
    eligible_reception = [g for g in valid_reception if g["component_reviews"] >= MIN_REVIEWS_FOR_RECEPTION]
    high_attention = set()
    for year in sorted({g["release_year"] for g in games if g["release_year"]}):
        cohort = [g for g in games if g["release_year"] == year and g["reported_reviews"] is not None and g["reported_reviews"] >= 0]
        if len(cohort) >= 20:
            cutoff = quantile([g["reported_reviews"] for g in cohort], .9)
            high_attention.update(g["appid"] for g in cohort if g["reported_reviews"] >= cutoff)
    high_attention_well_reviewed = [g for g in games if g["appid"] in high_attention and g["reception"] is not None and g["component_reviews"] >= MIN_REVIEWS_FOR_RECEPTION]
    correlations = correlation_rows(games)

    with (OUTPUT / "feature_associations.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["feature", "outcome", "n", "spearman_rho"])
        writer.writeheader()
        writer.writerows(correlations)

    genre_stats = []
    counts = Counter(genre for g in games for genre in g["genres"])
    for genre, count in counts.most_common(15):
        subset = [g for g in games if genre in g["genres"]]
        ratings = [g["reception"] for g in subset if g["reception"] is not None and g["component_reviews"] >= MIN_REVIEWS_FOR_RECEPTION]
        logs = [g["log_reviews"] for g in subset if g["log_reviews"] is not None]
        genre_stats.append({"genre": genre, "games": count,
                            "median_log_reviews": statistics.median(logs) if logs else None,
                            "median_positive_share": statistics.median(ratings) if ratings else None,
                            "rated_games_n100": len(ratings)})
    with (OUTPUT / "genre_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(genre_stats[0]))
        writer.writeheader()
        writer.writerows(genre_stats)

    lines = [
        "# 初步探索分析：Steam 游戏关注度与玩家口碑",
        "",
        f"原始文件：`{SOURCE.relative_to(ROOT)}`。清洗后分析文件：`{INPUT.relative_to(ROOT)}`。共读取 **{n:,}** 条游戏记录。清洗规则和受影响行数见 `cleaning_audit.json`。",
        "",
        "## 口径与样本",
        "",
        f"- 评论关注度：`num_reviews_total`，统计有效非负值 **{len(valid_reviews):,}** 条，并以 `log(1 + 评论数)` 作为偏态分布下的分析尺度。",
        f"- 玩家口碑：用 `positive / (positive + negative)` 重算好评比例。共有 **{len(valid_reception):,}** 条可计算，评论总数至少 100 的口碑分析样本为 **{len(eligible_reception):,}**。100 条是本轮探索的临时门槛，不是客观标准。",
        "- 高关注度标签：在每个发行年份内取评论量前 10% 作为探索性分组。它只用于描述，不等同于商业成功。",
        "- 数据源不含真实销量、收入或利润，本分析只讨论 Steam 可观测的关注度与口碑。",
        "",
        "## 数据质量快照",
        "",
        f"- `num_reviews_total` 无效或缺失：**{n - len(valid_reviews):,}** 条。",
        f"- 无法从正负面评论重算口碑：**{n - len(valid_reception):,}** 条。",
        f"- 有口碑且评论至少 100 的游戏中，高关注度组有 **{len(high_attention_well_reviewed):,}** 条。",
        "- 注意：高关注度按年份分组仅在发行年份样本数至少 20 时计算。",
        "",
        "## 数值特征与结果的 Spearman 相关",
        "",
        "相关系数描述单调关联，不作因果解释。口碑结果限于至少 100 条正负面评论的游戏。",
        "",
        "| 特征 | 结果 | n | Spearman ρ |",
        "|---|---|---:|---:|",
    ]
    for r in correlations:
        rho = "NA" if r["spearman_rho"] is None else f"{r['spearman_rho']:.3f}"
        lines.append(f"| {r['feature']} | {r['outcome']} | {r['n']:,} | {rho} |")
    lines += ["", "## 常见类型概览", "", "| 类型 | 游戏数 | 中位 log 评论量 | 中位好评比例* | 好评样本数* |", "|---|---:|---:|---:|---:|"]
    for row in genre_stats:
        review = "NA" if row["median_log_reviews"] is None else f"{row['median_log_reviews']:.2f}"
        rating = "NA" if row["median_positive_share"] is None else f"{row['median_positive_share'] * 100:.1f}%"
        lines.append(f"| {row['genre']} | {row['games']:,} | {review} | {rating} | {row['rated_games_n100']:,} |")
    lines += [
        "",
        "*好评统计只纳入正负评论合计至少 100 的游戏；类型可多选，因此各类型数量不相加为总数。*",
        "",
        "## 解释边界与下一步",
        "",
        "这版是单变量探索。发行时长会影响累计评论量，类型、价格和平台也可能彼此相关，因此不能把表中的相关系数解释为独立影响。下一步应针对高关注度结果与口碑结果分别拟合多变量模型，并进行发行年份控制、替代评论门槛检查，以及 2024 年快照的可选复核。字段 `reviews` 尚未纳入，需先抽查其内容结构，再判断是否能可靠做评论文本主题分析。",
        "",
        "相关结果明细见 `feature_associations.csv`，类型汇总见 `genre_summary.csv`。",
    ]
    (OUTPUT / "exploratory_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT / 'exploratory_report.md'}")
    print(f"Wrote {OUTPUT / 'feature_associations.csv'}")
    print(f"Wrote {OUTPUT / 'genre_summary.csv'}")


if __name__ == "__main__":
    main()
