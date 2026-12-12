# ScamShield AI – Phase 8 Final Holdout Evaluation Report

- **Holdout File:** `test.csv` (`3,106` rows, read-only)
- **Frozen Model:** `linear_svm` (`best_model.joblib`)
- **Retrained or Tuned on Test:** `False`

## Overall Holdout Metrics

| Metric | Value |
|---|---:|
| Accuracy | 0.9881 |
| Precision | 0.9068 |
| Recall (Fraud) | 0.8045 |
| F1-score | 0.8526 |
| Macro F1 | 0.9232 |
| PR-AUC | 0.8882 |
| ROC-AUC | 0.9836 |

- **Confusion Matrix:** `TN=2962, FP=11, FN=26, TP=107`

## Separate Job vs. Internship Results

- **Job** (`n=3001`, fraud=`131`): Accuracy `0.9877`, Precision `0.9052`, Recall `0.8015`, F1 `0.8502`, Macro F1 `0.9219`, PR-AUC `0.8868`, ROC-AUC `0.9832`, CM `TN=2859, FP=11, FN=26, TP=105`
- **Internship** (`n=105`, fraud=`2`): Accuracy `1.0000`, Precision `1.0000`, Recall `1.0000`, F1 `1.0000`, Macro F1 `1.0000`, PR-AUC `1.0`, ROC-AUC `1.0`, CM `TN=103, FP=0, FN=0, TP=2`

## Limitations

- test.csv contains only 2 fraudulent Internship records out of 105 total Internships, so Internship recall/F1 has very high variance and cannot robustly measure real-world student internship scams.
