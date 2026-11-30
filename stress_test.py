"""Payback stress test: random and extreme inputs across all three tabs, checked against expected results.
Run from the repo root:  python stress_test.py
Every line prints PASS or FAIL. Paste the whole output to Claude if anything fails.
"""
import math
import random
import warnings

import joblib
import pandas as pd

from src.clean import FEATURES
from src.config import DATA_CLEAN, DATA_EXTERNAL, MODELS
from src.explain import explain_applicant
from src.repayment import DAYS_PER_PERIOD, waste_to_repayment

warnings.filterwarnings("ignore")
random.seed(42)
GLOBAL_AVG = 0.0948
fails = 0


def check(name, cond, detail=""):
    global fails
    fails += 0 if cond else 1
    print(f"{'PASS' if cond else 'FAIL'}  {name}  {detail}")


# ---------------- Tab 1: readiness ----------------
print("\n=== TAB 1: readiness, 1,000 random applicants ===")
model = joblib.load(MODELS / "readiness.joblib")


def applicant(age, educ, inc, work, acc, mob, sav, wage):
    # Exactly what the app sends
    return dict(age=age, educ=float(educ), inc_q=float(inc), emp_in=1.0 if work else 2.0,
                account_fin=int(acc), account_mob=float(mob), saved=float(sav), receive_wages=float(wage))


rand = [applicant(random.randint(15, 99), random.randint(1, 3), random.randint(1, 5), random.random() < .5,
                  random.random() < .5, random.random() < .5, random.random() < .5, random.randint(1, 4))
        for _ in range(1000)]
X = pd.DataFrame(rand)[FEATURES]
s = model.predict_proba(X)[:, 1]
check("every score is a valid % (0 to 100)", all(0 <= v <= 1 for v in s) and not any(math.isnan(v) for v in s),
      f"min {s.min():.1%}, max {s.max():.1%}")
check("scores are spread out, not stuck on one value", pd.Series(s).round(3).nunique() > 50, f"{pd.Series(s).round(3).nunique()} different scores")
bands = pd.cut(s / GLOBAL_AVG, [-1, 1, 2, 99], labels=["Not ready", "Maybe", "Ready"]).value_counts()
check("all three verdicts appear", all(bands > 0), bands.to_dict())

acc_yes = s[X["account_fin"] == 1].mean(); acc_no = s[X["account_fin"] == 0].mean()
check("on average, a bank account raises the score", acc_yes > acc_no, f"{acc_yes:.1%} vs {acc_no:.1%}")
sav_yes = s[X["saved"] == 1].mean(); sav_no = s[X["saved"] == 0].mean()
check("on average, saving raises the score", sav_yes > sav_no, f"{sav_yes:.1%} vs {sav_no:.1%}")

for label, a in [("youngest, nothing (age 15, no account, poorest)", applicant(15, 1, 1, False, 0, 0, 0, 4)),
                 ("oldest (age 99)", applicant(99, 2, 3, True, 1, 1, 1, 1)),
                 ("everything yes, richest, tertiary", applicant(40, 3, 5, True, 1, 1, 1, 1))]:
    v = float(model.predict_proba(pd.DataFrame([a])[FEATURES])[0, 1])
    check(f"extreme: {label}", 0 <= v <= 1, f"{v:.1%}")

ok = True
for a in rand[:25]:
    try:
        ok &= len(explain_applicant(model, pd.DataFrame([a])[FEATURES])) > 0
    except Exception as e:  # noqa: BLE001
        ok = False; print("   error:", e)
check("'Why this score' works for 25 random applicants", ok)

# ---------------- Tab 2: waste-to-repayment ----------------
print("\n=== TAB 2: repayment check, 2,000 random cases vs hand calculation ===")
bad = 0
for _ in range(2000):
    fuel, spoil = random.uniform(0, 50000), random.uniform(0, 10000)
    period = random.choice(list(DAYS_PER_PERIOD)); inst = random.uniform(1, 100000); term = random.randint(1, 1000)
    litre = random.choice([0, random.uniform(0.5, 3000)])
    r = waste_to_repayment(fuel, spoil, inst, period, term, litre or None)
    days = DAYS_PER_PERIOD[period]
    exp_cov = (fuel + spoil) / (inst / days)
    exp_left = (fuel + spoil) - inst / days
    if abs(r["coverage"] - round(exp_cov, 2)) > 0.011 or abs(r["daily_left_over"] - exp_left) > 0.02 \
            or r["covers_loan"] != (exp_cov >= 1) or r["loan_days"] != round(term * days):
        bad += 1
check("coverage, left over, verdict and loan length match the hand calculation", bad == 0, f"{bad} mismatches out of 2,000")

cases = [  # (fuel, spoil, instalment, period, payments, litre price, expected coverage, expected verdict)
    (3000, 500, 12000, "monthly", 24, 1367, 8.87, "Yes"),    # Amaka
    (1500, 250, 12000, "monthly", 24, 1367, 4.43, "Yes"),    # half the waste
    (3000, 500, 1500, "daily", 365, 1367, 2.33, "Yes"),      # Koolbuy daily plan
    (0, 0, 12000, "monthly", 24, 1367, 0.0, "No"),            # no waste at all
    (394.74, 0, 12000, "monthly", 24, 0, 1.0, "Tight"),       # waste exactly equals the loan
    (500, 0, 12000, "monthly", 24, 0, 1.27, "Tight"),
    (592, 0, 12000, "monthly", 24, 0, 1.5, "Yes"),            # the 1.5x line
    (200, 0, 12000, "monthly", 24, 1367, 0.51, "No"),
    (3000, 500, 3500, "weekly", 104, 1367, 7.0, "Yes"),
    (5_000_000, 0, 12000, "monthly", 24, 1367, 12666.67, "Yes"),  # absurdly large waste: no crash
]
for fuel, spoil, inst, per, term, lp, exp, verdict in cases:
    r = waste_to_repayment(fuel, spoil, inst, per, term, lp or None)
    cov = r["coverage"]
    got = "Yes" if cov >= 1.5 else ("Tight" if cov >= 1 else "No")
    check(f"{fuel:,} fuel + {spoil:,} spoil vs {inst:,} {per}", abs(cov - exp) < 0.011 and got == verdict, f"{cov}x -> {got} (expected {exp}x {verdict})")

r = waste_to_repayment(3000, 500, 12000, "monthly", 24, 1367)
check("Amaka: N3,105 left a day", abs(r["daily_left_over"] - 3105) < 1, f"N{r['daily_left_over']:,}")
check("Amaka: about 1,600 litres not burned", 1550 <= r["litres_saved_total"] <= 1650, f"{r['litres_saved_total']:,} L")
check("Amaka: about 3.8 t CO2", abs(r["litres_saved_total"] * 2.35 / 1000 - 3.8) < 0.1, f"{r['litres_saved_total'] * 2.35 / 1000:.2f} t")
check("no fuel price: no litres shown, no crash", waste_to_repayment(3000, 500, 12000, "monthly", 24, None)["litres_saved_total"] is None)
try:
    waste_to_repayment(3000, 500, 0, "monthly", 24); check("zero instalment is refused", False)
except ValueError:
    check("zero instalment is refused (the app also blocks it)", True)

print("\n--- Market presets with their starting values (what a judge sees when picking one) ---")
EXAMPLE_WASTE = {"NGN": (3000.0, 500.0, 1367.0), "USD": (2.0, 0.35, 0.95), "KES": (150.0, 0.0, 180.0)}
p = pd.read_csv(DATA_EXTERNAL / "prices.csv")
p = p[p["replaces"].notna() & p["instalment_period"].isin(DAYS_PER_PERIOD.keys())].copy()
need = p["instalment"].isna() & p["price_total"].notna() & p["term_payments"].notna()
p.loc[need, "instalment"] = (p.loc[need, "price_total"] - p.loc[need, "deposit"].fillna(0)) / p.loc[need, "term_payments"]
for row in p.dropna(subset=["instalment"]).itertuples():
    f, sp, lp = EXAMPLE_WASTE.get(row.currency, EXAMPLE_WASTE["NGN"])
    term = int(row.term_payments) if pd.notna(row.term_payments) else 365
    r = waste_to_repayment(f, sp, row.instalment, row.instalment_period, term, lp)
    check(f"preset {row.item} ({row.currency} {row.instalment:,.2f} {row.instalment_period})", 1 <= r["coverage"] <= 20,
          f"{r['coverage']}x  (a sensible number, not thousands)")

# ---------------- Tab 3: who to approach ----------------
print("\n=== TAB 3: every country in the list ===")
g = pd.read_csv(DATA_CLEAN / "group_scores.csv")
ctx = pd.read_csv(DATA_CLEAN / "country_context.csv")


def label(r):
    sex = "women" if r["female"] == 1 else "men"
    place = {1: "Rural ", 2: "Urban "}.get(r["urbanicity"], "")
    work = {1: "in work", 2: "not in work"}.get(r["emp_in"], "work status not recorded")
    return f"{place}{sex}" + f", {r['age_band']}, {work}"


g["label"] = g.apply(label, axis=1)
countries = g["economy"].unique()
check("countries in the dropdown", len(countries) >= 130, f"{len(countries)}")
check("every group has 30+ survey respondents", (g["n_respondents"] >= 30).all(), f"smallest group: {int(g['n_respondents'].min())}")
check("every readiness is a valid %", g["readiness"].between(0, 1).all(), f"{g['readiness'].min():.1%} to {g['readiness'].max():.1%}")
dups = g.groupby("economy")["label"].apply(lambda x: x.duplicated().sum()).sum()
check("no two rows in a country look identical", dups == 0, f"{dups} duplicates")
no_ctx = [c for c in g["economycode"].unique() if c not in set(ctx["economycode"])]
check("every country has a context row", not no_ctx, f"missing: {no_ctx[:5]}")
blank = ctx[ctx["economycode"].isin(g["economycode"]) & ctx[["energy_intensity", "renewable_share"]].isna().all(axis=1)]
check("countries without energy data are known and handled", len(blank) <= 3, f"{len(blank)} show a 'no figures' note instead of cards: {list(blank['economy'])}")
few = g.groupby("economy").size()
print(f"   note: {int((few <= 5).sum())} countries have 5 groups or fewer; the app then shows 'All N groups' and no separate least-ready row.")
for c in random.sample(list(countries), 5):
    gg = g[g["economy"] == c].sort_values("readiness", ascending=False)
    print(f"   sample {c}: top '{gg['label'].iloc[0]}' {gg['readiness'].iloc[0]:.1%}, least ready {gg['readiness'].iloc[-1]:.1%}, {len(gg)} groups")
ng = g[g["economy"] == "Nigeria"].sort_values("readiness", ascending=False)
check("Nigeria matches the deck (20.4% top, 2.7% least)", round(ng["readiness"].iloc[0], 3) == 0.204 and round(ng["readiness"].iloc[-1], 3) == 0.027)

print(f"\n{'ALL PASS' if fails == 0 else str(fails) + ' FAILED: paste this whole output to Claude'}")
