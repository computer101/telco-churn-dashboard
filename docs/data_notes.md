# Data notes

What was checked in the raw data, what was found, what was decided and the proof.

**Source:** [IBM Telco Customer Churn sample](https://github.com/IBM/telco-customer-churn-on-icp4d), file `Telco-Customer-Churn.csv`. The company is fictional.
**Raw file:** 7,043 rows, 21 columns, one row per customer. It is never edited.
**Cleaned file:** `data/processed/telco_clean.csv`, made by `scripts/01_clean.py`. It has the 21 original columns unchanged, plus 5 new ones.

## Problems and decisions

### 1. Blank `TotalCharges`
- **Checked:** whether every value can be read as a number.
- **Found:** 11 of 7,043 values are a single space. All 11 customers have tenure 0, nobody else has tenure 0, and none of them churned.
- **Decided:** put 0 in a new column, `TotalChargesClean`, and leave `TotalCharges` as it was. These customers are in their first month, so a total of 0 billed so far fits.
- **Proof:** `TotalChargesClean` has no missing values, and its sum equals the sum of the original numbers ($16,056,168.70). The script stops if a blank ever appears for a customer with tenure above 0.

### 2. Rows that look the same
- **Checked:** repeated customer IDs, and rows that match on everything except the ID.
- **Found:** no repeated IDs. 22 rows repeat an earlier row on the other 20 columns.
- **Decided:** keep them. The IDs differ, and two customers can have the same plan and details.
- **Proof:** 7,043 rows in and 7,043 rows out, all with unique IDs.

### 3. `SeniorCitizen` uses 0 and 1
- **Checked:** the values in every category column.
- **Found:** `SeniorCitizen` is 0 or 1 (5,901 and 1,142 customers), while similar columns use Yes and No.
- **Decided:** add `SeniorCitizenLabel` with No and Yes for readable charts. The original stays.
- **Proof:** all 7,043 labels match the original value.

### 4. `TotalCharges` is not exactly tenure x `MonthlyCharges`
- **Checked:** the difference for the 7,032 customers with a total.
- **Found:** the median difference is $0 and the largest is $373.25. For 59 customers the gap is more than 20%.
- **Decided:** change nothing. A price or plan change over time could explain it, but the data cannot confirm that.
- **Proof:** not needed, because no value was changed.

### 5. "No internet service" values
- **Checked:** whether the six internet add-on columns agree with `InternetService`, and `MultipleLines` with `PhoneService`.
- **Found:** they agree for every customer. 1,526 customers have no internet and 682 have no phone service.
- **Decided:** keep the values, because "cannot have it" differs from "chose not to have it".
- **Proof:** not needed, because no value was changed.

## Definitions

| Term | Meaning here |
|---|---|
| Churned | `Churn` is Yes. IBM describes this as "left within the last month", but the same page also says "last quarter", so the period is uncertain. |
| Churn rate | Churned customers divided by all customers in the group |
| `ChurnFlag` | 1 if churned, 0 if not |
| Tenure | Whole months the customer has been with the company |
| `TenureBucket` | 0-12 m, 13-24 m, 25-48 m, 49-72 m, with both ends included |
| `AddOnCount` | How many of these six the customer has: online security, online backup, device protection, tech support, streaming TV, streaming movies. Customers with no internet count as 0. |
| Monthly charges of churned customers | The sum of `MonthlyCharges` for churned customers ($139,131). It is not called "revenue lost each month", because the churn period is uncertain. |
| Lift | A group's churn rate divided by the overall rate (26.5%). 1.5 means it churns one and a half times as often as average. |
| High risk | Lift of 1.5 or more. This limit is our choice: no group falls between 1.27 and 1.56. |
| Large amount | The group holds 40% or more of the monthly charges of churned customers. Also our choice: no group falls between 38.4% and 49.5%. |

**Groups overlap.** One customer belongs to a group in every segment, so amounts from different segments must not be added. The six "Act first" groups in `outputs/segment_churn.csv` would add up to 440% of the real total.

## How the result was checked
For `scripts/01_clean.py`, a separate check, written without pandas, rebuilt all five new columns from the raw file and compared every row: 0 of 7,043 differed. The script was also given seven broken inputs (missing file, missing rows, unknown category, text in a number column, a blank for an existing customer, repeated ID, renamed column) and stopped with a clear message each time.

For `scripts/02_segment_churn.py`, all 28 groups were counted again from the raw file without pandas, and none differed. The script also stopped with a clear message on five broken inputs (missing file, missing column, repeated ID, text in a number column, a churn flag of 2).
