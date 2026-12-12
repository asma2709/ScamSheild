# ScamShield AI – Dataset Statistics Report (Phase 5)

## Core Counts & Class Imbalance

- **Total cleaned records:** 15,528
- **Legitimate (`0`):** 14,864 (95.72%)
- **Fraudulent (`1`):** 664 (4.28%)
- **Class imbalance ratio (Legitimate : Fraudulent):** 22.39 : 1

## Opportunity Type Distribution (Job & Internship Only)

| Opportunity Type | Legitimate (0) | Fraudulent (1) | Total |
|---|---:|---:|---:|
| Internship | 516 | 11 | 527 |
| Job | 14,348 | 653 | 15,001 |

## Duplicate & Fingerprint Summary

- **Duplicate records removed during cleaning:** 2,350
- **Conflicting-label duplicates removed:** 0
- **Remaining duplicate `(title, description)` pairs:** 0
- **Unique `description_fingerprint` hashes:** 14,530
- **Shared descriptions across distinct titles:** 998

## Dataset Source Distribution

- **EMSCAD:** 15,528 records

## Missing / Unavailable Values Summary

| Column | Missing Count | Missing % |
|---|---:|---:|
| `company_name` | 15,528 | 100.0% |
| `requirements` | 2,193 | 14.12% |
| `location` | 333 | 2.14% |
| `salary_or_stipend` | 12,877 | 82.93% |
| `application_url` | 15,520 | 99.95% |
| `recruiter_email` | 15,526 | 99.99% |
| `contact_information` | 10,324 | 66.49% |
| `company_profile` | 3,024 | 19.47% |
| `benefits` | 6,447 | 41.52% |
| `employment_type` | 3,130 | 20.16% |
| `required_experience` | 5,718 | 36.82% |
| `required_education` | 7,212 | 46.45% |
| `industry` | 4,379 | 28.2% |
| `function` | 5,235 | 33.71% |
| `extracted_urls` | 15,520 | 99.95% |
| `extracted_emails` | 15,526 | 99.99% |
| `cleaned_requirements` | 2,193 | 14.12% |

## Generated Charts (`ml/reports/`)

- `class_distribution.png`
- `opportunity_type_distribution.png`
- `missing_values_summary.png`
- `description_length_distribution.png`
