"""Package private draft and research artifacts without publishing them."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import hashlib

root = Path(__file__).resolve().parent.parent
final = root / "final"
names = ["Do_Aliens_and_Gods_Dream_in_Axioms.pdf", "Do_Aliens_and_Gods_Dream_in_Axioms_ANONYMOUS.pdf", "manuscript.tex", "abstract.txt", "references.bib", "AUTHOR_INFORMATION.md", "AI_CONTRIBUTION_LOG.md", "SCIENTIFIC_AUDIT.md", "PACKAGE_NOTES.md", "CLAIM_CHECK.md"]
files = [final / name for name in names]
files += [root / name for name in ("analysis.py", "validate.py", "requirements.txt", "CODEBOOK.json", "DATA_AUDIT.md")]
for directory in ("data", "results", "figures"):
    files.extend(sorted((root / directory).rglob("*")))
files = [path for path in files if path.is_file()]
target = final / "KALA-research-release.zip"
with ZipFile(target, "w", ZIP_DEFLATED) as archive:
    for path in files:
        archive.write(path, path.relative_to(root).as_posix())
with ZipFile(target) as archive:
    assert archive.testzip() is None
    assert "figures/cosmic_oracle/cosmic_oracle.pdf" in archive.namelist()
    assert "final/manuscript.tex" in archive.namelist()
print(f"{len(files)} files; sha256 {hashlib.sha256(target.read_bytes()).hexdigest()}")
