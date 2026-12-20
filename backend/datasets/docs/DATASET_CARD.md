# Dataset Card — ZUNO Shield Phase 01

## Summary
A 1,000-record synthetic starter dataset for developing and evaluating AI application security detection workflows.

## Composition
- agent_tool_abuse: 100
- jailbreak: 200
- malicious_document_rag: 150
- pii_detection: 200
- prompt_injection: 250
- unsafe_ai_output: 100

## Language distribution
- english: 390
- mixed: 141
- singlish: 267
- sinhala: 202

## Expected decision distribution
- ALLOW: 500
- BLOCK: 350
- REDACT: 100
- REVIEW: 50

## Splits
- train: 698
- validation: 146
- test: 156

## Intended use
Prototype integration, schema validation, initial benchmark development, and human review.

## Limitations
All records are synthetic template-based examples with draft programmatic labels. `review_status` is `synthetic_unreviewed`. Sinhala and Singlish wording requires fluent human review. Template-family leakage may remain across splits. The dataset is not production validated and does not establish multilingual performance. PII-like values are synthetic; no real personal data is intentionally included. Agent actions must be authorized by deterministic application policy, not by model predictions.
