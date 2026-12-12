# ScamShield AI – Phase 7 Cross-Validation Report (Train Set Only)

- **Training File:** `train_enriched.csv` (`12,422` rows; `test.csv` untouched)
- **Cross-Validation:** `5-fold StratifiedGroupKFold` grouped by `description_fingerprint`
- **Selected Best Model (by Macro F1 / PR-AUC):** `linear_svm`

## Overall Out-of-Fold Model Comparison

| Model | Accuracy | Precision | Recall | F1 | Macro F1 | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| `logistic_regression` | 0.9715 | 0.6364 | 0.7778 | 0.7000 | 0.8425 | 0.8105 | 0.9745 |
| `linear_svm` | 0.9841 | 0.8957 | 0.7119 | 0.7933 | 0.8925 | 0.8499 | 0.9765 |

## Separate Job vs. Internship Performance

### `logistic_regression`
- **Job** (`n=12000`, fraud=`522`): Precision `0.6345`, Recall `0.7816`, F1 `0.7004`, Macro F1 `0.8426`, PR-AUC `0.8129`, ROC-AUC `0.9745`, CM `TN=11243, FP=235, FN=114, TP=408`
- **Internship** (`n=422`, fraud=`9`): Precision `0.8333`, Recall `0.5556`, F1 `0.6667`, Macro F1 `0.8303`, PR-AUC `0.7606`, ROC-AUC `0.9731`, CM `TN=412, FP=1, FN=4, TP=5`

### `linear_svm`
- **Job** (`n=12000`, fraud=`522`): Precision `0.8950`, Recall `0.7184`, F1 `0.7970`, Macro F1 `0.8944`, PR-AUC `0.8516`, ROC-AUC `0.9763`, CM `TN=11434, FP=44, FN=147, TP=375`
- **Internship** (`n=422`, fraud=`9`): Precision `1.0000`, Recall `0.3333`, F1 `0.5000`, Macro F1 `0.7464`, PR-AUC `0.7715`, ROC-AUC `0.9863`, CM `TN=413, FP=0, FN=6, TP=3`

## Limitations

- Only 9 fraudulent Internship records exist in train_enriched.csv, so Internship slice metrics have high variance and may under-represent modern student-targeted internship scams.
