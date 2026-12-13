"""Compare marginal and within-group mean reception; run from any directory."""
import ast

import pandas as pd

from project_paths import CLEANED, EXPLORATION
source = pd.read_csv(CLEANED)
votes = source.positive + source.negative
games = source.loc[votes >= 100].copy()
games["score"] = 100 * games.positive / votes.loc[games.index]

# Use mutually exclusive strata. A game can have several genre tags, so
# stratifying on membership of one tag avoids counting any game twice.
games["era"] = pd.cut(pd.to_datetime(games.release_date).dt.year,
                      [0, 2014, 2019, 2025], labels=["through 2014", "2015–19", "2020–25"])
games["indie"] = games.genres.map(lambda s: "Indie" in ast.literal_eval(s) if pd.notna(s) else None)
os_columns = games[["windows", "mac", "linux"]]
os_count = os_columns.sum(axis=1, min_count=3)
games["multi_os"] = os_count.ge(2).where(os_count.notna())
games["free"] = games.price.eq(0).where(games.price.notna())


def contrast(group, predictor):
    # Each game gets equal weight, as in the primary association model.
    means = group.groupby(predictor).score.agg(["mean", "size"])
    return {f"{key}_{int(flag)}": means.loc[flag, key] for flag in [False, True]
            for key in ["mean", "size"]} | {"gap_pp": means.loc[True, "mean"] - means.loc[False, "mean"]}


rows = []
for predictor in ["multi_os", "free"]:
    for stratifier in ["era", "indie"]:
        # Use the same complete cases for the pooled and stratified contrasts.
        subset = games.dropna(subset=[predictor, stratifier])
        for label, group in [("pooled", subset), *subset.groupby(stratifier, observed=True)]:
            rows.append({"predictor": predictor, "stratifier": stratifier, "group": label,
                         **contrast(group, predictor)})
result = pd.DataFrame(rows)
EXPLORATION.mkdir(parents=True, exist_ok=True)
result.to_csv(EXPLORATION / "simpson_strata.csv", index=False)
print(result.round(2).to_string(index=False))
