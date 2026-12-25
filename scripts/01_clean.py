"""Clean the raw Telco data and add the business columns the dashboard needs.

Input : data/raw/Telco-Customer-Churn.csv   (never changed)
Output: data/processed/telco_clean.csv      (all 21 original columns + 5 new ones)

Run from anywhere: python scripts/01_clean.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "Telco-Customer-Churn.csv"
CLEAN_FILE = ROOT / "data" / "processed" / "telco_clean.csv"

EXPECTED_ROWS = 7_043
MAX_TENURE = 72

YES_NO = {"Yes", "No"}
INTERNET_ADDON = {"Yes", "No", "No internet service"}
ADDON_COLUMNS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                 "TechSupport", "StreamingTV", "StreamingMovies"]

# Every category column and the only values it may contain.
ALLOWED_VALUES = {
    "gender": {"Male", "Female"},
    "SeniorCitizen": {"0", "1"},
    "Partner": YES_NO,
    "Dependents": YES_NO,
    "PhoneService": YES_NO,
    "MultipleLines": {"Yes", "No", "No phone service"},
    "InternetService": {"DSL", "Fiber optic", "No"},
    **{column: INTERNET_ADDON for column in ADDON_COLUMNS},
    "Contract": {"Month-to-month", "One year", "Two year"},
    "PaperlessBilling": YES_NO,
    "PaymentMethod": {"Electronic check", "Mailed check",
                      "Bank transfer (automatic)", "Credit card (automatic)"},
    "Churn": YES_NO,
}
NUMBER_COLUMNS = ["tenure", "MonthlyCharges", "TotalCharges"]
EXPECTED_COLUMNS = {"customerID", *ALLOWED_VALUES, *NUMBER_COLUMNS}


class DataError(Exception):
    """The data is not what this script was written for."""


def require(condition, message):
    """Stop with a clear message unless the condition is true."""
    if not condition:
        raise DataError(message)


def read_as_text(path):
    """Read a CSV with every value kept exactly as written."""
    require(path.exists(), f"File not found: {path}")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def to_number(df, column):
    """Turn a text column into numbers. Blank becomes missing; other text is an error."""
    text = df[column].str.strip()
    numbers = pd.to_numeric(text, errors="coerce")
    unreadable = numbers.isna() & (text != "")
    require(not unreadable.any(),
            f"{column} has values that are not numbers: {text[unreadable].unique()[:5].tolist()}")
    return numbers


def check_raw(df):
    """Check the raw data matches what we saw when we explored it."""
    missing = EXPECTED_COLUMNS - set(df.columns)
    extra = set(df.columns) - EXPECTED_COLUMNS
    require(not missing and not extra,
            f"Columns differ. Missing: {sorted(missing)}. Unexpected: {sorted(extra)}")
    require(len(df) == EXPECTED_ROWS, f"Expected {EXPECTED_ROWS:,} rows, found {len(df):,}")
    require((df["customerID"].str.strip() != "").all(), "Some customer IDs are blank")
    require(df["customerID"].is_unique, "Some customer IDs appear more than once")

    for column, allowed in ALLOWED_VALUES.items():
        unknown = set(df[column]) - allowed
        require(not unknown, f"{column} has unexpected values: {sorted(unknown)}")

    tenure = to_number(df, "tenure")
    require(tenure.between(0, MAX_TENURE).all(), f"tenure must be between 0 and {MAX_TENURE}")
    require((tenure % 1 == 0).all(), "tenure must be whole months")
    require((to_number(df, "MonthlyCharges") > 0).all(), "MonthlyCharges must be above 0")

    total = to_number(df, "TotalCharges")
    require((total.dropna() >= 0).all(), "TotalCharges must not be negative")
    require((total.isna() == (tenure == 0)).all(),
            "TotalCharges should be blank for tenure 0 customers and nobody else")


def add_columns(raw):
    """Return a copy with the new columns added. The original columns are not touched."""
    df = raw.copy()
    tenure = to_number(raw, "tenure")

    # check_raw proved that blanks are only brand-new customers, so 0 billed so far is right.
    df["TotalChargesClean"] = to_number(raw, "TotalCharges").fillna(0)
    df["SeniorCitizenLabel"] = raw["SeniorCitizen"].map({"0": "No", "1": "Yes"})
    df["ChurnFlag"] = (raw["Churn"] == "Yes").astype(int)
    df["TenureBucket"] = pd.cut(tenure, bins=[-1, 12, 24, 48, MAX_TENURE],
                                labels=["0-12 m", "13-24 m", "25-48 m", "49-72 m"]).astype(str)
    df["AddOnCount"] = (raw[ADDON_COLUMNS] == "Yes").sum(axis=1)
    return df


def save_and_verify(df, raw, path):
    """Save the file, then read it back to prove the originals survived unchanged."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    saved = read_as_text(path)
    require(saved[raw.columns].equals(raw), "Original columns changed in the saved file")
    new_columns = saved.columns.difference(raw.columns)
    require(not saved[new_columns].isin(["", "nan"]).any().any(),
            "A new column has missing values")


def main():
    raw = read_as_text(RAW_FILE)
    check_raw(raw)
    clean = add_columns(raw)
    save_and_verify(clean, raw, CLEAN_FILE)

    blanks = (raw["TotalCharges"].str.strip() == "").sum()
    print(f"Rows: {len(clean):,} | columns: {len(raw.columns)} original + "
          f"{len(clean.columns) - len(raw.columns)} new")
    print(f"Blank TotalCharges set to 0 in TotalChargesClean: {blanks} (all tenure 0)")
    print(f"Churned customers: {clean['ChurnFlag'].sum():,} ({clean['ChurnFlag'].mean():.1%})")
    print(f"Saved: {CLEAN_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except DataError as error:
        sys.exit(f"STOPPED: {error}")
