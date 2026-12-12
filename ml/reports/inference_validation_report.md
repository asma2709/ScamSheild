# ScamShield AI – Phase 8 Inference Validation Report

- **Model:** `best_model.joblib`
- **Representative Samples Tested:** `3`

| Case | Type | Prediction | Risk Score | Risk Level | Fee Signal | Urgency Signal |
|---|---|---|---:|---|---|---|
| `sample_legit_job` | Job | **Legitimate** | 32.38 | Low | 0 | 0 |
| `sample_scam_internship` | Internship | **Legitimate** | 45.68 | Medium | 1 | 1 |
| `sample_scam_job` | Job | **Fraudulent** | 56.98 | Medium | 1 | 1 |
