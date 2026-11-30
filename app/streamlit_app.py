"""Payback: a loan provider tool that finds borrowers ready for solar-powered equipment and shows
the loan can be repaid from the waste it removes."""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import DATA_CLEAN, DATA_EXTERNAL, MODELS  # noqa: E402
from src.repayment import DAYS_PER_PERIOD, waste_to_repayment  # noqa: E402

INK, CARD, CREAM = "#14110F", "#26201B", "#F4EDE1"
LIME, ORANGE, OCHRE, GREEN, MUTED = "#D4F24C", "#E8562A", "#F2B33D", "#1F6E5A", "#B5A894"
RED = "#E5484D"
GLOBAL_AVG = 0.0948  # survey-weighted share who borrowed formally, Findex 2025

st.set_page_config(page_title="Payback", page_icon="💚", layout="wide")


def html(s):
    """Render raw HTML. Lines are joined so Markdown never treats indentation as code."""
    st.markdown(" ".join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


html(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Inter+Tight:wght@400;600;800&display=swap');
.stApp {{ background:{INK}; }}
header[data-testid="stHeader"], [data-testid="stToolbar"], #MainMenu, footer {{ display:none !important; }}
.block-container {{ padding-top:2rem !important; max-width:1180px; }}
.stApp, .stApp p, .stApp label, .stApp li, .stApp input, .stApp div {{ font-family:'Inter Tight', Arial, sans-serif; }}
.pb-head {{ display:flex; align-items:center; gap:14px; padding-bottom:18px; border-bottom:1px solid #2f2822; margin-bottom:22px; }}
.pb-logo {{ width:40px; height:40px; border-radius:12px; background:{LIME}; display:flex; align-items:center; justify-content:center; font-family:'Anton', Impact, sans-serif !important; color:{INK}; font-size:24px; }}
.pb-title {{ font-family:'Anton', Impact, sans-serif !important; font-size:40px !important; line-height:1 !important; color:{CREAM}; text-transform:uppercase; letter-spacing:0.5px; }}
.pb-title span {{ color:{ORANGE}; }}
.pb-tag {{ font-size:16px !important; color:{MUTED}; margin-left:auto; text-align:right; }}
.pb-tag b {{ color:{LIME}; font-weight:600; }}
.pb-sec {{ margin:18px 0 14px 0; }}
.pb-stage {{ color:{OCHRE}; font-size:12px !important; letter-spacing:3px; font-weight:800; text-transform:uppercase; }}
.pb-h {{ font-family:'Anton', Impact, sans-serif !important; font-size:34px !important; line-height:1.1 !important; color:{CREAM}; text-transform:uppercase; margin-top:4px; }}
.pb-card {{ background:{CARD}; border-radius:18px; padding:18px 20px; min-height:132px; box-sizing:border-box; margin-bottom:12px; border-left:5px solid {LIME}; }}
.pb-card.orange {{ border-left-color:{ORANGE}; }} .pb-card.red {{ border-left-color:{RED}; }} .pb-card.ochre {{ border-left-color:{OCHRE}; }} .pb-card.green {{ border-left-color:{GREEN}; }}
.pb-k {{ color:{MUTED}; font-size:12px !important; letter-spacing:2px; text-transform:uppercase; font-weight:800; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pb-num {{ font-family:'Anton', Impact, sans-serif !important; font-size:44px !important; line-height:1.15 !important; color:{CREAM}; margin-top:6px; }}
.pb-num.lime {{ color:{LIME}; }} .pb-num.orange {{ color:{ORANGE}; }} .pb-num.red {{ color:{RED}; }}
.pb-sub {{ color:{MUTED}; font-size:14px !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pb-verdict {{ border-radius:18px; padding:20px 24px; margin-bottom:12px; color:{INK}; display:flex; align-items:center; gap:20px; min-height:132px; box-sizing:border-box; }}
.pb-verdict .big {{ font-family:'Anton', Impact, sans-serif !important; font-size:64px !important; line-height:1; }}
.pb-verdict .txt {{ font-weight:800; font-size:20px !important; line-height:1.25; }}
.pb-verdict.yes {{ background:{LIME}; }} .pb-verdict.maybe {{ background:{OCHRE}; }} .pb-verdict.no {{ background:{RED}; color:#FFF7F5; }}
.pb-verdict .tag {{ font-size:12px !important; letter-spacing:3px; font-weight:800; text-transform:uppercase; opacity:0.8; }}
.pb-reason {{ display:flex; justify-content:space-between; gap:12px; background:{CARD}; border-radius:999px; padding:12px 20px; margin:8px 0; color:{CREAM}; font-size:16px !important; }}
.pb-reason b {{ color:{LIME}; font-weight:600; white-space:nowrap; }} .pb-reason.down b {{ color:{ORANGE}; }}
.pb-note {{ color:{MUTED}; font-size:13px !important; margin-top:14px; line-height:1.5; }}
.stTabs [data-baseweb="tab-list"] {{ gap:8px; border-bottom:none !important; background:{CARD}; padding:6px; border-radius:999px; width:fit-content; }}
.stTabs button[role="tab"] {{ border-radius:999px !important; padding:8px 18px !important; height:auto !important; background:transparent; border:none !important; outline:none !important; box-shadow:none !important; }}
.stTabs button[role="tab"] p {{ font-size:15px !important; font-weight:600; color:{MUTED}; }}
.stTabs button[role="tab"][aria-selected="true"] {{ background:{LIME} !important; }}
.stTabs button[role="tab"][aria-selected="true"] p {{ color:{INK} !important; font-weight:800; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display:none !important; }}
</style>
""")


def card(k, num, sub="", tone="", num_tone=""):
    html(f'<div class="pb-card {tone}"><div class="pb-k">{k}</div><div class="pb-num {num_tone}">{num}</div><div class="pb-sub">{sub}</div></div>')


def verdict(kind, big, tag, line1, line2):
    html(f'<div class="pb-verdict {kind}"><div class="big">{big}</div><div><div class="tag">{tag}</div><div class="txt">{line1}<br>{line2}</div></div></div>')


def section(stage, title):
    html(f'<div class="pb-sec"><div class="pb-stage">{stage}</div><div class="pb-h">{title}</div></div>')


html(f'''<div class="pb-head"><div class="pb-logo">V</div><div class="pb-title">Payback<span>.</span></div>
<div class="pb-tag">The loan pays itself back <b>from the waste it removes.</b><br>World Bank data · 140 economies · SDG 12</div></div>''')

tab1, tab2, tab3 = st.tabs(["Readiness", "Waste-to-repayment", "Who to approach"])


# ---------- Tab 1: readiness ----------
with tab1:
    section("Feature 1 · Machine learning", "Will this person likely manage a loan?")
    model_path = MODELS / "readiness.joblib"
    if not model_path.exists():
        st.info("The readiness model file is missing. Run `python -m src.train` first.")
    else:
        import joblib
        from src.clean import FEATURES
        from src.explain import explain_applicant

        @st.cache_resource
        def load_model():
            return joblib.load(model_path)

        model = load_model()
        EDUC = {"Primary or less": 1, "Secondary": 2, "Tertiary or more": 3}
        INCOME = {"Poorest 20%": 1, "Second 20%": 2, "Middle 20%": 3, "Fourth 20%": 4, "Richest 20%": 5}
        WAGES = {"Yes, paid into an account": 1, "Yes, paid in cash": 2, "Yes, paid another way": 3, "Does not receive wages": 4}
        LABELS = {
            "age": "Age", "educ": "Education", "inc_q": "Income level", "emp_in": "Being in work",
            "account_fin": "Having a bank account", "account_mob": "Having mobile money",
            "saved": "Saving money", "receive_wages": "How they receive wages",
        }

        left, right = st.columns([1.15, 1], gap="large")
        with left:
            c1, c2 = st.columns(2)
            with c1:
                age = st.slider("Age", 15, 99, 34)
                educ = st.selectbox("Education", list(EDUC), index=1)
                inc = st.selectbox("Household income (within their country)", list(INCOME), index=2)
                emp = st.radio("In work or looking for work?", ["Yes", "No"], horizontal=True)
            with c2:
                acc = st.radio("Has a bank or similar account?", ["Yes", "No"], horizontal=True)
                mob = st.radio("Has a mobile money account?", ["Yes", "No"], horizontal=True)
                sav = st.radio("Saved money in the past year?", ["Yes", "No"], horizontal=True)
                wage = st.selectbox("Receives wages?", list(WAGES))

        yes = {"Yes": 1, "No": 0}
        row = {
            # The model was trained with these six stored as decimals (1.0, 0.0); age and account_fin as whole numbers.
            "age": age, "educ": float(EDUC[educ]), "inc_q": float(INCOME[inc]), "emp_in": 1.0 if emp == "Yes" else 2.0,
            "account_fin": yes[acc], "account_mob": float(yes[mob]), "saved": float(yes[sav]), "receive_wages": float(WAGES[wage]),
        }
        x = pd.DataFrame([row])[FEATURES]
        score = float(model.predict_proba(x)[0, 1])

        ratio = score / GLOBAL_AVG
        with right:
            if ratio >= 2:
                verdict("yes", f"{score:.0%}", "Ready", "Strong candidate for a solar equipment loan.", "Next: run the waste-to-repayment check.")
            elif ratio >= 1:
                verdict("maybe", f"{score:.0%}", "Maybe", "Above the global average, but not strong.", "Decide with the waste-to-repayment check.")
            else:
                verdict("no", f"{score:.0%}", "Not ready yet", "Below the global average. Don’t lead with a loan.", "Start with savings or mobile money first.")
            a, b = st.columns(2)
            with a:
                card("Readiness score", f"{score:.0%}", "chance of borrowing formally", num_tone="lime" if ratio >= 2 else ("" if ratio >= 1 else "red"), tone="" if ratio >= 2 else ("ochre" if ratio >= 1 else "red"))
            with b:
                card("Vs global average", f"{ratio:.1f}×", "ready at 2× or more (19%+)", tone="ochre")
            html('<div class="pb-k" style="margin-top:8px;">Why this score</div>')
            for r in explain_applicant(model, x):
                up = r["direction"] == "increases"
                html(f'<div class="pb-reason {"" if up else "down"}"><span>{LABELS.get(r["feature"], r["feature"])}</span><b>{"↑ raises the score" if up else "↓ lowers the score"}</b></div>')
        html('<div class="pb-note">Trained on the World Bank Global Findex 2025 survey and tested on 20 countries the model never saw (ROC-AUC 0.73). '
             "Gender and location are never model inputs. Bands: Ready at 2× the global average (19%+), Maybe at 1–2× (9.5–19%), Not ready below 9.5%; a loan provider can set its own. It estimates the likelihood of borrowing from a formal loan provider, not creditworthiness: "
             "a decision aid, not a credit score.</div>")


# ---------- Tab 2: waste-to-repayment ----------
@st.cache_data
def load_presets():
    df = pd.read_csv(DATA_EXTERNAL / "prices.csv")
    df = df[df["replaces"].notna() & df["instalment_period"].isin(DAYS_PER_PERIOD.keys())].copy()
    need = df["instalment"].isna() & df["price_total"].notna() & df["term_payments"].notna()
    df.loc[need, "instalment"] = (df.loc[need, "price_total"] - df.loc[need, "deposit"].fillna(0)) / df.loc[need, "term_payments"]
    return df.dropna(subset=["instalment"]).reset_index(drop=True)


# Daily fuel, daily spoilage, petrol price per litre, input step. NGN is Amaka's sourced case
# (petrol price from data/external/prices.csv); USD and KES are rough examples for the presets.
EXAMPLE_WASTE = {
    "NGN": (3000.0, 500.0, 1367.0, 100.0),
    "USD": (2.0, 0.35, 0.95, 0.5),
    "KES": (150.0, 0.0, 180.0, 10.0),
}


with tab2:
    section("Feature 2 · Repayment check", "Can the money they waste pay for solar-powered equipment?")
    presets = load_presets()
    labels = ["Enter my own numbers"] + [
        f"{r.item.replace('_', ' ')} ({r.country}): {r.currency} {r.instalment:,.2f} {r.instalment_period}"
        for r in presets.itertuples()
    ]

    left, right = st.columns([1, 1.15], gap="large")
    with left:
        choice = st.selectbox("Start from a real market example", labels)
        if choice == labels[0]:
            currency, inst, period, term = "NGN", 12000.0, "monthly", 24
        else:
            row = presets.iloc[labels.index(choice) - 1]
            currency, inst, period = row["currency"], float(row["instalment"]), row["instalment_period"]
            term = int(row["term_payments"]) if pd.notna(row["term_payments"]) else 365
            st.caption(f"Source: {row['source']}  \nNote: {row['note']}")
        # Starting values in each preset's own currency, so a dollar or shilling preset is not read
        # with Amaka's naira amounts. NGN = Amaka's case; USD and KES = example values to replace.
        d_fuel, d_spoil, d_litre, d_step = EXAMPLE_WASTE.get(currency, EXAMPLE_WASTE["NGN"])
        if currency != "NGN":
            st.caption(f"Fuel and spoilage below are example values in {currency}. Replace them with the applicant’s own numbers.")
        a, b = st.columns(2)
        with a:
            fuel = st.number_input(f"Fuel spend per day ({currency})", min_value=0.0, value=d_fuel, step=d_step, key=f"fuel_{choice}")
            inst = st.number_input(f"Loan instalment ({currency})", min_value=0.01, value=inst, step=50.0, key=f"inst_{choice}")
            term = st.number_input("Number of payments", min_value=1, value=term, step=1, key=f"term_{choice}")
        with b:
            spoil = st.number_input(f"Stock spoiled per day ({currency})", min_value=0.0, value=d_spoil, step=d_step, key=f"spoil_{choice}")
            period = st.selectbox("Paid every", list(DAYS_PER_PERIOD.keys()), index=list(DAYS_PER_PERIOD.keys()).index(period), key=f"period_{choice}")
            litre_price = st.number_input(f"Fuel price per litre ({currency})", min_value=0.0, value=d_litre, step=d_step / 10, key=f"litre_{choice}")

    res = waste_to_repayment(fuel, spoil, inst, period, int(term), litre_price or None)

    with right:
        cov = res["coverage"]
        if cov >= 1.5:
            verdict("yes", f"{cov}×", "Yes, the waste covers it", "The waste covers this loan with room to spare.", "Check the spending figures, then decide.")
        elif cov >= 1:
            verdict("maybe", f"{cov}×", "Tight", "The waste just covers this loan.", "Consider a longer term or a smaller unit.")
        else:
            verdict("no", f"{cov}×", "No, the waste doesn’t cover it", "The waste does not cover the repayments.", "Try a smaller unit or a longer term.")
        a, b = st.columns(2)
        with a:
            card("Daily waste", f"{currency} {res['daily_waste']:,.0f}", "fuel + spoiled stock", tone="orange")
        with b:
            card("Daily loan cost", f"{currency} {res['daily_instalment']:,.0f}", f"{period} instalment, per day")
        a, b = st.columns(2)
        left_over = res["daily_left_over"]
        with a:
            card("Left over per day" if left_over >= 0 else "Short by per day", f"{currency} {abs(left_over):,.0f}",
                 f"across the loan: {currency} {abs(res['total_left_over']):,.0f}", tone="" if left_over >= 0 else "red",
                 num_tone="lime" if left_over >= 0 else "red")
        with b:
            if res["litres_saved_total"]:
                card("Fuel not burned", f"{res['litres_saved_total']:,} L",
                     f"≈ {res['litres_saved_total'] * 2.35 / 1000:.1f} t CO₂ avoided (SDG 12)", tone="green")
            else:
                card("Loan length", f"{res['loan_days']:,} days", "add a fuel price for fuel saved", tone="green")

    html('<div class="pb-note">Rule-based calculation from the applicant\'s own numbers and published market prices (data/external/prices.csv). Bands: Yes at 1.5× or more, Tight at 1–1.5×, No below 1×. '
         "CO₂ uses 2.35 kg per litre of petrol (US EPA). A decision aid, not a credit score.</div>")


# ---------- Tab 3: who to approach first ----------
def group_label(r):
    # Some survey groups have no rural/urban or work status recorded: say so instead of guessing.
    sex = "women" if r["female"] == 1 else "men"
    place = {1: "Rural ", 2: "Urban "}.get(r["urbanicity"], "")
    work = {1: "in work", 2: "not in work"}.get(r["emp_in"], "work status not recorded")
    age = str(r["age_band"]).replace("-", "–")
    who = f"{place}{sex}" if place else sex.capitalize()
    return f"{who}, aged {age}, {work}"


def band(score):
    ratio = score / GLOBAL_AVG
    if ratio >= 2:
        return "Ready", LIME
    if ratio >= 1:
        return "Maybe", OCHRE
    return "Not ready", RED


def group_row(rank, label, score, top_score):
    tag, col = band(score)
    width = max(4, int(score / top_score * 100))
    return (f'<div class="pb-row"><div class="pb-rank">{rank}</div><div class="pb-rowmain">'
            f'<div class="pb-rowtop"><span>{label}</span><span class="pb-pct" style="color:{col};">{score:.1%}</span></div>'
            f'<div class="pb-track"><div class="pb-fill" style="width:{width}%; background:{col};"></div></div></div>'
            f'<div class="pb-pill" style="background:{col};">{tag}</div></div>')


ROW_CSS = f"""<style>
.pb-row {{ display:flex; align-items:center; gap:16px; background:{CARD}; border-radius:16px; padding:14px 18px; margin:8px 0; }}
.pb-rank {{ font-family:'Anton', Impact, sans-serif !important; font-size:26px !important; color:{MUTED}; width:28px; text-align:center; }}
.pb-rowmain {{ flex:1; }}
.pb-rowtop {{ display:flex; justify-content:space-between; gap:12px; color:{CREAM}; font-size:16px !important; font-weight:600; }}
.pb-pct {{ font-family:'Anton', Impact, sans-serif !important; font-size:22px !important; font-weight:400; }}
.pb-track {{ height:8px; background:#3a322b; border-radius:999px; margin-top:8px; overflow:hidden; }}
.pb-fill {{ height:8px; border-radius:999px; }}
.pb-pill {{ color:{INK}; border-radius:999px; padding:5px 12px; font-size:12px !important; font-weight:800; letter-spacing:1px; text-transform:uppercase; white-space:nowrap; }}
.pb-lead {{ color:{CREAM}; font-size:20px !important; line-height:1.4; margin:4px 0 10px 0; }}
.pb-lead b {{ color:{LIME}; }}
</style>"""


with tab3:
    section("Feature 3 · Targeting", "In my country, who do I approach first?")
    path = DATA_CLEAN / "group_scores.csv"
    if not path.exists():
        st.info("Group scores are missing. Run `python -m src.train` first.")
    else:
        html(ROW_CSS)
        groups = pd.read_csv(path)
        countries = sorted(groups["economy"].unique())
        left, right = st.columns([1, 1.7], gap="large")
        with left:
            country = st.selectbox("Country you lend in", countries, index=countries.index("Nigeria") if "Nigeria" in countries else 0)
            g = groups[groups["economy"] == country].copy()
            g["group"] = g.apply(group_label, axis=1)
            g = g.sort_values("readiness", ascending=False)
            ctx_path = DATA_CLEAN / "country_context.csv"
            if ctx_path.exists():
                ctx = pd.read_csv(ctx_path)
                c = ctx[ctx["economycode"] == g["economycode"].iloc[0]]
                if not c.empty:
                    c = c.iloc[0]
                    # Show only the figures this country actually has; never print "nan" or "n/a".
                    if pd.notna(c.get("fossil_footprint_pc")):
                        card("Fossil fuels per person", f'{c["fossil_footprint_pc"]:.1f} t', "per year · UN SDG 12.2.1", tone="orange")
                    elif pd.notna(c.get("energy_intensity")):
                        card("Energy intensity", f'{c["energy_intensity"]:.2f} MJ', "energy used per $1 of GDP · World Bank", tone="orange")
                    if pd.notna(c.get("renewable_share")):
                        card("Renewable energy share", f'{c["renewable_share"]:.0f}%', "of energy used · World Bank", tone="green")
                    if all(pd.isna(c.get(k)) for k in ["fossil_footprint_pc", "energy_intensity", "renewable_share"]):
                        st.caption("No World Bank energy figures for this country.")
        with right:
            best, worst = g.iloc[0], g.iloc[-1]
            html(f'<div class="pb-lead">In {country}, start with <b>{best["group"].lower()}</b>: '
                 f'{best["readiness"]:.1%}, or {best["readiness"] / GLOBAL_AVG:.1f}× the global average.</div>')
            top_score = float(best["readiness"])
            rows = "".join(group_row(i + 1, r["group"], float(r["readiness"]), top_score) for i, (_, r) in enumerate(g.head(5).iterrows()))
            html(f'<div class="pb-k">{"Top 5 groups" if len(g) > 5 else "All " + str(len(g)) + " groups"} to approach</div>{rows}')
            if len(g) > 5:  # only show the least ready group when it is not already in the top 5
                html(f'<div class="pb-k" style="margin-top:14px;">Least ready group</div>{group_row(len(g), worst["group"], float(worst["readiness"]), top_score)}')
            html('<div class="pb-note">Each row is a group of people in this country. The % is the model’s average readiness for that group: '
                 "the chance someone like them borrows from a formal loan provider. Ready = 2× the global average (19%+), Maybe = 1–2×, "
                 "Not ready = below 9.5%. Groups with fewer than 30 survey respondents are left out. Gender and location group the results; "
                 "they are never model inputs.</div>")
