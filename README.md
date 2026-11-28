# Payback

Team Data Vanguard, 10Alytics Global Hackathon 2026, Finance track (SDG 12).

## Problem
<2 to 3 lines, filled Sunday>

## Solution
Payback helps lenders fund clean equipment for businesses. It answers three questions:

1. **Will this person likely manage a loan?** A model trained on a World Bank survey of about 145,000 people in 141 countries scores each applicant and explains why.
2. **Can the money they already waste pay for the equipment?** The applicant enters what they spend daily on fuel or lose to spoilage. Payback shows which clean-equipment loan that money could repay, and how much fuel and waste it saves.
3. **In my country, who should I approach first?** Payback ranks groups of people (by age, gender, rural or urban, and work) in the lender's own country by how ready they are and how many of them there are.

## Live app
<Streamlit link>

## Results
<frozen metrics, Sunday 12 noon>

## Run locally
    git clone https://github.com/dtechtitan/payback.git
    cd payback
    conda create -n payback_env python=3.11 -y
    conda activate payback_env
    pip install -r requirements.txt
    streamlit run app/streamlit_app.py

## Data
See `data/external/SOURCES.md`. Raw Findex microdata is not included; download it from the World Bank Microdata Library into `data/raw/`.

## Limits
- Findex surveys individuals, not firms.
- Resource-efficiency indicators are country-level.
- Feature 2 is a transparent calculation, not machine learning.
- This is a decision aid, not a credit score.

## Team
Mayowa Daniel Tomisin, Yusuf Sanni