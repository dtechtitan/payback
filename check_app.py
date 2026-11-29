"""Quick health check for the Payback app. Run from the repo root:  python check_app.py
Prints PASS/FAIL for every Tab 1 input, the Tab 2 Amaka example and the Tab 3 Nigeria ranking.
"""
import joblib
import pandas as pd

from src.clean import FEATURES
from src.config import DATA_CLEAN, MODELS
from src.explain import explain_applicant
from src.repayment import waste_to_repayment

ok = True
def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail}")

model = joblib.load(MODELS / "readiness.joblib")

# Same formats the app sends (see app/streamlit_app.py, Tab 1)
base = dict(age=34, educ=2.0, inc_q=3.0, emp_in=1.0, account_fin=1, account_mob=1.0, saved=1.0, receive_wages=1.0)
OPTIONS = {
    "age": [18, 25, 34, 45, 60, 75],
    "educ": [1.0, 2.0, 3.0],
    "inc_q": [1.0, 2.0, 3.0, 4.0, 5.0],
    "emp_in": [1.0, 2.0],
    "account_fin": [1, 0],
    "account_mob": [1.0, 0.0],
    "saved": [1.0, 0.0],
    "receive_wages": [1.0, 2.0, 3.0, 4.0],
}
score = lambda r: float(model.predict_proba(pd.DataFrame([r])[FEATURES])[0, 1])

print("\nTab 1: does every question change the readiness score?")
for f, vals in OPTIONS.items():
    s = [score({**base, f: v}) for v in vals]
    check(f, max(s) - min(s) > 0.001, "  ".join(f"{v}->{x:.1%}" for v, x in zip(vals, s)))

# The same check from a weaker starting point (no bank account), where some inputs may matter more
weak = {**base, "account_fin": 0, "account_mob": 0.0, "saved": 0.0, "receive_wages": 4.0, "inc_q": 1.0}
print("\nTab 1 from a weak applicant (no account, no savings, poorest 20%):")
for f, vals in OPTIONS.items():
    s = [score({**weak, f: v}) for v in vals]
    check(f, max(s) - min(s) > 0.001, "  ".join(f"{v}->{x:.1%}" for v, x in zip(vals, s)))

hi, lo = score(base), score(weak)
check("strong applicant scores higher than weak", hi > lo, f"{hi:.1%} vs {lo:.1%}")
reasons = explain_applicant(model, pd.DataFrame([base])[FEATURES])
check("'Why this score' gives reasons", len(reasons) > 0, f"{len(reasons)} reasons")

print("\nTab 2: Amaka example")
r = waste_to_repayment(3000, 500, 12000, "monthly", 24, fuel_price_per_litre=1367)
check("coverage 8.87x", abs(r["coverage"] - 8.87) < 0.01, f"{r['coverage']:.2f}x")
check("left over about N3,105 a day", abs(r["daily_left_over"] - 3105) < 2, f"N{r['daily_left_over']:,.0f}")
r2 = waste_to_repayment(1500, 250, 12000, "monthly", 24)
check("half-waste stress test about 4.4x", abs(r2["coverage"] - 4.44) < 0.05, f"{r2['coverage']:.2f}x")
r3 = waste_to_repayment(200, 0, 12000, "monthly", 24)
check("too little waste is not covered", r3["coverage"] < 1, f"{r3['coverage']:.2f}x")

print("\nTab 3: Nigeria ranking")
g = pd.read_csv(DATA_CLEAN / "group_scores.csv")
ng = g[g["economy"] == "Nigeria"].sort_values("readiness", ascending=False)
check("top group 20.4%", abs(ng["readiness"].iloc[0] - 0.204) < 0.001, f"{ng['readiness'].iloc[0]:.1%}")
check("least ready 2.7%", abs(ng["readiness"].iloc[-1] - 0.027) < 0.001, f"{ng['readiness'].iloc[-1]:.1%}")
ctx = DATA_CLEAN / "country_context.csv"
check("country_context.csv exists", ctx.exists())

print("\nALL PASS" if ok else "\nSOMETHING FAILED: paste this whole output to Claude")
