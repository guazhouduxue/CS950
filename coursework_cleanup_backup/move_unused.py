"""Archive superseded files and verified duplicates outside coursework."""
from pathlib import Path
import filecmp

backup = Path(__file__).resolve().parent
coursework = backup.parent / "coursework"

candidates = [
    ".matplotlib", "analysis/__pycache__", "analysis/finalize_draft_setup.py",
    "analysis/run_analysis.py", "results/exploratory_report.md",
    "results/feature_associations.csv", "results/genre_summary.csv", "results/draft_v1",
]

copy_dir = coursework / "ppt copy"
if copy_dir.is_dir():
    for path in sorted(copy_dir.iterdir()):
        primary = coursework / "ppt" / path.name
        if path.is_file() and primary.is_file() and filecmp.cmp(path, primary, shallow=False):
            candidates.append(str(path.relative_to(coursework)))

topic = "Topic 13 - Mutual Information and Partial Correlation.pdf"
original, duplicate = coursework / "ppt" / topic, coursework / "archive" / topic
if original.is_file() and duplicate.is_file() and filecmp.cmp(original, duplicate, shallow=False):
    candidates.append(f"archive/{topic}")

for name in candidates:
    source = coursework / name
    if not source.exists():
        continue
    destination = backup / name
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    source.rename(destination)
    print(f"Moved {name}")
