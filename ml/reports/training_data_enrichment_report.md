# ScamShield AI – Phase 6 Train-Only Enrichment Report

- **Source:** `train.csv` (test.csv untouched: `True`)
- **Output:** `train_enriched.csv`
- **Synthetic Records Added:** `0`
- **Rows / Labels / Provenance Preserved:** `True` / `True` / `True`

## Before vs. After Counts

| Metric | Before (`train.csv`) | After (`train_enriched.csv`) |
|---|---:|---:|
| Total rows | 12,422 | 12,422 |
| Legitimate (`0`) | 11,891 | 11,891 |
| Fraudulent (`1`) | 531 | 531 |
| Job | 12,000 | 12,000 |
| Internship (Total / Fraud) | 422 / 9 | 422 / 9 |

## Deterministic Features Added

- `has_fee_phrase`: `54` rows
- `has_urgency_phrase`: `808` rows
- `has_anonymized_contact`: `4,250` rows
- `is_internship`: `422` rows
- `text_length_bucket`: `{'long': 10385, 'medium': 1918, 'short': 119}`
