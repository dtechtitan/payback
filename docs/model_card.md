# Payback readiness model card

## Current status

The survey target, EDA, training run, and held-out country evaluation are complete. The logistic baseline slightly outperformed calibrated LightGBM on the held-out countries, so do not claim LightGBM is the better model.

## Intended use

Estimate the likelihood that an adult reported borrowing from a formal bank or similar financial institution in the previous 12 months. This is a demonstration of financial access/readiness for lender outreach, not a creditworthiness, repayment, or default prediction. Do not use it to approve or deny loans.

## Target and data

- Source: World Bank Global Findex 2025 individual survey, 144,090 respondents across 140 economies in the supplied CSV (the supplied project brief says 141; the file itself has 140 distinct economy codes).
- Target: `fin22a`, borrowed from a formal bank or similar financial institution in the past 12 months.
- Codes: 1 yes, 2 no, 3 don't know, 4 refused; system-missing is also present. Only codes 1 and 2 are used for fitting.
- Target valid yes/no responses: 102,644.
- Unweighted yes share among valid responses: 10.19%.
- Survey-weighted yes share among valid responses: 9.48% using `wgt`.
- Special/missing responses: 120 don't know, 190 refused, 41,136 system-missing.

## Predictors

Application-time candidate fields are age, education, household income quintile, workforce status, financial-institution account, mobile-money account, saving, and wage receipt. `female` and `urbanicity` are held for fairness reporting and group summaries only. The target, `borrowed`, and all question-specific `fin*` variables are excluded from model inputs.

The wage receipt item has codes for payment channel, did not receive, and a combined don't-know/refused category. Its code 5 is treated as missing rather than as a real payment behavior.

## Evaluation plan

`src/train.py` reserves economies as a held-out test set and holds out additional economies for probability calibration. It compares weighted ROC-AUC and PR-AUC for a weighted logistic-regression baseline and calibrated LightGBM. The script also reports weighted readiness, observed positive rate, and ROC-AUC by gender and rural/urban groups.

| Model | Held-out country weighted ROC-AUC | Held-out country weighted PR-AUC |
|---|---:|---:|
| Logistic regression baseline | 0.740 | 0.196 |
| Calibrated LightGBM | 0.733 | 0.190 |

## Fairness and limitations

On the held-out countries, the weighted average calibrated readiness was 8.64% for women (code 1) and 10.56% for men (code 2); weighted ROC-AUC was 0.726 and 0.738, respectively. Rural respondents (urbanicity code 1) averaged 9.08% and urban respondents (code 2) 10.40%; weighted ROC-AUC was 0.727 and 0.755. There were 93 held-out respondents with missing rural/urban classification; their weighted readiness was 12.00% and weighted ROC-AUC 0.645. These gaps are descriptive, not proof of fairness.

Findex is a household survey of individuals, not small-business applicants; observed past borrowing is not loan repayment. The survey's country, time, and sampling context may not match a lender's portfolio, and local validation is required before operational use.

## Reproducibility

Run `python -m src.train` after installing the dependencies in `requirements.txt` and placing the World Bank CSV under `data/raw/`. Raw survey data is excluded from Git.
