"""Feature 2: waste-to-repayment check.

Compares what a business already wastes each day (fuel, spoilage)
with the daily cost of a clean-equipment loan.
"""

# How many days each payment period covers
DAYS_PER_PERIOD = {
    "daily": 1,
    "weekly": 7,
    "monthly": 30.4,
}

def to_daily(amount, period):
    """Convert an amount paid per period into an amount per day."""
    if period not in DAYS_PER_PERIOD:
        raise ValueError(f"Unknown period: {period}. Use daily, weekly or monthly.")
    days = DAYS_PER_PERIOD[period]
    return amount / days

def waste_to_repayment(fuel_per_day, spoilage_per_day, instalment, period,
                       term_payments, fuel_price_per_litre=None):
    """Check whether a business's daily waste can pay for a clean-equipment loan."""
    daily_waste = fuel_per_day + spoilage_per_day
    daily_instalment = to_daily(instalment, period)
    if daily_instalment <= 0:
        raise ValueError("Instalment must be more than zero.")

    coverage = daily_waste / daily_instalment
    daily_left_over = daily_waste - daily_instalment
    loan_days = term_payments * DAYS_PER_PERIOD[period]

    if fuel_price_per_litre:
        litres_per_day = fuel_per_day / fuel_price_per_litre
        litres_total = litres_per_day * loan_days
    else:
        litres_per_day = None
        litres_total = None

    return {
        "daily_waste": round(daily_waste, 2),
        "daily_instalment": round(daily_instalment, 2),
        "coverage": round(coverage, 2),
        "covers_loan": coverage >= 1,
        "daily_left_over": round(daily_left_over, 2),
        "loan_days": round(loan_days),
        "total_left_over": round(daily_left_over * loan_days, 2),
        "litres_saved_per_day": round(litres_per_day, 2) if litres_per_day else None,
        "litres_saved_total": round(litres_total) if litres_total else None,
    }

if __name__ == "__main__":
    print(to_daily(12000, "monthly"))  # expect about 394.74

    # Amaka: should cover the loan about 8.87x
    print(waste_to_repayment(3000, 500, 12000, "monthly", 24, fuel_price_per_litre=1367))

    # Daily plan: expect coverage 2.33, covers_loan True
    print(waste_to_repayment(3000, 500, 1500, "daily", 730, fuel_price_per_litre=1367))

    # Small waste: expect coverage 0.13, covers_loan False
    print(waste_to_repayment(200, 0, 1500, "daily", 365))