"""Predict which customers churn, and show which factors go with higher or lower churn.

Input : data/processed/telco_clean.csv   (made by scripts/01_clean.py)
Output: outputs/model_drivers.csv        (one row per factor, with its odds ratio)

The factors show patterns, not causes. Run from anywhere: python scripts/03_churn_model.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
CLEAN_FILE = ROOT / "data" / "processed" / "telco_clean.csv"
OUTPUT_FILE = ROOT / "outputs" / "model_drivers.csv"

SEED = 42                # makes every random step repeatable
TEST_SHARE = 0.20        # customers kept aside for the final exam
TARGET_RECALL = 0.75     # our choice: catch at least 75% of churners
RESAMPLES = 300          # repeats used to measure how certain each odds ratio is

# The default solver stopped a little early and shifted some odds ratios by up to 0.03.
SOLVER = "newton-cholesky"

# MonthlyCharges is left out: it is almost fully decided by the services a customer has,
# so keeping it makes the other factors impossible to read.
NUMBER_FEATURES = ["TenureYears", "OtherAddOnCount"]
OTHER_ADDONS = ["OnlineBackup", "DeviceProtection", "StreamingTV", "StreamingMovies"]

# Each category column and the value that every other value is compared with.
BASELINES = {
    "Contract": "Month-to-month",
    "InternetService": "DSL",
    "PaymentMethod": "Bank transfer (automatic)",
    "PaperlessBilling": "No",
    "TechSupport": "No",
    "OnlineSecurity": "No",
    "MultipleLines": "No",
    "SeniorCitizenLabel": "No",
    "Partner": "No",
    "Dependents": "No",
}
NEEDED_COLUMNS = {"customerID", "ChurnFlag", "MonthlyCharges", "tenure", *OTHER_ADDONS, *BASELINES}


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
    for column, baseline in BASELINES.items():
        require(baseline in set(df[column]), f"{column} has no '{baseline}' to compare with")
    return df


def make_features(df):
    """Build the table the model learns from."""
    features = df[list(BASELINES)].copy()
    # InternetService already says who has no internet, so do not repeat it here.
    for column in ["TechSupport", "OnlineSecurity"]:
        features[column] = features[column].replace("No internet service", "No")
    features["TenureYears"] = df["tenure"] / 12
    features["OtherAddOnCount"] = (df[OTHER_ADDONS] == "Yes").sum(axis=1)
    return features


def build_model():
    """Turn categories into 0/1 columns, then fit a logistic regression."""
    encoder = OneHotEncoder(drop=list(BASELINES.values()), sparse_output=False)
    prepare = ColumnTransformer([("number", "passthrough", NUMBER_FEATURES),
                                 ("category", encoder, list(BASELINES))],
                                verbose_feature_names_out=False)
    return Pipeline([("prepare", prepare), ("classify", LogisticRegression(solver=SOLVER))])


def cross_validated_risk(features, churned):
    """Score each customer with a model that never saw that customer."""
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    return cross_val_predict(build_model(), features, churned, cv=folds, method="predict_proba")[:, 1]


def choose_cutoff(churned, risk, target_recall):
    """Return the highest cut-off that still catches the target share of churners."""
    churner_risk = np.sort(risk[churned == 1])[::-1]
    needed = math.ceil(target_recall * len(churner_risk))
    return churner_risk[needed - 1]


def odds_ratio_table(model, features, churned):
    """Return each factor's odds ratio with a 95% range from refitting on resampled customers."""
    names = model.named_steps["prepare"].get_feature_names_out()
    prepared = model.named_steps["prepare"].transform(features)
    rng = np.random.default_rng(SEED)
    refits = []
    for _ in range(RESAMPLES):
        rows = rng.integers(0, len(prepared), len(prepared))
        refit = LogisticRegression(solver=SOLVER).fit(prepared[rows], churned.to_numpy()[rows])
        refits.append(refit.coef_[0])
    low, high = np.exp(np.percentile(refits, [2.5, 97.5], axis=0))

    table = pd.DataFrame({"factor": names,
                          "odds_ratio": np.exp(model.named_steps["classify"].coef_[0]),
                          "range_low": low, "range_high": high})
    compared = {"TenureYears": "one year less", "OtherAddOnCount": "one add-on fewer"}
    table["compared_with"] = [compared.get(name) or BASELINES[name.split("_")[0]] for name in names]
    table["pattern"] = np.select([low > 1, high < 1], ["Higher churn", "Lower churn"], "Not clear")
    return table.sort_values("odds_ratio", ascending=False, ignore_index=True)


def print_exam(churned, risk, cutoff, simple_rule):
    """Print the results on the customers the model never saw."""
    flagged = risk >= cutoff
    stayed_ok, false_alarm, missed, caught = confusion_matrix(churned, flagged).ravel()
    print(f"\nFinal exam on {len(churned):,} unseen customers ({churned.sum()} churned)")
    print(f"  AUC: {roc_auc_score(churned, risk):.3f}")
    print(f"  Average predicted risk {risk.mean():.1%} | actual churn {churned.mean():.1%}")
    print(f"  Cut-off {cutoff:.3f}: caught {caught}, missed {missed}, "
          f"false alarms {false_alarm}, correctly left alone {stayed_ok}")
    print(f"  Recall {recall_score(churned, flagged):.1%} | precision {precision_score(churned, flagged):.1%}")

    # Fair comparison: contact the same number of customers as the simple rule would.
    contacts = int(simple_rule.sum())
    riskiest = np.argsort(-risk, kind="stable")[:contacts]
    print(f"  If we contact {contacts} customers: model finds {churned.to_numpy()[riskiest].sum()} churners, "
          f"'month-to-month + fibre' rule finds {churned[simple_rule].sum()}")


def main():
    df = load_clean(CLEAN_FILE)
    features, churned = make_features(df), df["ChurnFlag"]
    train_x, test_x, train_y, test_y = train_test_split(
        features, churned, test_size=TEST_SHARE, stratify=churned, random_state=SEED)

    # Choose the cut-off using training customers only, so the exam stays honest.
    train_risk = cross_validated_risk(train_x, train_y)
    cutoff = choose_cutoff(train_y.to_numpy(), train_risk, TARGET_RECALL)
    print(f"Trained on {len(train_x):,} customers | cross-validated AUC {roc_auc_score(train_y, train_risk):.3f}"
          f" | cut-off {cutoff:.3f} for {TARGET_RECALL:.0%} recall")

    model = build_model().fit(train_x, train_y)
    simple_rule = (test_x["Contract"] == "Month-to-month") & (test_x["InternetService"] == "Fiber optic")
    print_exam(test_y, model.predict_proba(test_x)[:, 1], cutoff, simple_rule)

    drivers = odds_ratio_table(model, train_x, train_y)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    drivers.round(3).to_csv(OUTPUT_FILE, index=False)
    print("\nFactors, holding the others constant (odds ratio above 1 = higher churn)")
    print(drivers.round(2).to_string(index=False))

    at_risk = (cross_validated_risk(features, churned) >= cutoff) & (churned == 0)
    print(f"\nCurrent customers at or above the cut-off: {at_risk.sum():,} of {(churned == 0).sum():,}, "
          f"paying ${df.loc[at_risk, 'MonthlyCharges'].sum():,.0f} a month")
    print(f"Saved: {OUTPUT_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    try:
        main()
    except DataError as error:
        sys.exit(f"STOPPED: {error}")
