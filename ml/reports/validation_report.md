# ScamShield AI – Dataset Validation Report

- **Validation Status:** PASSED
- **Total Records:** 15,528
- **Errors:** 0
- **Warnings:** 7

## Errors

- None. All structural, schema, label, and scope checks passed.

## Warnings

- **[CLASS_IMBALANCE]** Severe class imbalance detected: minority class represents 4.28% of records.
- **[SHARED_DESCRIPTIONS]** 998 records share an identical description with another title; group-aware splitting is required to avoid leakage.
- **[HIGH_MISSING_RATE]** Optional column 'company_name' is empty in 100.00% of records (15528/15528).
- **[HIGH_MISSING_RATE]** Optional column 'salary_or_stipend' is empty in 82.93% of records (12877/15528).
- **[HIGH_MISSING_RATE]** Optional column 'application_url' is empty in 99.95% of records (15520/15528).
- **[HIGH_MISSING_RATE]** Optional column 'recruiter_email' is empty in 99.99% of records (15526/15528).
- **[LOW_INTERNSHIP_FRAUD_SAMPLES]** Only 11 fraudulent Internship records are available; internship-specific fraud coverage is limited.

## Distribution Summary

- **Class counts:** `{'0': 14864, '1': 664}`
- **Opportunity types:** `{'Job': 15001, 'Internship': 527}`
- **Sources:** `{'EMSCAD': 15528}`
