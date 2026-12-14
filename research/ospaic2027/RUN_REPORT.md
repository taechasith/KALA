# Run report

Execution date: 2026-12-15 (Asia/Bangkok)
Branch: `research/ospaic2027`
Baseline commit: `96350e3c90efc2552319d6a6368664e590a2d28a`
Research commit: `ab3d94c703e7abca58305de28579d4a4adb6095d` (metadata reconciliation; final HEAD is reported by the release audit).
Research tag: `research-v1.0.0-ospaic2027`
Draft GitHub Release: https://github.com/taechasith/KALA/releases/tag/untagged-8434e10b86cc78d22ba0
Seed: `20261215`
Dataset SHA-256 (archive snapshot): `866a37fcd08dc30d6bae0e00655067cbbbe7a71d0872f40c57274e170a92442c`
Package SHA-256: `6A50E063B6E263CD25BF38AA662EC7AB3E99426F97535EA8B0950340EAD0F92C`

Analysis and validation passed. The checkout contains 257 archive records, 52 historical sightings, and 58 Khao Kala records. E3 ROC-AUC was 0.770426; E4 exact date coverage was 51/365 and ±14-day coverage was 365/365; E5 TF-IDF centroid cosine was 0.028158; E6 retained 7 strict cross-source year/location pairs. Figures were generated as SVG, PDF, and 300-DPI PNG and the first-page scaffold PDF render was visually inspected. The production `npm run build` passed.

Lean/LaTeX compilers were unavailable. `manuscript/research_scaffold.pdf` is a review render generated from `main.tex`, not a LaTeX compilation; formal proofs are unverified. The manuscript remains an anonymous scaffold and cannot be submitted as human-authored work.

The source contains a nondeterministic `Math.random()` size field for `FBI-Photo-B*` records. Those non-analytic sizes are blanked in the frozen snapshot; IDs and filenames remain intact. Two consecutive runs now produce the same dataset checksum and result values.

`RESEARCH_RELEASE_READY=true` after the final commit, package, checksum, and draft-release asset update. Lean/lake and LaTeX remain unavailable and are recorded as limitations; no compiler-backed claim is made.

`OSPAIC_SUBMISSION_READY=false` pending a human-authored and human-approved manuscript, final author/AI declarations, and anonymous PDF inspection. The scaffold must not be submitted as if human-authored.
