# Payback readiness model card

This document explains what the model does, what information it uses, and what its results mean in plain language.

## Current status

The survey review, training run, and evaluation on economies set aside from training are complete. The logistic regression baseline scored slightly higher than calibrated LightGBM in that evaluation.

## Intended use

The model estimates how likely an adult is to report borrowing from a formal bank or similar financial institution in the previous 12 months. It is a demonstration of financial access for lender outreach. It does not estimate whether someone can repay a loan or will default. Do not use it to approve or deny loans.

## Target and data

- Source: World Bank Global Findex 2025 individual survey, 144,090 respondents across 140 economies.
- Target: `fin22a`, borrowed from a formal bank or similar financial institution in the past 12 months.
- Codes: 1 yes, 2 no, 3 don't know, 4 refused; system-missing is also present. Only codes 1 and 2 are used for fitting.
- Valid yes/no answers: 102,644.
- Among those valid answers, 10.19% said yes without survey weighting.
- Applying the survey weights (`wgt`), 9.48% said yes. This weighted figure is intended to better represent the survey population.
- Other answers: 120 don't know, 190 refused, and 41,136 system-missing.

## Predictors

The model uses age, education, household income group, work status, whether the person has a financial-institution or mobile-money account, saving, and wage receipt. Gender (`female`) and residence (`urbanicity`) are kept for group reporting only. The target answer and question-specific `fin*` fields are not model inputs, to prevent the answer or closely related survey questions from giving away the result.

The wage receipt item includes payment method, no wages received, and a combined don't-know/refused answer. Code 5 is treated as missing information, not as a payment behavior.

## Evaluation plan

The training process sets aside entire economies for testing, so test respondents come from countries not used to fit the model. It also reserves other economies to calibrate LightGBM's scores. The table compares the weighted ROC-AUC and PR-AUC scores of logistic regression and calibrated LightGBM on the held-out economies. A higher score indicates better ranking in this evaluation; it does not guarantee good results in another country or year.

| Model | Held-out country weighted ROC-AUC | Held-out country weighted PR-AUC |
|---|---:|---:|
| Logistic regression baseline | 0.740 | 0.196 |
| Calibrated LightGBM | 0.733 | 0.190 |

## Fairness and limitations

On the held-out economies, the model's average score was 8.64% for women and 10.56% for men; their weighted ROC-AUC scores were 0.726 and 0.738. For rural respondents the average score was 9.08%, and for urban respondents it was 10.40%; their weighted ROC-AUC scores were 0.727 and 0.755. The group with no rural/urban classification had 93 respondents, an average score of 12.00%, and weighted ROC-AUC of 0.645. These are group summaries, not proof of fairness. They can also reflect differences in the survey sample and its context.

Findex is a survey of individuals, not small-business applicants. Reporting past borrowing does not tell us whether a loan was repaid. Countries, survey timing, and who answered may differ from a lender's customers. Further local checks are needed before any operational use.

## Reproducibility

The saved training results are in `data/clean/model_metrics.json`. To repeat training, install the dependencies in `requirements.txt` and place the World Bank survey CSV under `data/raw/`, then run `python -m src.train`. The raw survey data is excluded from Git.
