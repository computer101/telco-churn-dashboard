"""Work out the savings, cost and payback figures used in docs/retention_plan.md.

Input : data/processed/telco_clean.csv     (made by scripts/01_clean.py)
Output: outputs/retention_numbers.csv      (one row per action, take-up and save rate)

The offers, save rates and take-up rates are assumptions, not facts from the data.
Run from anywhere: python scripts/04_retention_numbers.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = ROOT / "data" / "processed" / "telco_clean.csv"
OUTPUT_FILE = ROOT / "outputs" / "retention_numbers.csv"

# Assumptions. A trial should replace the first two.
SAVE_RATES = [0.05, 0.10, 0.15]   # share of would-be leavers that the offer keeps
TAKE_UP_RATES = [0.30, 0.50]      # share of would-be stayers who take the offer anyway
FREE_CONTRACT_MONTHS = 1          # action 1: free months for moving to a one-year contract
FREE_SERVICE_MONTHS = 6           # action 2: months of free support and security
SERVICE_PRICE = 5.0               # monthly price of each service, checked against the data below
PAYMENT_CREDIT = 10.0             # action 3: one-off credit

ACTIONS = ["1. Annual contract", "2. Support and security", "3. Automatic payment"]
NEEDED_COLUMNS = {"customerID", "tenure", "Contract", "InternetService", "PaymentMethod",
                  "TechSupport", "OnlineSecurity", "MonthlyCharges", "ChurnFlag"}


class DataError(Exception):
    """The data is not what this script was written for."""


def require(condition, message):
    """Stop with a clear message unless the condition is true."""
    if not condition:
        raise DataError(message)


def load_clean(path):
    """Read the cleaned data and check the columns this script depends on."""
    require(path.exists(), f"File not found: {path}. Run scripts/01_clean.py first.")
    df = pd.read_csv(path, keep_default_na=False)
    missing = NEEDED_COLUMNS - set(df.columns)
    require(not missing, f"Missing columns: {sorted(missing)}")
    require(df["customerID"].is_unique, "Some customer IDs appear more than once")
    require(set(df["ChurnFlag"]) == {0, 1}, "ChurnFlag must contain both 0 and 1, and nothing else")
    for column in ["tenure", "MonthlyCharges"]:
        require(pd.api.types.is_numeric_dtype(df[column]), f"{column} must be numbers")
    return df


def assign_action(df):
    """Give each customer the first action that fits, so nobody is counted twice."""
    monthly = df["Contract"] == "Month-to-month"
    first_year = monthly & (df["tenure"] <= 12)
    missing_service = (df["TechSupport"] == "No") | (df["OnlineSecurity"] == "No")
    fibre = monthly & (df["InternetService"] == "Fiber optic") & missing_service
    electronic = df["PaymentMethod"] == "Electronic check"
    return pd.Series(np.select([first_year, fibre, electronic], ACTIONS, "No action"), index=df.index)


def check_service_price(df):
    """Check SERVICE_PRICE: compare customers who differ only in one of the two services."""
    plan = ["PhoneService", "MultipleLines", "InternetService", "OnlineBackup",
            "DeviceProtection", "StreamingTV", "StreamingMovies"]
    online = df[df["InternetService"] != "No"]
    for service, other in [("TechSupport", "OnlineSecurity"), ("OnlineSecurity", "TechSupport")]:
        average = online.pivot_table(index=[*plan, other], columns=service, values="MonthlyCharges")
        gap = (average["Yes"] - average["No"]).median()
        require(abs(gap - SERVICE_PRICE) < 0.5,
                f"{service} costs about ${gap:.2f} a month in the data, not ${SERVICE_PRICE:.2f}")


def offer_cost(action, current):
    """Return the cost of the offer for one customer who takes it."""
    if action == ACTIONS[0]:
        return FREE_CONTRACT_MONTHS * current["MonthlyCharges"].mean()
    if action == ACTIONS[1]:
        missing = (current[["TechSupport", "OnlineSecurity"]] == "No").sum(axis=1).mean()
        return FREE_SERVICE_MONTHS * SERVICE_PRICE * missing
    return PAYMENT_CREDIT


def estimate(df):
    """Build one row for every action, take-up rate and save rate."""
    groups = assign_action(df)
    rows = []
    for action in ACTIONS:
        group = df[groups == action]
        current = group[group["ChurnFlag"] == 0]
        require(0 < len(current) < len(group), f"'{action}' needs both current and churned customers")
        churn_rate = group["ChurnFlag"].mean()
        would_leave = len(current) * churn_rate
        would_stay = len(current) - would_leave
        average_charge = current["MonthlyCharges"].mean()
        cost_each = offer_cost(action, current)
        for take_up in TAKE_UP_RATES:
            for save_rate in SAVE_RATES:
                kept = would_leave * save_rate
                kept_charges = kept * average_charge
                cost = (kept + would_stay * take_up) * cost_each
                rows.append({"action": action, "current_customers": len(current),
                             "current_monthly_charges": current["MonthlyCharges"].sum(),
                             "group_churn_rate": churn_rate, "take_up": take_up,
                             "save_rate": save_rate, "customers_kept": kept,
                             "charges_kept_monthly": kept_charges, "one_off_cost": cost,
                             "payback_months": cost / kept_charges})
    return pd.DataFrame(rows)


def main():
    df = load_clean(CLEAN_FILE)
    check_service_price(df)
    table = estimate(df)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    table.round(4).to_csv(OUTPUT_FILE, index=False)
    print("Estimates based on assumptions, not forecasts. Charges, not profit.\n")
    print(table.drop(columns="current_monthly_charges").round(3).to_string(index=False))
    print(f"\nSaved: {OUTPUT_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except DataError as error:
        sys.exit(f"STOPPED: {error}")
