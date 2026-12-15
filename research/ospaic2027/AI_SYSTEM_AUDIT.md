# Static KALA AI-system audit

This deterministic code-path audit executes no model call. The API grounds prompts in document metadata, truncates text at 40,000 characters, and uses filename clues for binary PDFs. The meta-analysis endpoint exposes document associations without an explicit null model or provenance check; separate videos and curated sightings are outside its document catalog. These are source-grounding facts, not observations of LLM behavior.
