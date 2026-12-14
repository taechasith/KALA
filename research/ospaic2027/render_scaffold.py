"""Render the anonymous scaffold to a reviewable PDF when LaTeX is unavailable."""
from pathlib import Path
import textwrap
import matplotlib
matplotlib.use("Agg")
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parent
src = ROOT / "manuscript" / "main.tex"
out = ROOT / "manuscript" / "research_scaffold.pdf"
text = src.read_text(encoding="utf-8")
plain = text.replace("\\", "").replace("{", "").replace("}", "")
lines = []
for paragraph in plain.splitlines():
    paragraph = paragraph.strip()
    if not paragraph or paragraph.startswith("documentclass") or paragraph.startswith("usepackage"):
        continue
    lines.extend(textwrap.wrap(paragraph, width=96) or [""])

def page_for(page):
    fig = Figure(figsize=(8.27, 11.69)); ax = fig.add_subplot(111); ax.axis("off")
    ax.text(.08, .96, "KALA OSPAIC 2027 — Anonymous research scaffold", va="top", fontsize=13, weight="bold")
    ax.text(.08, .92, "Review render; source: manuscript/main.tex", va="top", fontsize=8, color="0.35")
    ax.text(.08, .88, "\n".join(page), va="top", family="DejaVu Sans", fontsize=9, linespacing=1.35)
    return fig

with PdfPages(out) as pdf:
    for start in range(0, len(lines), 42):
        pdf.savefig(page_for(lines[start:start + 42]))
print(out)
