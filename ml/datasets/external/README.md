# External / Supplemental Datasets

Place any future consent-verified or externally curated Job / Internship datasets (CSV/JSONL) in this directory.

During Phase 5 dataset auditing, the following external public resources were inspected and intentionally **excluded** from the primary training corpus to prevent mirror duplication and synthetic-template bias:

1. **`birundhaveeramani/internship-fraud-dataset`** (Kaggle, CC0) — verified to be a 17,880-row re-upload of EMSCAD (`fake_job_postings.csv`) with Excel encoding artifacts.
2. **`akshujey/Internship-Job-Scam-Dataset`** & **`agnialf/Internship-Job-Scam-Dataset`** (Hugging Face) — identical 900-row mirrors derived from EMSCAD plus 76 rule-augmented synthetic "suspicious" variants.
3. **`gplsi/fake_job_postings_balanced_en`** (Hugging Face, CC-BY-4.0) — 1,730-row balanced subset of EMSCAD.
4. **`redasers/difraud` (`job_scams`)** (Hugging Face, MIT) & **Zenodo `8371762` (`job_scams.jsonl`)** (CC-BY-4.0) — cleaned subsets derived from EMSCAD.
5. **`sohaibdevv/Tech-Job-Scams-and-Predatory-Recruitment`** (Hugging Face, CC-BY-4.0) — 1,000 scam-only rows containing 217 unique templated adversarial patterns without a legitimate control class.

Future Phase 6+ additions should prioritize authentic, non-EMSCAD student internship postings (both legitimate and scam-verified) collected with explicit user consent or verifiable open licensing.
