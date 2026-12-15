"""Create a reviewable research-only archive, without proposed author files."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib

root = Path(__file__).resolve().parent.parent
paths = [root / name for name in ("README.md", "VERSION", "PROTOCOL.md", "requirements.txt", "Makefile", "analysis.py", "CODEBOOK.json", "DATA_AUDIT.md", "validate.py", "AI_SYSTEM_AUDIT.md", "REVISION_MAP.md", "LITERATURE_NOTES.md", "LITERATURE_EVIDENCE_MATRIX.csv")]
for folder in ("data", "results"):
    paths += [p for p in (root / folder).rglob("*") if p.is_file()]
paths += [root / "final" / name for name in ("SCIENTIFIC_AUDIT.md", "CLAIM_CHECK.md")]
paths += [p for p in (root / "figures").rglob("*") if p.is_file()]
destination = root / "final" / "KALA-research-only-review.zip"
with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
    for path in paths:
        archive.write(path, path.relative_to(root).as_posix())
with ZipFile(destination) as archive:
    assert archive.testzip() is None
    assert not any("AUTHOR_INFORMATION" in n or n.endswith("manuscript.tex") for n in archive.namelist())
print(f"{len(paths)} files; sha256 {hashlib.sha256(destination.read_bytes()).hexdigest()}")

public_destination = root / "release" / "KALA-research-v1.1.0.zip"
with ZipFile(public_destination, "w", ZIP_DEFLATED) as archive:
    for path in paths:
        archive.write(path, path.relative_to(root).as_posix())
with ZipFile(public_destination) as archive:
    assert archive.testzip() is None
    names = archive.namelist()
    assert not any("AUTHOR_INFORMATION" in n or n.endswith("manuscript.tex") or n.endswith(".pdf") and n.startswith("final/") for n in names)
print(f"public release: {len(paths)} files; sha256 {hashlib.sha256(public_destination.read_bytes()).hexdigest()}")
