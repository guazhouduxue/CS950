"""Record the installed analysis environment and correct draft formatting."""
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
packages = ["numpy", "pandas", "scipy", "statsmodels", "matplotlib", "scikit-learn", "reportlab"]
(HERE / "requirements.txt").write_text(
    "\n".join(f"{package}=={version(package)}" for package in packages) + "\n")
path = HERE / "build_coursework_draft.py"
text = path.read_text()
text = text.replace("LogisticRegression(C=c, max_iter=2000)", "LogisticRegression(alpha=1/c, max_iter=2000)")
text = text.replace("topMargin=1.6*cm, bottomMargin=1.6*cm", "topMargin=2*cm, bottomMargin=2*cm")
text = text.replace('for name in ["multiplatform", "free", "log_price", "language_units"]:\n        row = estimates.loc[name] * 100\n        summary.append(f"| {name}',
'''for name, label in [("multiplatform", "支持至少两个操作系统"), ("free", "零价格指示项（含价格变换控制）"), ("log_price", "log(1 + 价格) 增加一单位"), ("language_units", "增加五种支持语言")]:
        row = estimates.loc[name] * 100
        summary.append(f"| {label}''')
path.write_text(text)
