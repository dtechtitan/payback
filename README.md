# Payback

Team Data Vanguard, 10Alytics Global Hackathon 2026, Finance track (SDG 12).

## Problem
<2 to 3 lines, filled Sunday>

## Solution
A decision aid for lenders with three features:
1. **Readiness:** a model trained on World Bank Global Findex 2025 microdata that scores how likely an applicant profile is to use formal finance, with reasons.
2. **Waste-to-repayment:** shows which clean-equipment loan an applicant's current fuel and spoilage spending could repay, and the resources saved.
3. **Where to grow:** ranks countries by readiness and resource-efficiency potential.

## Live app
<Streamlit link>

## Results
<frozen metrics, Sunday 12 noon>

## Run locally
```bash
git clone <repo url>
cd <repo name>
conda create -n <env name> python=3.11 -y
conda activate <env name>
pip install -r requirements.txt
streamlit run app/streamlit_app.py
```

## Data
See `data/external/SOURCES.md`. Raw Findex microdata is not included; download it from the World Bank Microdata Library into `data/raw/`.

## Limits
- Findex surveys individuals, not firms.
- Resource-efficiency indicators are country-level.
- Feature 2 is a transparent calculation, not machine learning.
- This is a decision aid, not a credit score.

## Team
Mayowa Daniel Tomisin, Yusuf Sanni