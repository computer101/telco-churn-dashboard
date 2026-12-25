# Telco churn: who is leaving, and who to save first

A telecom company loses about a quarter of its customers. This project finds which customers leave, how much they were paying, and where a retention team should spend its budget first.

**[Open the interactive dashboard on Tableau Public](https://public.tableau.com/views/TelcoChurnDashboard_/Churnoverview)**

## Key findings

- **26.5% of customers churned** (1,869 of 7,043). They were paying $139,131 a month, 30.5% of all monthly charges.
- **Month-to-month fibre customers are the place to start.** 54.6% of this group churned, and the 966 who remain pay $84,699 a month.
- **The first year is the riskiest.** 47.4% of customers in their first 12 months churned, compared with 9.5% after four years.

![Churn overview dashboard](outputs/screenshots/page1_overview.png)

![Who to save dashboard](outputs/screenshots/page2_who_to_save.png)

## What goes with churn

Results from a logistic regression, with the model's other factors held constant. An odds ratio above 1 goes with higher churn, and below 1 with lower churn.

| Factor | Compared with | Odds ratio | 95% range |
|---|---|---|---|
| Fibre internet | DSL | 2.58 | 2.16 to 3.11 |
| Electronic check | Bank transfer | 1.50 | 1.24 to 1.85 |
| Each extra year as a customer | One year less | 0.66 | 0.62 to 0.70 |
| One-year contract | Month-to-month | 0.51 | 0.40 to 0.65 |
| Two-year contract | Month-to-month | 0.27 | 0.18 to 0.37 |

All 17 factors are in [model_drivers.csv](outputs/model_drivers.csv).

**How well the model works,** on 1,409 customers it had not seen:
- It ranks a random churner above a random stayer about 84% of the time (AUC 0.839).
- It catches 74% of churners, and 53% of the customers it flags did churn. The cut-off was chosen on training data to catch about 75%.
- With the same 421 contacts, it finds 243 churners. Simply picking month-to-month fibre customers finds 222, so the gain is real but modest.

## Recommendations

1. **Offer annual contracts to first-year month-to-month customers** (970 current customers paying $47,785 a month).
2. **Offer free tech support and online security to longer-standing month-to-month fibre customers who lack them** (639 current customers paying $57,309 a month).
3. **Leave the switch to automatic payment until last.** The remaining electronic-check customers churn less than average (17.7%).

If the first two offers each kept 10% of would-be leavers, they would pay back in about 3.8 and 2.6 months. That 10% is an assumption, so both should start as trials. The [retention plan](docs/retention_plan.md) has the full range, costs and trial design.

## Caveats

- The data is an IBM sample about a fictional company.
- These are patterns, not causes. Only a trial can show whether an offer keeps customers.
- The source is unclear about whether churn covers a month or a quarter, so no yearly loss is given.
- Amounts are customer charges, not profit.
- Customer groups overlap, so their amounts should not be added together. The three groups in the retention plan are the exception.

Data problems, decisions, definitions and checks are in the [data notes](docs/data_notes.md).

## Run it yourself

Tested with Python 3.13 on macOS.

```bash
git clone https://github.com/computer101/telco-churn-dashboard.git
cd telco-churn-dashboard
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Download the data from IBM's public repository
mkdir -p data/raw
curl -fL -o data/raw/Telco-Customer-Churn.csv https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv

python scripts/01_clean.py
python scripts/02_segment_churn.py
python scripts/03_churn_model.py
python scripts/04_retention_numbers.py
```

| Script | What it does |
|---|---|
| [01_clean.py](scripts/01_clean.py) | Checks the raw data and adds five columns, leaving the originals unchanged |
| [02_segment_churn.py](scripts/02_segment_churn.py) | Measures churn and monthly charges for 28 customer groups |
| [03_churn_model.py](scripts/03_churn_model.py) | Trains and tests the churn model |
| [04_retention_numbers.py](scripts/04_retention_numbers.py) | Works out the savings, cost and payback in the retention plan |

**Tools:** Python, pandas, scikit-learn, Tableau Public
