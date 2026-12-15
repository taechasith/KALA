# Internal scientific audit - revised release 1.1.0

This document is an AI-generated research aid, not an OSPAIC submission. It records the repaired public research release and the boundaries that remain for human authors.

## Findings requiring correction before manuscript use

Update: the items below describe defects found in the initial release. The current working analysis calculates entropy over full signatures, labels adjacent-row distances correctly, accurately states the non-leap calendar policy, and excludes missing years consistently in the E6 observed and permuted pair counts. It still does not construct a diagonal signature, preserve event families, evaluate leap-day birthdays, compute a threshold, or make the criteria fully nested. The initial release ZIP remains historical and has not yet been replaced with these working results.

- E1 compares each row with the next row, not a constructed diagonal counterpart. It does not test whether a novel signature is assembled from familiar substructures. The reported entropy is computed from the index of the first active one-hot feature, not the entropy of whole-record signatures. Do not present these as demonstrated diagonal novelty or signature entropy.
- E2 globally permutes individual locations. It does not preserve event families or within-stratum location assignments. Its statistic counts year/location cells containing more than one agency, not network connectivity. The null interval describes the simulated null distribution; it is not an interval for an effect on a population. Missing years are grouped as an empty string.
- E3 simulates four independent normal features, with a shifted mean for one class. It evaluates a single strength, not an archival reporting model or multiple strengths. The reported AUC is conditional on that particular synthetic simulation; it does not establish detection of extraterrestrial intelligence.
- E4 evaluates a 365-day calendar. The code drops February 29 rather than mapping it as the saved result claims, and does not evaluate leap-day birthdays. The reported non-leap coverage is descriptive of curated dates and cannot validate personalized claims.
- E5 uses curated titles and locations, not original document text; the two groups differ in size, format and period. Its cosine and lexical counts cannot isolate cultural differences or establish semantic equivalence.
- E6 observed matching excludes missing numeric years, while its null groupby includes missing years. Thus the saved observed and null statistics are not comparable. The first two plotted criteria are not nested, and the stated threshold is not computed. Do not interpret the null comparison or threshold.
- The existing Lean files are explicitly unverified and do not establish the requested diagonal construction. No machine-verified claim should be made.

## Editorial and authorship boundary

OSPAIC's AI policy prohibits AI-written submissions and also disallows upstream AI contributions that would support a coauthorship claim if made by a person. The requested AI-generated manuscript would be an internal draft only; labeling it cannot make it eligible. Both proposed authors' approval and authorial contributions remain unconfirmed. Do not submit, upload identifiable drafts, invent their declarations, or imply that the second proposed author has approved the project.

Sources: https://ospaic.org/policies/ and https://ospaic.org/call-for-papers/ (accessed 2026-12-15).

## Release 1.1.0 repair record

The revised public artifacts separate 257 documents, 90 video records and 52 sightings, with explicit provenance and missingness fields. E1 verifies 64/64 finite synthetic non-membership constructions and zero valid one-hot counterparts. E2 observes zero complete-case cross-agency cells; its global constrained null has mean 5.333 and 95% interval 2-8, while the format-by-agency condition is degenerate. E3 uses KALA-derived pair features across injected coordination strengths and is not an alien detector. E4 evaluates all windows 0-30 against 365- and 366-day calendars; observed complete coverage occurs at +/-12 days. E5 uses normalized title-only prevalence with explicit denominators. E6 uses nested counts 9870, 781, 285, 0, 0 and renames the final comparison an operational association percentile.

The direct AI-system analysis is static and deterministic: it documents retrieval, prompt context truncation, fallback behavior and confidence rules without claiming an executed model response. The old v1.0.0 ZIP remains historical; v1.1.0 is the corrected public research archive.
