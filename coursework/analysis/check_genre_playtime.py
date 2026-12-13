"""Build and audit a joint approval and genre-relative playtime label."""
import ast
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from statistics import median

import pandas as pd

from project_paths import CLEANED, PREPARATION, PLAYTIME
MIN_GENRE_RECORDS = 50
PLAYTIME_THRESHOLD = 0.50
PLAYTIME_GENRES = {
    "Casual", "Action", "Adventure", "Simulation",
    "Strategy", "RPG", "Sports", "Racing",
}


def main():
    PLAYTIME.mkdir(parents=True, exist_ok=True)
    games = pd.read_csv(CLEANED)
    splits = pd.read_csv(PREPARATION / "06_game_partitions.csv")
    sample = games.merge(splits, on="appid", validate="one_to_one")
    original_count = int(sample.split.eq("train").sum())
    labels = sample.genres.fillna("[]").map(lambda value: set(ast.literal_eval(value)))
    genres = labels.map(PLAYTIME_GENRES.intersection)
    sample = sample.loc[genres.map(bool)].copy()
    genres = genres.loc[sample.index]
    # Indie describes the game separately from its gameplay reference groups.
    sample["indie"] = labels.loc[sample.index].map(lambda tags: "Indie" in tags)
    # A zero cannot be distinguished from missing playtime in this snapshot.
    sample["observed_playtime"] = sample.median_playtime_forever.where(sample.median_playtime_forever.gt(0))
    train = sample.loc[sample.split.eq("train")]
    training_genres = genres.loc[train.index]
    totals = Counter(tag for tags in training_genres for tag in tags)
    times = defaultdict(list)
    for tags, value in zip(training_genres, train.observed_playtime):
        if pd.notna(value):
            for tag in tags:
                times[tag].append(value)
    for values in times.values():
        values.sort()

    coverage = [
        {"genre": tag, "games": count, "with_playtime": len(times[tag]),
         "coverage": len(times[tag]) / count,
         "median_playtime": median(times[tag]) if times[tag] else None}
        for tag, count in totals.most_common()
    ]
    pd.DataFrame(coverage).to_csv(PLAYTIME / "selected_genre_playtime_coverage.csv", index=False)

    def relative_rank(tags, value):
        if pd.isna(value):
            return None
        # Midranks handle ties. The median across tags gives a multilabel
        # game one score without selecting its most favourable genre.
        ranks = []
        for tag in tags:
            values = times[tag]
            if len(values) >= MIN_GENRE_RECORDS:
                ranks.append((bisect_left(values, value) + bisect_right(values, value)) / (2 * len(values)))
        return median(ranks) if ranks else None

    # Validation and test games use the frozen training reference distribution.
    sample["genre_playtime_percentile"] = [
        relative_rank(tags, value) for tags, value in zip(genres, sample.observed_playtime)
    ]
    sample["comparison_genres"] = genres.map(
        lambda tags: " | ".join(sorted(tag for tag in tags if len(times[tag]) >= MIN_GENRE_RECORDS))
    )
    rank = sample.genre_playtime_percentile
    high_reception = sample.high_reception.eq(1)
    sample["joint_status"] = "criteria_not_met"
    sample.loc[high_reception & rank.isna(), "joint_status"] = "insufficient_playtime_data"
    sample.loc[high_reception & rank.ge(PLAYTIME_THRESHOLD), "joint_status"] = "joint_criteria_met"
    sample["review_count"] = sample.positive + sample.negative
    sample["approval_rate"] = sample.positive / sample.review_count
    sample[["appid", "name", "split", "indie", "comparison_genres", "review_count", "approval_rate", "high_reception",
            "observed_playtime", "genre_playtime_percentile", "joint_status"]].to_csv(
        PLAYTIME / "joint_game_quality_labels.csv", index=False
    )
    by_split = sample.groupby(["split", "joint_status"]).size().unstack(fill_value=0)
    by_split.to_csv(PLAYTIME / "joint_game_quality_summary.csv")
    print(by_split.to_string())

    train = sample.loc[sample.split.eq("train")]
    high = train.loc[train.high_reception.eq(1)]
    rows = []
    for group, frame in (("Eligible training", train), ("High reception", high)):
        for indie_group, subset in (
            ("All", frame), ("Indie tag", frame.loc[frame.indie]),
            ("No Indie tag", frame.loc[~frame.indie]),
        ):
            rank = subset.genre_playtime_percentile
            for cutoff in (0.50, 0.75):
                rows.append({
                    "group": group, "indie_group": indie_group, "games": len(subset),
                    "with_positive_playtime": int(subset.observed_playtime.notna().sum()),
                    "with_relative_rank": int(rank.notna().sum()), "threshold": cutoff,
                    "meets_threshold": int(rank.ge(cutoff).sum()),
                    "below_threshold": int(rank.lt(cutoff).sum()),
                    "insufficient_data": int(rank.isna().sum()),
                })
    results = pd.DataFrame(rows)
    results.to_csv(PLAYTIME / "selected_genre_playtime_screening.csv", index=False)
    print(f"Selected {len(train):,} of {original_count:,} training games.")
    print(results.to_string(index=False))
    print(pd.DataFrame(coverage).head(10).to_string(index=False))


if __name__ == "__main__":
    main()
