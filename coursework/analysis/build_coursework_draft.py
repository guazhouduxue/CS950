"""Reproduce the revised coursework draft, including figures and a four-page PDF.

Run from coursework with .venv/bin/python analysis/build_coursework_draft.py.
Dependencies are recorded in analysis/requirements.txt.
"""
from __future__ import annotations

import ast
import os

from project_paths import ROOT, CLEANED, MODELS, FIGURES, REPORT, PREPARATION, PLAYTIME
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import pearsonr
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, precision_score, recall_score, f1_score
from sklearn.preprocessing import StandardScaler
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib import colors
from reportlab.lib.units import cm

from check_genre_playtime import PLAYTIME_GENRES
from clean_data import main as clean
from importlib import import_module


MAIN_MIN_REVIEWS = 100


def prepare():
    """Use one cleaned source and the established split manifest throughout."""
    clean()
    import_module("06_partition_data").main()
    frame = pd.read_csv(CLEANED)
    frame["votes"] = frame.positive + frame.negative
    frame["rate"] = frame.positive / frame.votes.replace(0, np.nan)
    frame["year"] = pd.to_datetime(frame.release_date).dt.year
    frame["genres_list"] = frame.genres.fillna("[]").map(ast.literal_eval)
    frame["languages"] = frame.supported_languages.map(
        lambda value: len(set(ast.literal_eval(value))) if pd.notna(value) else np.nan)
    # A platform refers specifically to Windows/macOS/Linux support.
    for key in ["windows", "mac", "linux"]:
        frame[key] = frame[key].map(lambda value: float(str(value).lower() == "true") if pd.notna(value) else np.nan)
    frame["multiplatform"] = (frame[["windows", "mac", "linux"]].sum(axis=1, min_count=3) >= 2).astype(float)
    frame.loc[frame[["windows", "mac", "linux"]].isna().any(axis=1), "multiplatform"] = np.nan
    frame["free"] = (frame.price == 0).astype(float)
    frame["log_price"] = np.log1p(frame.price)
    frame["language_units"] = frame.languages / 5
    manifest = pd.read_csv(PREPARATION / "06_game_partitions.csv")
    return frame, manifest


def design(frame, genre_names, year_names):
    """Build interpretable columns with a shared vocabulary across analyses."""
    features = frame[["multiplatform", "free", "log_price", "language_units"]].copy()
    features["genre_missing"] = frame.genres_list.map(lambda items: int(not items))
    for genre in genre_names:
        features["genre_" + genre] = frame.genres_list.map(lambda items: int(genre in items))
    for year in year_names[1:]:
        features["year_" + str(year)] = (frame.year == year).astype(int)
    return features.astype(float)


def fit_associations(frame, genre_names, year_names):
    """OLS models the game-level rate, using HC3 intervals for heteroskedasticity.

    Each game receives equal weight. Games with many votes do not dominate
    estimates simply because they have more players.
    """
    # Pool sparse early cohorts: a singleton year has leverage one and makes HC3 undefined.
    grouped = frame.assign(year=frame.year.clip(lower=2009))
    x = design(grouped, genre_names, sorted({max(2009, year) for year in year_names}))
    complete = x.notna().all(axis=1) & frame.rate.notna() & frame.year.notna()
    x = x.loc[complete]
    # Rare cohort dummies can be empty in sensitivity subsets.
    x = x.loc[:, x.nunique() > 1]
    y = frame.loc[complete, "rate"]
    model = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HC3")
    return model, x, y


def evaluate_classifier(features, masks, targets):
    """Fit on training data, tune on validation data and score on the holdout."""
    training = features.loc[masks["train"]]
    features = features.fillna(training.median())
    scaler = StandardScaler().fit(features.loc[masks["train"]])
    data = {split: scaler.transform(features.loc[mask]) for split, mask in masks.items()}

    candidates = []
    for c in [0.01, 0.1, 1, 10]:
        classifier = LogisticRegression(alpha=1/c, max_iter=2000).fit(data["train"], targets["train"])
        score = classifier.predict_proba(data["validation"])[:, 1]
        candidates.append((average_precision_score(targets["validation"], score), c, classifier))
    validation_ap, selected_c, classifier = max(candidates, key=lambda item: item[0])
    val_prob = classifier.predict_proba(data["validation"])[:, 1]
    thresholds = np.linspace(0.01, 0.70, 140)
    threshold = max(thresholds, key=lambda t: f1_score(targets["validation"], val_prob >= t, zero_division=0))
    test_prob = classifier.predict_proba(data["test"])[:, 1]
    prediction = test_prob >= threshold
    tn, fp, fn, tp = confusion_matrix(targets["test"], prediction, labels=[0, 1]).ravel()
    return {
        "selected_C": selected_c, "selected_threshold": threshold, "validation_AP": validation_ap,
        "test_AP": average_precision_score(targets["test"], test_prob),
        "test_precision": precision_score(targets["test"], prediction, zero_division=0),
        "test_recall": recall_score(targets["test"], prediction),
        "test_F1": f1_score(targets["test"], prediction, zero_division=0),
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
    }, classifier, test_prob


def main():
    for directory in (MODELS, FIGURES, REPORT):
        directory.mkdir(parents=True, exist_ok=True)
    frame, manifest = prepare()
    eligible = frame.loc[frame.votes >= MAIN_MIN_REVIEWS].copy()
    train_ids = set(manifest.loc[manifest.split == "train", "appid"])
    train = eligible.loc[eligible.appid.isin(train_ids)]
    # Vocabulary selection uses training games. Each genre is a binary
    # indicator because Steam categories overlap.
    genre_counts = pd.Series([g for items in train.genres_list for g in set(items)]).value_counts()
    genre_names = sorted(genre_counts[genre_counts >= 100].index)
    year_names = sorted(eligible.year.dropna().unique().astype(int))
    model, x, y = fit_associations(eligible, genre_names, year_names)
    estimates = pd.DataFrame({
        "coefficient": model.params, "ci_low": model.conf_int()[0],
        "ci_high": model.conf_int()[1], "pvalue": model.pvalues})
    estimates.to_csv(MODELS / "adjusted_associations.csv", index_label="feature")

    focus = ["multiplatform", "free", "log_price", "language_units"]
    # Stage the adjustment on identical rows. Differences across stages depend
    # on the order of adjustment and do not identify a causal pathway.
    tag_year = x.filter(regex="^(year_|genre_)")
    cohort_tag_model = sm.OLS(y, sm.add_constant(tag_year)).fit()
    year_columns = list(x.filter(like="year_").columns)
    stages = []
    for tag in sorted(PLAYTIME_GENRES):
        key = "genre_" + tag
        year_model = sm.OLS(y, sm.add_constant(x[[key, *year_columns]])).fit()
        stages.append({"tag": tag, "year_only_pp": year_model.params[key]*100,
                       "year_and_tags_pp": cohort_tag_model.params[key]*100})
    pd.DataFrame(stages).set_index("tag").to_csv(MODELS / "genre_adjustment_stages.csv")
    # Compare mean gaps on the same games as the full model, so a change
    # after adjustment cannot be due to a different estimation sample.
    comparisons = []
    for label, columns in [
        ("Unadjusted", ["multiplatform"]),
        ("Year and genre", list(x.drop(columns=focus[1:]).columns)),
        ("Full model", list(x.columns)),
    ]:
        fitted = sm.OLS(y, sm.add_constant(x[columns])).fit(cov_type="HC3")
        low, high = fitted.conf_int().loc["multiplatform"]
        comparisons.append({"model": label, "coefficient": fitted.params["multiplatform"],
                            "ci_low": low, "ci_high": high})
    pd.DataFrame(comparisons).to_csv(MODELS / "platform_comparison.csv", index=False)
    correlation_rows = []
    for name in focus:
        controls = sm.add_constant(x.drop(columns=name))
        residual_x = sm.OLS(x[name], controls).fit().resid
        residual_y = sm.OLS(y, controls).fit().resid
        # Residual correlation follows the Topic 13 partial-correlation method.
        correlation_rows.append({
            "feature": name,
            "raw_pearson": pearsonr(x[name], y).statistic,
            "partial_pearson": pearsonr(residual_x, residual_y).statistic})
    pd.DataFrame(correlation_rows).to_csv(MODELS / "partial_correlations.csv", index=False)

    sensitivity = []
    for minimum in [50, 100, 200, 500]:
        subset = frame.loc[frame.votes >= minimum]
        fitted, _, response = fit_associations(subset, genre_names, year_names)
        for name in focus:
            sensitivity.append({"minimum_reviews": minimum, "n": len(response), "feature": name,
                               "coefficient": fitted.params[name],
                               "ci_low": fitted.conf_int().loc[name, 0],
                               "ci_high": fitted.conf_int().loc[name, 1]})
    pd.DataFrame(sensitivity).to_csv(MODELS / "sensitivity.csv", index=False)

    # Prediction is supplementary. Fit transformations on train only and
    # select regularisation and a decision threshold using validation only.
    predictive = eligible.merge(manifest, on="appid", validate="one_to_one")
    prediction_years = sorted(train.year.dropna().unique().astype(int))
    features = design(predictive, genre_names, prediction_years)
    masks = {split: predictive.split.eq(split) for split in ["train", "validation", "test"]}
    targets = {split: predictive.loc[mask, "high_reception"].to_numpy() for split, mask in masks.items()}
    year_metrics, _, year_scores = evaluate_classifier(features.filter(like="year_"), masks, targets)
    baseline, _, genre_scores = evaluate_classifier(features.drop(columns=focus), masks, targets)
    metrics, classifier, full_scores = evaluate_classifier(features, masks, targets)
    metrics["test_prevalence_AP_baseline"] = targets["test"].mean()
    pd.DataFrame({"year_only": year_metrics, "year_and_genre": baseline, "full": metrics}).to_csv(
        MODELS / "classification_metrics.csv")

    # Resample the same test games for every model. Stratification fixes the
    # prevalence because average precision changes when the class mix changes.
    truth = targets["test"]
    rng = np.random.default_rng(950)
    classes = [np.flatnonzero(truth == label) for label in (0, 1)]
    differences = []
    for _ in range(1000):
        ids = np.concatenate([rng.choice(group, len(group), replace=True) for group in classes])
        ap = [average_precision_score(truth[ids], scores[ids])
              for scores in (year_scores, genre_scores, full_scores)]
        differences.append(np.diff(ap))
    gains = pd.DataFrame(np.quantile(differences, [.025, .975], axis=0),
                         index=["low", "high"], columns=["add_tags", "add_store"])
    gains.loc["estimate"] = [baseline["test_AP"] - year_metrics["test_AP"],
                             metrics["test_AP"] - baseline["test_AP"]]
    gains.to_csv(MODELS / "paired_ap_gains.csv")
    pd.DataFrame({"feature": features.columns, "standardized_logistic_coefficient": classifier.coef_[0]}).to_csv(
        MODELS / "classification_coefficients.csv", index=False)

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2))
    axes[0].hist(eligible.rate * 100, bins=np.arange(0, 105, 5), color="#245a81")
    axes[0].set(xlabel="Positive votes (%)", ylabel="Games", title="Eligible games (at least 100 votes)")
    # Show pooled and within-period means on the regression sample.
    cohort_frame = eligible.loc[y.index].assign(approval=y * 100)
    era_names = ["Through 2014", "2015–2019", "2020–Mar 2025"]
    eras = pd.cut(cohort_frame.year, [-np.inf, 2014, 2019, 2025], labels=era_names)
    by_era = cohort_frame.groupby([eras, "multiplatform"], observed=True).approval.mean().unstack()
    pooled = cohort_frame.groupby("multiplatform").approval.mean().to_frame().T
    pooled.index = ["All releases"]
    means = pd.concat([pooled, by_era])
    means.columns = ["one_os", "multiple_os"]
    means["gap_pp"] = means.multiple_os - means.one_os
    means.to_csv(MODELS / "reception_by_release_period.csv", index_label="release_period")
    axis = axes[1]
    positions = range(len(means))
    axis.hlines(positions, means.one_os, means.multiple_os, color="#a2afb7")
    axis.scatter(means.one_os, positions, label="One OS", color="#aa5d38", zorder=3)
    axis.scatter(means.multiple_os, positions, label="Two or three OS", color="#245a81", zorder=3)
    axis.set(yticks=list(positions), yticklabels=means.index, xlabel="Mean approval (%)",
             title="OS support by release period")
    axis.invert_yaxis()
    axis.legend(loc="upper center", bbox_to_anchor=(.5, -.25), ncol=2, fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "reception_distribution.png", dpi=180)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 2.8))
    for i, name in enumerate(focus):
        row = estimates.loc[name] * 100
        axis.errorbar(row.coefficient, i,
                      xerr=[[row.coefficient-row.ci_low], [row.ci_high-row.coefficient]],
                      fmt="o", color="#245a81", capsize=4)
    axis.axvline(0, color="gray", lw=1)
    axis.set(yticks=range(4), yticklabels=["2+ operating systems", "Zero listed price",
             "log(1 + listed price)", "5 additional languages"],
             xlabel="Adjusted difference in positive-vote share (percentage points)")
    fig.tight_layout()
    fig.savefig(FIGURES / "adjusted_associations.png", dpi=180)
    plt.close(fig)
    build_report(eligible, y, model, estimates, metrics, baseline, sensitivity, year_metrics, gains, means)
    print(estimates.loc[focus].to_string())
    print(metrics)


def plot_preparation(eligible_count, complete_count):
    """Use audit counts from the same run as the models."""
    import json
    counts = json.loads((PREPARATION / "cleaning_audit.json").read_text())["counts"]
    total = counts["source_rows"]
    fig, axes = plt.subplots(2, 1, figsize=(8.3, 4.4))
    fig.subplots_adjust(left=.31, right=.86, top=.90, bottom=.05, hspace=.62)
    panels = [
        ("A   Field cleaning", ["Reported review count", "Reported positive %", "Genre list", "Language list"],
         [counts["invalid_num_reviews_total"], counts["invalid_pct_pos_total"],
          counts["missing_or_invalid_genres"], counts["missing_or_invalid_supported_languages"]],
         "Values marked missing", "#a85c35"),
        ("B   Games available at each stage", ["Cleaned snapshot", "At least one vote",
          "At least 100 votes", "Complete regression inputs"],
         [counts["output_rows"], total - counts["zero_positive_negative_total"],
          eligible_count, complete_count], "Games", "#26647a"),
    ]
    for ax, (title, labels, values, unit, colour) in zip(axes, panels):
        bars = ax.barh(labels, values, color=colour, height=.60)
        ax.invert_yaxis()
        ax.bar_label(bars, labels=[f"{n:,}  ({n/total:.1%})" for n in values], padding=4, fontsize=9)
        ax.set_xlim(0, total * 1.12)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
        ax.set_xticks([])
        ax.tick_params(axis="y", length=0)
        ax.spines[:].set_visible(False)
    fig.savefig(FIGURES / "data_preparation.png", dpi=220)
    plt.close(fig)


def build_report(eligible, response, model, estimates, metrics, baseline, sensitivity, year_metrics, gains, means):
    """Render the four-page report from the fitted models and regenerated labels."""
    styles = getSampleStyleSheet()
    styles["Normal"].fontSize = 11
    styles["Normal"].leading = 15
    story = []

    def paragraph(text):
        story.append(Paragraph(text, styles["Normal"]))
        story.append(Spacer(1, 7))

    def title(text):
        story.append(Paragraph(text, styles["Heading2"]))

    def table(data):
        t = Table(data, hAlign="LEFT")
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 9),
                              ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eff4")),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        story.append(t)
        story.append(Spacer(1, 10))

    from check_genre_playtime import main as build_labels

    # Rebuild the joint labels against the very same cleaned games and split.
    build_labels()
    games = pd.read_csv(PLAYTIME / "joint_game_quality_labels.csv")
    partial = pd.read_csv(MODELS / "partial_correlations.csv").set_index("feature")
    title("Which observable features are associated with player approval on Steam?")
    paragraph("Among Steam games with at least 100 votes, how does the share of positive votes vary with genre, operating-system support, listed price and language coverage? We also test whether these attributes help identify the most highly rated games.")
    platform_est = estimates.loc["multiplatform"]
    paragraph(f"<b>Finding.</b> The apparent approval advantage for Adventure games largely disappears after accounting for the mix of titles. Multi-OS support retains a {platform_est.coefficient*100:.2f}-point association. Tags and store fields both improve identification of highly rated games.")
    title("From the Steam snapshot to the analysis sample")
    table([["1. Clean", "2. Explore", "3. Adjust", "4. Evaluate"],
           ["Audit votes and IDs", "Genres and cohorts", "Model approval", "Test top-decile ranking"]])
    paragraph("The March 2025 Steam Games Dataset [1] combines store, API and SteamSpy records. Each AppID represents one game. Approval is the share of positive votes among positive and negative votes. This denominator is reproducible from its components. The separately reported review total disagrees with their sum in 46,982 records with a valid total.")
    plot_preparation(len(eligible), len(response))
    story.append(Image(str(FIGURES / "data_preparation.png"), width=16.4*cm, height=16.4*4.4/8.3*cm))
    paragraph("Figure 1. Field cleaning (A) and sample selection (B). Percentages use the full snapshot. Invalid review fields include the -1 sentinel. Empty genre or language lists are marked missing. Field-level counts can overlap.")
    paragraph(f"The 100-vote minimum limits the influence of a handful of votes on the approval ranking. It also favours games with established audiences: 22.6% of 2020 releases qualify, versus 11.7% of 2024 releases. We use all {len(eligible):,} eligible games to study approval and the {len(games):,} carrying a selected genre to study playtime.")
    story.append(PageBreak())

    # Use identical games and the same tag-present versus tag-absent contrast
    # for both estimates. This avoids comparing a group mean to a coefficient.
    sample = eligible.loc[response.index]
    rows = []
    for tag in sorted(PLAYTIME_GENRES):
        present = sample.genres_list.map(lambda tags: tag in tags)
        tagged_mean = response.loc[present].mean()
        absent_mean = response.loc[~present].mean()
        estimate = estimates.loc["genre_" + tag]
        rows.append(dict(tag=tag, games=int(present.sum()), approval=tagged_mean*100,
                         raw_gap=(tagged_mean-absent_mean)*100, adjusted=estimate.coefficient*100,
                         low=estimate.ci_low*100, high=estimate.ci_high*100))
    tags = pd.DataFrame(rows).set_index("tag").sort_values("adjusted")
    tags.to_csv(MODELS / "genre_contrasts.csv")

    title("Which genre differences survive adjustment?")
    paragraph(f"Among {len(sample):,} games with complete model inputs, mean approval is {tags.loc['Casual','approval']:.1f}% for titles tagged Casual and {tags.loc['Racing','approval']:.1f}% for Racing. A game can carry both tags. To interpret each one, we compare games carrying that tag with games without it, using the same sample before and after adjustment.")
    fig, ax = plt.subplots(figsize=(8, 3.55), layout="constrained")
    positions = np.arange(len(tags))
    ax.axvline(0, color="#777777", lw=.9)
    ax.scatter(tags.raw_gap, positions+.14, marker="o", facecolors="white",
               edgecolors="#ac5a32", label="Raw mean gap", zorder=3)
    ax.errorbar(tags.adjusted, positions-.14, xerr=[tags.adjusted-tags.low, tags.high-tags.adjusted],
                fmt="D", ms=4, capsize=3, color="#245a81", label="Adjusted gap and 95% interval")
    ax.set(yticks=positions, yticklabels=[f"{tag}  ({n:,})" for tag,n in tags.games.items()],
           xlabel="Difference in approval, tag present minus absent (percentage points)")
    ax.legend(loc="upper center", bbox_to_anchor=(.5,1.18), ncol=2, frameon=False)
    fig.savefig(FIGURES / "genre_contrasts.png", dpi=200)
    plt.close(fig)
    story.append(Image(str(FIGURES / "genre_contrasts.png"), width=16.4*cm, height=7.28*cm))
    paragraph("Figure 2. Counts give the number carrying each tag. The adjusted estimate holds other common tags (including Indie), release cohort and store attributes fixed in an additive regression. Intervals are pointwise HC3 intervals; differences between the eight estimates are exploratory.")
    stages = pd.read_csv(MODELS / "genre_adjustment_stages.csv").set_index("tag")
    adventure = tags.loc["Adventure"]
    strategy = tags.loc["Strategy"]
    paragraph(f"<b>Adventure illustrates the role of composition.</b> Tagged games average {adventure.raw_gap:.2f} percentage points above untagged games. Adding release cohort gives {stages.loc['Adventure','year_only_pp']:+.2f} points; adding the other tags gives {stages.loc['Adventure','year_and_tags_pp']:+.2f}. With store attributes included, the gap is {adventure.adjusted:+.2f} points (95% interval {adventure.low:+.2f} to {adventure.high:+.2f}). The sequence shows how the estimate changes as measured differences enter the comparison. Its attribution depends on the order of adjustment.")
    paragraph(f"<b>Strategy follows a different pattern.</b> Its adjusted association is {strategy.adjusted:+.2f} points ({strategy.low:+.2f} to {strategy.high:+.2f}). Casual retains a positive gap of {tags.loc['Casual','adjusted']:.2f} points. These comparisons describe reviewer responses to the observed mix of titles. A tag also captures differences in audience expectations, and the snapshot does not measure the quality of mechanics or writing.")
    # Both groups use the same eight tags, vote rule, rank cutoff and reference sample.
    groups = games.groupby("high_reception").genre_playtime_percentile
    play = groups.agg(total="size", observed="count", reaches_median=lambda ranks: ranks.ge(.5).sum())
    play["coverage"] = play.observed / play.total
    play["share_among_observed"] = play.reaches_median / play.observed
    play.to_csv(MODELS / "playtime_by_reception.csv")
    story.append(PageBreak())

    title("Which store attributes are associated with approval?")
    paragraph(f"Approval is concentrated near the upper end (median {eligible.rate.median():.1%}, interquartile range {eligible.rate.quantile(.25):.1%} to {eligible.rate.quantile(.75):.1%}). To check whether release timing distorts the pooled platform comparison, we first compare games within release periods [2].")
    story.append(Image(str(FIGURES / "reception_distribution.png"), width=16.4*cm, height=5.25*cm))
    gaps = means.iloc[1:].gap_pp
    paragraph(f"Figure 3. Multi-OS games have higher mean approval in every period. The pooled gap ({means.iloc[0].gap_pp:.2f} percentage points) is smaller than each within-period gap ({gaps.min():.2f} to {gaps.max():.2f}). Pooling attenuates the difference here. Its direction is preserved, so there is no Simpson reversal across these periods.")
    paragraph(f"We fit ordinary least squares to approval for {len(response):,} complete games, giving each game equal weight. Controls include overlapping genre indicators (at least 100 training games), missing genre and release-year indicators (through 2009 pooled). HC3 intervals accommodate unequal residual variances. Partial Pearson r correlates predictor and approval residuals after adjusting both for the other model terms [2].")
    data = [["Store attribute", "Adjusted gap, pp [95% CI]", "Raw r", "Partial r"]]
    for key, label in [("multiplatform","Support for 2+ OS"), ("language_units","Five extra languages"),
                       ("log_price","One unit of log(1 + price)"), ("free","Zero listed price")]:
        est = estimates.loc[key]*100
        r = partial.loc[key]
        data.append([label, f"{est.coefficient:+.2f} [{est.ci_low:+.2f}, {est.ci_high:+.2f}]",
                     f"{r.raw_pearson:+.3f}", f"{r.partial_pearson:+.3f}"])
    table(data)
    platform = [row["coefficient"]*100 for row in sensitivity if row["feature"]=="multiplatform"]
    paragraph(f"OS support has the largest partial correlation of the four attributes. Its adjusted association stays positive across minimum vote counts of 50, 100, 200 and 500 ({min(platform):.2f} to {max(platform):.2f} pp). Language coverage has a small residual association. The zero-price correlation changes sign after adjustment. Its coefficient compares free games with the fitted paid-price curve at zero and is sensitive to the vote cutoff.")
    paragraph(f"The model explains {model.rsquared:.1%} of approval variation. Successful games may receive ports or translations later, and studio resources may affect both support and reception. This snapshot cannot establish the direction of either relationship.")
    story.append(PageBreak())

    title("Can store attributes identify highly rated games?")
    paragraph("Across all eligible genres, we split games within release year (about 70/15/15, seed 950). The training top decile sets the approval cutoff at 134/141 (95.04%), retaining ties across all splits. The logistic models share the release-year split and training-only imputation and scaling. Validation average precision selects regularisation from four values. Validation F1 sets the decision threshold. Average precision (AP) summarises the precision-recall trade-off when highly rated games are uncommon [2].")
    data = [["Test metric", "Year only", "Year + tags", "Year + tags + store"]]
    for label, key in [("Average precision", "test_AP"), ("Precision", "test_precision"),
                       ("Recall", "test_recall")]:
        data.append([label, *[f"{m[key]:.3f}" for m in (year_metrics, baseline, metrics)]])
    table(data)
    def gain_text(column):
        values = gains[column]
        return f"{values.estimate:+.3f} (95% interval {values.low:+.3f} to {values.high:+.3f})"
    paragraph(f"Adding genre tags to release year changes test AP by {gain_text('add_tags')}. Adding store attributes changes it by {gain_text('add_store')}. The intervals use 1,000 paired bootstrap samples of test games, holding class counts and fitted models fixed. They describe uncertainty within this snapshot. Related titles may occur in multiple splits.")
    paragraph(f"At the validation-selected threshold, {metrics['TP']} of {metrics['TP']+metrics['FP']} flagged games qualify, versus {metrics['test_prevalence_AP_baseline']:.1%} in the test set overall. The model helps a curator screen titles but misses {metrics['FN']} highly rated games. Earlier whole-sample exploration and post-release store updates limit interpretation as a launch forecast.")
    title("Does playtime tell the same story?")
    high, other = play.loc[1], play.loc[0]
    paragraph(f"Across the eight genres, {high.share_among_observed:.1%} of highly rated games with usable playtime reach their genre benchmark, versus {other.share_among_observed:.1%} for other games. We rank each game's median lifetime minutes against positive training values within each tag, take the median rank across tags and use the 50th percentile as the benchmark. Ambiguous zeros are excluded. Coverage is only {high.coverage:.1%} and {other.coverage:.1%}, respectively, so the comparison applies to measured games.")
    title("Conclusion")
    paragraph(f"Genre composition matters: the raw Adventure advantage largely disappears after adjustment, whereas Strategy retains a lower mean approval. Multi-OS support has the clearest association among the store attributes ({platform_est.coefficient*100:+.2f} points). Together these fields improve the shortlist, but they cannot tell a designer which mechanics players enjoyed. That question calls for evidence from the reviews themselves.")
    title("References")
    paragraph('[1] <link href="https://www.kaggle.com/dsv/11017460" color="blue">Steam Games Dataset, March 2025 snapshot</link>. Kaggle. Local file: games_march2025_cleaned.csv.')
    paragraph("[2] G. Watson. CS950 lecture slides, University of Warwick. Topics 6 and 8 (performance and partitioning), 13 (partial correlation) and 19 (Simpson's paradox).")
    pdf = REPORT / "steam_player_approval.pdf"

    def footer(canvas, doc):
        canvas.setFillColor(colors.HexColor("#475664"))
        canvas.setFont("Helvetica", 9)
        canvas.drawRightString(19*cm, 1.2*cm, f"CS950   /   {doc.page}")
    SimpleDocTemplate(str(pdf), pagesize=(21*cm, 29.7*cm), title="Which observable features are associated with player approval on Steam?",
                      leftMargin=2*cm, rightMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm).build(
                          story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    main()
