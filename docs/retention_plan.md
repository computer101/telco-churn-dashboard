# Retention plan: where to spend the budget first

**Recommendation:** offer annual contracts to first-year month-to-month customers, and free support and security to longer-standing month-to-month fibre customers. Run both as trials before a full launch. Leave the electronic-check action until last.

These two groups hold 1,609 of the 5,174 current customers and pay $105,094 a month. In the data, about half of each group has already churned (51% and 44%), against 26.5% overall.

| | 1. Annual contract | 2. Support and security | 3. Automatic payment |
|---|---|---|---|
| **Who** | Month-to-month, first 12 months | Month-to-month fibre, over 12 months, missing tech support or online security | Pays by electronic check, not in groups 1 or 2 |
| **Current customers** | 970 | 639 | 627 |
| **They pay each month** | $47,785 | $57,309 | $44,899 |
| **Group churn rate** | 51.4% | 44.2% | 17.7% |
| **Offer** | One month free for moving to a one-year contract | The missing services free for 6 months | $10 one-off credit for switching |
| **Priority** | First | First | Last |

Each customer is in one group only, so the groups can be added together.

## What each action could bring

Monthly charges kept, one-off cost and payback time, for three possible save rates (from `scripts/04_retention_numbers.py`):

| Save rate | 1. Annual contract | 2. Support and security | 3. Automatic payment |
|---|---|---|---|
| **5%** | $1,227 a month, cost $8,201, 6.7 months | $1,266 a month, cost $5,862, 4.6 months | $398 a month, cost $1,603, 4.0 months |
| **10%** | $2,454 a month, cost $9,428, 3.8 months | $2,533 a month, cost $6,545, 2.6 months | $795 a month, cost $1,659, 2.1 months |
| **15%** | $3,681 a month, cost $10,655, 2.9 months | $3,799 a month, cost $7,229, 1.9 months | $1,193 a month, cost $1,714, 1.4 months |

**Most of the cost goes to people who would have stayed anyway.** At a 10% save rate, action 1 keeps about 50 customers but also gives a free month to about 142 who were not leaving. If half of those customers took the offer instead of 30%, payback would rise from 3.8 to 5.7 months for action 1, and from 2.6 to 3.9 months for action 2.

## Why these actions

1. **Annual contract.** With the model's other factors held constant, one-year customers have about half the odds of churning (0.51) of month-to-month customers. Start with the 273 current fibre customers in this group: 70% of first-year month-to-month fibre customers churned.
2. **Support and security.** Among month-to-month fibre customers past their first year, 48% churned with neither service, 36% with one and 19% with both (only 67 customers had both).
3. **Automatic payment.** Electronic check goes with 1.5 times the odds of churning compared with bank transfer. But outside groups 1 and 2, these customers churn less than average, so there is little to save. The offer is cheap, but the payment method may be a sign of something else rather than a reason to leave.

These are patterns, not proof of cause. People who choose a one-year contract may already be more loyal, so moving someone to one may not cut their risk by half.

## Test before launch

Give the offer to a random half of each group, leave the other half alone, and compare churn after a period agreed in advance.

**The groups are too small for a quick answer.** With half in each arm, a trial could reliably detect only a save rate of about 17% or more for action 1, 24% for action 2 and 43% for action 3. Detecting 10% for action 1 needs about 1,480 customers in each arm. These sizes use the usual standards of 80% power and 5% significance. So keep the trial open to new customers as they join, and don't read a small trial with no clear result as proof that the offer failed.

**Launch fully only if** the offer group churns clearly less than the other half, and the payback time suits the budget owner.

## Assumptions

| Assumption | Value | Where it comes from |
|---|---|---|
| Customers who would leave without an offer | The group's churn rate | The data, but current customers may be less likely to leave than those who already did |
| Save rate: share of those customers the offer keeps | 5%, 10% or 15% | **Not from the data.** The trial should replace it |
| Customers who would stay anyway but take the offer | 30% | **Not from the data** |
| Price of tech support or online security | About $5 a month each | Worked out from the monthly charges in the data |
| Credit for switching payment method | $10 | **Our choice** |

- **Customers kept** = current customers x churn rate x save rate
- **Charges kept each month** = customers kept x the group's average monthly charge
- **Cost** = (customers kept + 30% of those who would stay) x cost of the offer per customer
- **Payback** = cost / charges kept each month

**What is left out:** the data has no profit margins or staff costs, so these are charges, not profit, and real payback is likely to be longer. The period in which churn happened is also unclear in the source, so there is no yearly figure. The company is fictional.
