"""Compare the overall and genre-specific top 10% by player reception."""

import csv
from math import ceil

from importlib import import_module

# Reuse Step 05's input and eligibility rules so the cutoffs are comparable.
eda = import_module("05_exploratory_analysis")
TOP_SHARE = 0.10


def main() -> None:
    groups, _, _ = eda.read_groups()
    eda.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = eda.OUTPUT_DIR / "05_top_reception_cutoffs.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["scope", "group", "eligible_games", "rating_cutoff",
                         "selected_games_including_ties", "selected_share"])
        for (scope, group), rates in sorted(groups.items()):
            if scope not in {"overall", "genre"} or group == "Missing":
                continue
            # Require enough games to make a genre percentile interpretable.
            if scope == "genre" and len(rates) < eda.MIN_GENRE_SAMPLE:
                continue
            # Include all games tied at the boundary. Their identical scores
            # should not lead to different labels based on CSV row order.
            ranked = sorted(rates, reverse=True)
            cutoff = ranked[ceil(len(ranked) * TOP_SHARE) - 1]
            selected = sum(rate >= cutoff for rate in ranked)
            writer.writerow([scope, group, len(ranked), cutoff, selected, selected / len(ranked)])
            print(f"{group}: {cutoff:.2%}; {selected:,}/{len(ranked):,} ({selected / len(ranked):.2%})")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
