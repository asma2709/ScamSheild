# ScamShield AI – Train / Test Split Report (Phase 5)

- **Method:** `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42) grouped by description_fingerprint`
- **Stratification basis:** `opportunity_type + label`
- **Random seed:** `42`
- **Total records:** 15,528
- **Overlapping `record_id`:** 0
- **Overlapping `description_fingerprint`:** 0

| Split | Total | % Dataset | Legitimate (0) | Fraudulent (1) | Fraud % | Jobs | Internships (Fraud) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Train | 12,422 | 80.0% | 11,891 | 531 | 4.27% | 12,000 | 422 (9) |
| Test | 3,106 | 20.0% | 2,973 | 133 | 4.28% | 3,001 | 105 (2) |

## Limitations

- Fraudulent Internship samples are scarce in EMSCAD (11 total; 2 in test set). Evaluate internship slice carefully in Phase 6.
