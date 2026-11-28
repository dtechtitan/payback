import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import DATA_CLEAN, DATA_EXTERNAL, MODELS  # noqa: E402
from src.repayment import DAYS_PER_PERIOD, waste_to_repayment  # noqa: E402

st.set_page_config(page_title="Payback", layout="wide")

st.title("Payback")
st.caption(
    "Helping lenders fund clean equipment for small businesses: "
    "the loan pays itself back from the waste it removes."
)

tab1, tab2, tab3 = st.tabs(
    ["1. Will they manage a loan?", "2. Can their waste pay for it?", "3. Who to approach first"]
)


@st.cache_data
def load_presets():
    df = pd.read_csv(DATA_EXTERNAL / "prices.csv")
    df = df[df["replaces"].notna() & df["instalment_period"].isin(DAYS_PER_PERIOD.keys())].copy()
    need = df["instalment"].isna() & df["price_total"].notna() & df["term_payments"].notna()
    df.loc[need, "instalment"] = (
        df.loc[need, "price_total"] - df.loc[need, "deposit"].fillna(0)
    ) / df.loc[need, "term_payments"]
    return df.dropna(subset=["instalment"]).reset_index(drop=True)


# ---------- Tab 1: Readiness (Yusuf's model) ----------
with tab1:
    st.subheader("Will this person likely manage a loan?")
    if (MODELS / "readiness.joblib").exists():
        st.success("Model found. Applicant form coming next.")
    else:
        st.info("The readiness model is being trained. This tab will score an applicant and explain why.")


# ---------- Tab 2: Waste-to-repayment ----------
with tab2:
    st.subheader("Can the money they already waste pay for clean equipment?")

    presets = load_presets()
    labels = ["Enter my own numbers"] + [
        f"{r.item.replace('_', ' ')} ({r.country}): {r.currency} {r.instalment:,.2f} {r.instalment_period}"
        for r in presets.itertuples()
    ]
    choice = st.selectbox("Start from a real market example", labels)

    if choice == labels[0]:
        currency, inst, period, term = "NGN", 1500.0, "daily", 365
    else:
        row = presets.iloc[labels.index(choice) - 1]
        currency = row["currency"]
        inst = float(row["instalment"])
        period = row["instalment_period"]
        term = int(row["term_payments"]) if pd.notna(row["term_payments"]) else 365
        st.caption(f"Source: {row['source']}  \nNote: {row['note']}")
        if pd.isna(row["term_payments"]):
            st.caption("Term not published by the provider; 365 payments assumed. Change it below.")

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("**What the business wastes today**")
        fuel = st.number_input(f"Fuel or kerosene spend per day ({currency})", min_value=0.0, value=3000.0, step=100.0)
        spoil = st.number_input(f"Stock lost to spoilage per day ({currency})", min_value=0.0, value=500.0, step=100.0)
        litre_price = st.number_input(
            f"Fuel price per litre ({currency}), optional, 0 to skip", min_value=0.0, value=1367.0, step=10.0
        )
    with col_b:
        st.markdown("**The clean-equipment loan**")
        inst = st.number_input(f"Instalment ({currency})", min_value=0.01, value=inst, step=50.0, key=f"inst_{choice}")
        period = st.selectbox(
            "Paid every", list(DAYS_PER_PERIOD.keys()),
            index=list(DAYS_PER_PERIOD.keys()).index(period), key=f"period_{choice}",
        )
        term = st.number_input("Number of payments", min_value=1, value=term, step=1, key=f"term_{choice}")

    res = waste_to_repayment(fuel, spoil, inst, period, int(term), litre_price or None)

    st.divider()
    if res["covers_loan"]:
        st.success(f"The waste covers this loan {res['coverage']}x. The loan pays itself back.")
    else:
        st.error(f"The waste covers only {res['coverage']}x of this loan. Not a fit at this size.")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Daily waste", f"{currency} {res['daily_waste']:,.0f}")
    m2.metric("Daily loan cost", f"{currency} {res['daily_instalment']:,.0f}")
    left = res["daily_left_over"]
    m3.metric("Left over per day" if left >= 0 else "Short by per day", f"{currency} {abs(left):,.0f}")
    if res["litres_saved_total"]:
        m4.metric("Fuel not burned over the loan", f"{res['litres_saved_total']:,} litres")
    else:
        m4.metric("Loan length", f"{res['loan_days']:,} days")

    st.caption(
        "Rule-based calculation using the applicant's own numbers and published market prices "
        "(data/external/prices.csv). A decision aid, not a credit score."
    )


# ---------- Tab 3: Who to approach first (Yusuf's group scores) ----------
with tab3:
    st.subheader("In my country, who should I approach first?")
    path = DATA_CLEAN / "group_scores.csv"
    if path.exists():
        groups = pd.read_csv(path)
        country = st.selectbox("Country you lend in", sorted(groups["economy"].unique()))
        top = groups[groups["economy"] == country].sort_values("readiness", ascending=False).head(10)
        st.dataframe(top, use_container_width=True, hide_index=True)
    else:
        st.info("Group scores are being built from the model. This tab will rank groups in the lender's own country.")