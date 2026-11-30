# Payback

**The loan pays itself back from the waste it removes.**

Team Data Vanguard, 10Alytics Global Hackathon 2026, Finance track (SDG 12).

## Problem
Businesses around the world lose money every day to generator fuel, kerosene and spoiled stock. Solar-powered equipment such as a solar freezer would stop that waste, but they can't pay for it upfront, and loan providers hold back because they can't see who is ready to borrow or how the loan would be repaid. The finance gap for businesses in developing economies is about $5.7 trillion (World Bank and IFC MSME Finance Gap Report, 2025).

## Solution
Payback helps loan providers fund solar-powered equipment for businesses. It answers three questions:

1. **Will this person likely manage a loan?** A model trained on a World Bank survey of 144,090 people in 140 economies scores each applicant and explains why.
2. **Can the money they already waste pay for the equipment?** The applicant enters what they spend daily on fuel or lose to spoilage. Payback shows how many times that money covers a solar equipment loan, and how much fuel it saves.
3. **In my country, who should I approach first?** Payback ranks groups of people (by age, gender, rural or urban, and work) in the loan provider's own country by how ready they are.

## Live app
https://pay-back.streamlit.app

## Results
- **Target:** borrowed from a bank or similar financial institution in the past 12 months (`fin22a`). 9.5% said yes (survey-weighted), out of 102,644 valid answers.
- **Tested on 20 countries the model never saw** (including Nigeria, Kenya, Benin and Togo).
- **Accuracy:** ROC-AUC 0.740 (logistic baseline) and 0.733 (calibrated LightGBM); PR-AUC about 0.19 against a 9.5% base rate, roughly twice as good as guessing.
- **Fairness:** accuracy is similar for women, men, rural and urban adults (ROC-AUC 0.73 to 0.76). Average predicted readiness: women 8.6%, men 10.6%; rural 9.1%, urban 10.4%.
- **Feature 2 example:** ₦3,000 a day on fuel plus ₦500 of spoiled stock covers a ₦12,000-a-month solar freezer loan 8.9 times; about 1,600 litres of petrol and 3.8 tonnes of CO₂ avoided over 24 months (estimate). If only half the waste goes away, coverage is still 4.4 times.

Full details: `docs/model_card.md`.

## Design choices
- **Tested on unseen countries.** Whole countries are held out, so "global" is tested, not assumed.
- **Gender and location are never model inputs.** They are used only to check fairness and to group people in Feature 3.
- **Only application-time questions** are model features; every other survey question about borrowing is excluded to avoid leakage.
- **The simple and complex models tied.** We kept calibrated LightGBM because SHAP gives each applicant their own reasons.
- **Feature 2 is rule-based on purpose.** A loan provider can check every step, and it works in any currency.
- **Raw data is not in this repo.** The app runs only from the small files in `data/clean/` and `models/`.

## Where to find each deliverable
| Deliverable | Where |
| --- | --- |
| Project proposal | `docs/Payback_Proposal.pdf` |
| Dataset | Source: [Global Findex 2025](https://www.worldbank.org/en/publication/globalfindex) (raw file not re-shared). Processed data: `data/clean/`. Supporting country and price data: `data/external/` |
| Notebooks and scripts | `notebooks/01_eda.ipynb`, `notebooks/02_model.ipynb`; scripts in `src/` (`clean.py`, `train.py`, `explain.py`, `repayment.py`, `country_map.py`) |
| Machine learning model | `models/readiness.joblib`, its inputs in `models/feature_list.json`, results in `docs/model_card.md` and `data/clean/model_metrics.json` |
| Dashboard and prototype | Live app: https://pay-back.streamlit.app (code: `app/streamlit_app.py`) |
| Impact assessment | `docs/Payback_Impact_Assessment.pdf` |
| Charts | `deck/figures/` |
| Final presentation | `docs/Payback_Pitch_Deck.pptx` (12 slides) |
| Demo video | Uploaded with the hackathon submission |

## Run locally
    git clone https://github.com/dtechtitan/payback.git
    cd payback
    conda create -n payback_env python=3.11 -y
    conda activate payback_env
    pip install -r requirements.txt
    streamlit run app/streamlit_app.py

To retrain: download the Findex 2025 individual-level CSV into `data/raw/`, then run `python -m src.train`.

## Deployment
Deployed on Streamlit Community Cloud from `main`, entry point `app/streamlit_app.py`, Python 3.11. `requirements.txt` pins the Python packages; `packages.txt` adds `libgomp1`, which LightGBM needs on Linux.

## Data
Main dataset: [Global Findex 2025, World Bank](https://www.worldbank.org/en/publication/globalfindex) (individual-level microdata, catalog 7860, DOI https://doi.org/10.48529/bk9n-8r43). Supporting data and every Feature 2 price are listed in `data/external/SOURCES.md` and `data/external/prices.csv`.

## Limits
- Findex surveys individuals, not firms, and records who borrowed, not who repaid. Feature 1 measures readiness, not creditworthiness.
- Resource-efficiency indicators are country-level.
- Feature 2 is a transparent calculation from the applicant's own numbers, not machine learning.
- This is a decision aid, not a credit score.

## Team
Mayowa Daniel Tomisin, Yusuf Sanni, Mayowa Anuoluwapo
