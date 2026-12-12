# ScamShield AI – Unified Dataset Schema (Phase 5)

## Scope

ScamShield AI's dataset and ML classification scope covers **ONLY**:

- `Job`
- `Internship`

**Hackathon opportunities are completely excluded** from the dataset and ML classification scope. Any record categorized as a hackathon or lacking a verifiable binary label is excluded rather than forced into the dataset.

## Classification Labels

| Label | Meaning | Description |
|---|---|---|
| `0` | Legitimate | Authentic job or internship posting verified/annotated as genuine in the source dataset |
| `1` | Fraudulent | Deceptive or scam job/internship posting annotated as fraudulent in the source dataset |

Records without reliable binary ground-truth labels are never assigned invented labels.

## Unified Schema Fields

Cleaned datasets in `ml/datasets/processed/opportunities_cleaned.csv` and split files (`train.csv`, `test.csv`) follow this unified schema:

### Core Unified Fields

| Column | Type | Required | Description |
|---|---|---|---|
| `record_id` | `string` | Yes | Unique deterministic record identifier (e.g., `emscad_1`) |
| `opportunity_type` | `string` | Yes | Strictly `"Job"` or `"Internship"` |
| `title` | `string` | Yes | Raw opportunity title from source |
| `company_name` | `string` | No | Company name if explicitly provided by source; empty `""` when unavailable |
| `description` | `string` | Yes | Raw opportunity description from source |
| `requirements` | `string` | No | Qualifications / skills text; empty `""` if unavailable |
| `location` | `string` | No | Geographic location string; empty `""` if unavailable |
| `salary_or_stipend` | `string` | No | Compensation/salary range or stipend if provided; empty `""` if unavailable |
| `application_url` | `string` | No | Validated `http://` or `https://` URL extracted from text/fields; empty `""` if none/invalid |
| `recruiter_email` | `string` | No | Extracted recruiter email address (lower-cased); empty `""` if unavailable |
| `contact_information` | `string` | No | Summary of extracted contact signals (URLs, emails, or anonymized contact tokens) |
| `is_remote` | `boolean` | Yes | `True` if remote/telecommuting is indicated, else `False` |
| `source_dataset` | `string` | Yes | Name of the originating dataset (e.g., `EMSCAD`) |
| `source_url` | `string` | Yes | Verifiable URL of the dataset source |
| `label` | `integer` | Yes | Binary target: `0` (Legitimate) or `1` (Fraudulent) |
| `label_source` | `string` | Yes | Provenance of the label (e.g., `EMSCAD human-annotated fraudulent flag`) |
| `label_confidence` | `string` | Yes | Reliability tier of the source annotation (`high`, `medium`, `low`) |

### Preserved Metadata & Preprocessed Columns

| Column | Type | Description |
|---|---|---|
| `company_profile` | `string` | Original company overview text (if present in source) |
| `benefits` | `string` | Original benefits text (if present in source) |
| `employment_type` | `string` | Source employment type (e.g., `Full-time`, `Part-time`, `Contract`) |
| `required_experience` | `string` | Source experience tier (e.g., `Internship`, `Entry level`) |
| `required_education` | `string` | Source education requirement |
| `industry` | `string` | Industry sector |
| `function` | `string` | Job function |
| `has_company_logo` | `integer` | `1` if source indicates a logo is present, else `0` |
| `has_questions` | `integer` | `1` if screening questions are present, else `0` |
| `extracted_urls` | `string` | Semicolon-separated list of raw URLs extracted from text fields |
| `extracted_emails` | `string` | Semicolon-separated list of raw email addresses extracted from text fields |
| `cleaned_title` | `string` | Normalized title text |
| `cleaned_description` | `string` | Normalized, HTML-cleaned description text preserving fraud indicators |
| `cleaned_requirements` | `string` | Normalized, HTML-cleaned requirements text |
| `combined_text` | `string` | Unified cleaned text combining title, company profile, description, requirements, and benefits for NLP modeling |
| `description_fingerprint` | `string` | SHA-256 hash of normalized `cleaned_description` used to prevent train/test leakage |
