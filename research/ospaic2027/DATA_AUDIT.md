# Data audit

Frozen 2026-12-15 from the live KALA modules.

```json
{
  "agency_counts": {
    "ARMY": 6,
    "CIA": 19,
    "DOE": 3,
    "DOS": 3,
    "DOW": 58,
    "FBI": 76,
    "KHAOKALA": 58,
    "NASA": 20,
    "ODNI": 1,
    "USAF": 13
  },
  "caveats": [
    "photo series can be multiple representations of one event",
    "metadata can be filename-derived",
    "credibility labels are curated and not independently validated",
    "description text is not original document language"
  ],
  "documents": 257,
  "duplicate_identifiers": 0,
  "exact_duplicate_rows": 0,
  "heuristic_event_collisions": 100,
  "khao_kala_records": 58,
  "missing_by_field": {
    "agency": 0,
    "era": 99,
    "filename": 0,
    "id": 0,
    "location": 0,
    "redacted": 0,
    "release": 188,
    "size": 24,
    "sourcePath": 0,
    "title": 0,
    "type": 0,
    "year": 99
  },
  "nondeterministic_source_fields": [
    "FBI-Photo-B* size values blanked because manifest.js generates them with Math.random()"
  ],
  "sightings": 52
}
```

Event collisions are a conservative heuristic, not deduplication; source IDs and rows remain intact.
