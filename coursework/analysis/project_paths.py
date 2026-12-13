"""Shared project paths, independent of the current working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEANED = ROOT / "data" / "processed" / "games_analysis_ready.csv"
RESULTS = ROOT / "results"
PREPARATION = RESULTS / "preparation"
EXPLORATION = RESULTS / "exploration"
PLAYTIME = RESULTS / "playtime"
MODELS = RESULTS / "models"
FIGURES = RESULTS / "figures"
REPORT = ROOT / "report"
