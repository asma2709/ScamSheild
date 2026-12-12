# ScamShield AI – Dataset Sources & Provenance (Phase 5)

## Scope

ScamShield AI's dataset and ML classification scope includes **ONLY**:

1. **Job** opportunities (`opportunity_type = "Job"`)
2. **Internship** opportunities (`opportunity_type = "Internship"`)

**Hackathon opportunities are completely excluded** from the dataset and ML classification scope.

---

## Primary Collected Dataset

### Employment Scam Aegean Dataset (EMSCAD)

| Attribute | Details |
|---|---|
| **Dataset Name** | Employment Scam Aegean Dataset (EMSCAD) – *Real / Fake Job Posting Prediction* |
| **Original Creators** | Laboratory of Information & Communication Systems Security, Department of Information and Communication Systems Engineering, University of the Aegean (Vidros, S., Kolias, C., Kambourakis, G., & Akoglu, L., *Future Internet* 2017, 9(1), 6) |
| **Original Academic URL** | `http://emscad.samos.aegean.gr/` (unreachable via TLS/HTTPS during collection on 2026-12-11) |
| **Verified Download Source Used** | Kaggle: `https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction` |
| **License** | CC0: Public Domain |
| **Collection Date (Downloaded)** | 2026-12-11 (original postings span 2012–2014) |
| **Local Raw File** | `ml/datasets/raw/emscad_fake_job_postings.csv` (SHA-256: `59253295129D8B6A27607F9904F7D4DDF4DBB0EE35E079C7EB51B58B5E62BF60`) |
| **Actual Downloaded Records** | **17,880** rows (18 columns) |
| **Raw Class Distribution** | `0` (Legitimate): **17,014** · `1` (Fraudulent): **866** |
| **Raw Internship-Matching Rows** | **539** (`required_experience == "Internship"` or `\bintern(ship)?\b` in title): `528` legitimate, `11` fraudulent |
| **Cleaned Unified Records** | **15,528** rows (`14,864` legitimate, `664` fraudulent; `15,001` Job, `527` Internship) |
| **Label Provenance** | `fraudulent` binary flag manually annotated by University of the Aegean researchers (`0` = Legitimate, `1` = Fraudulent) |

---

## Audited Public Datasets Excluded from Merging

To satisfy strict non-duplication and anti-fabrication standards, the following public datasets were downloaded/inspected during Phase 5 and **intentionally excluded** from the primary training corpus:

| Dataset / Repository | Platform & URL | License | Size | Reason Excluded |
|---|---|---|---|---|
| `birundhaveeramani/internship-fraud-dataset` | Kaggle (`https://www.kaggle.com/datasets/birundhaveeramani/internship-fraud-dataset`) | CC0 | 17,880 rows | Verified to be a re-upload/mirror of EMSCAD (`Offer_id=1` "Marketing Intern", `17,014` legit / `866` fraud) with Excel UTF-8 mojibake and unnamed empty columns. Merging would duplicate EMSCAD. |
| `akshujey/Internship-Job-Scam-Dataset` & `agnialf/Internship-Job-Scam-Dataset` | Hugging Face (`https://huggingface.co/datasets/akshujey/Internship-Job-Scam-Dataset`) | Not declared | 900 rows | Identical mirrors of each other; 824 rows are a subset of EMSCAD (`EMSCAD_real_fake_job_postings`) and 76 rows are rule-augmented synthetic `"suspicious"` variants. |
| `gplsi/fake_job_postings_balanced_en` | Hugging Face (`https://huggingface.co/datasets/gplsi/fake_job_postings_balanced_en`) | CC-BY-4.0 | 1,730 rows | Balanced subset derived directly from EMSCAD (`865` fraud + `865` legit). |
| `redasers/difraud` (`job_scams`) & Zenodo `8371762` (`job_scams.jsonl`) | Hugging Face / Zenodo (`https://zenodo.org/record/8371762`) | MIT / CC-BY-4.0 | ~14,295 rows | Cleanlab-filtered subsets derived from EMSCAD. Merging would duplicate EMSCAD and risk train/test leakage. |
| `sohaibdevv/Tech-Job-Scams-and-Predatory-Recruitment` | Hugging Face (`https://huggingface.co/datasets/sohaibdevv/Tech-Job-Scams-and-Predatory-Recruitment`) | CC-BY-4.0 | 1,000 rows | Contains only scam patterns (no legitimate class) and consists of only 217 unique templated/adversarial text patterns rather than real-world collected job postings. |

---

## Known Dataset Limitations

1. **Limited Internship-Specific Scam Coverage:** Independent, publicly licensed, non-EMSCAD internship scam datasets with verified ground-truth labels are scarce. Within EMSCAD, only **527** cleaned postings are classified as `Internship` (**516** legitimate, **11** fraudulent; `9` fraudulent in `train.csv` and `2` fraudulent in `test.csv`). Job datasets alone cannot represent every student-specific internship scam pattern (such as WhatsApp/Telegram registration-fee or certificate-selling schemes).
2. **Severe Class Imbalance:** Fraudulent postings represent **4.28%** (`664 / 15,528`, ratio `22.39 : 1`) of the cleaned dataset. Phase 6 training must handle imbalance explicitly (e.g., `class_weight="balanced"`, precision-recall/F1 evaluation) without leaking test data.
3. **Historical Timeframe & Anonymization:** EMSCAD postings were collected between 2012 and 2014 and mask many URLs, emails, and phone numbers as `#URL_<hash>#`, `#EMAIL_<hash>#`, and `#PHONE_<hash>#`. Consequently, raw `application_url` and `recruiter_email` fields are empty in >99.9% of cleaned EMSCAD records, and `company_name` is unavailable as a separate field (represented instead within `company_profile`).
4. **Future Collection Recommendation:** In later phases, supplement EMSCAD with consent-verified, real student-submitted job and internship reports stored in `ml/datasets/external/` before retraining production models.
