"""Find which customer groups churn most, and how much those churned customers paid.

Input : data/processed/telco_clean.csv   (made by scripts/01_clean.py)
Output: outputs/segment_churn.csv        (one row per customer group)

Run from anywhere: python scripts/02_segment_churn.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = ROOT / "data" / "processed" / "telco_clean.csv"
OUTPUT_FILE = ROOT / "outputs" / "segment_churn.csv"

SEGMENT_COLUMNS = ["Contract", "TenureBucket", "InternetService", "PaymentMethod",
                   "TechSupport", "OnlineSecurity", "PaperlessBilling",
                   "SeniorCitizenLabel", "Partner", "Dependents"]
NEEDED_COLUMNS = {"customerID", "ChurnFlag", "MonthlyCharges", *SEGMENT_COLUMNS}

# Both limits are our choice. Each sits in a wide gap between groups in this data.
HIGH_RISK_LIFT = 1.5        # churns at least 1.5 times as often as the average customer
HIGH_CHARGES_SHARE = 0.40   # holds at least 40% of the monthly charges of churned customers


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
    require(df["ChurnFlag"].isin([0, 1]).all(), "ChurnFlag must be 0 or 1")
    require(df["ChurnFlag"].sum() > 0, "No churned customers, so there is nothing to compare")
    require(pd.api.types.is_numeric_dtype(df["MonthlyCharges"]), "MonthlyCharges must be numbers")
    return df


def summarise_column(df, column):
    """Count customers, churned customers and their monthly charges for each value of a column."""
    churned_charges = df["MonthlyCharges"].where(df["ChurnFlag"] == 1, 0)
    groups = (df.assign(churned_charges=churned_charges)
                .groupby(column)
                .agg(customers=("ChurnFlag", "size"),
                     churned_customers=("ChurnFlag", "sum"),
                     churned_monthly_charges=("churned_charges", "sum"))
                .reset_index(names="value"))
    groups.insert(0, "segment", column)
    return groups


def label_group(row):
    """Say in words why a group matters, so a big group is not mistaken for a risky one."""
    high_risk = row["lift_vs_overall"] >= HIGH_RISK_LIFT
    high_charges = row["share_of_churned_charges"] >= HIGH_CHARGES_SHARE
    if high_risk and high_charges:
        return "Act first: high risk and large amount"
    if high_risk:
        return "High risk, smaller amount"
    if high_charges:
        return "Large amount, but not high risk"
    return "Lower priority"


def build_segments(df):
    """Build one table with every group, its churn rate, its share of the charges and a label."""
    total_charges = df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum()
    table = pd.concat([summarise_column(df, column) for column in SEGMENT_COLUMNS],
                      ignore_index=True)

    # Each column splits the same customers, so its groups must add back up to the totals.
    sums = table.groupby("segment")[["customers", "churned_customers", "churned_monthly_charges"]].sum()
    require((sums["customers"] == len(df)).all(), "Group sizes do not add up to all customers")
    require((sums["churned_customers"] == df["ChurnFlag"].sum()).all(),
            "Churned customers do not add up")
    require(((sums["churned_monthly_charges"] - total_charges).abs() < 0.01).all(),
            "Monthly charges of churned customers do not add up")

    table["share_of_customers"] = table["customers"] / len(df)
    table["churn_rate"] = table["churned_customers"] / table["customers"]
    table["lift_vs_overall"] = table["churn_rate"] / df["ChurnFlag"].mean()
    table["share_of_churned_charges"] = table["churned_monthly_charges"] / total_charges
    table["priority"] = table.apply(label_group, axis=1)
    return table.sort_values("churned_monthly_charges", ascending=False, ignore_index=True)


def main():
    df = load_clean(CLEAN_FILE)
    table = build_segments(df)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    table.round(4).to_csv(OUTPUT_FILE, index=False)

    churned = df[df["ChurnFlag"] == 1]
    print(f"Overall churn rate: {df['ChurnFlag'].mean():.1%} | "
          f"monthly charges of churned customers: ${churned['MonthlyCharges'].sum():,.0f}")
    print("Groups overlap, so amounts from different segments must not be added together.\n")
    shown = ["segment", "value", "customers", "churn_rate", "lift_vs_overall",
             "churned_monthly_charges", "share_of_churned_charges", "priority"]
    print(table[shown].round(3).to_string(index=False))
    print(f"\nSaved: {OUTPUT_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except DataError as error:
        sys.exit(f"STOPPED: {error}")
