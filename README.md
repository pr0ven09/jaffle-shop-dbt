# Daily revenue at Jaffle Shop

## Context

Jaffle Shop is a fictional online store. Finance tracks daily revenue and distinct orders by payment method. On order 1377, the customer used a coupon and paid the balance by card. The order counts once under each method, with revenue split between the two.

The data arrives in two batches. Each contains order and payment changes from PostgreSQL and a full customer export. Finance pulled its own figures directly from the application for April 10–16, 2018.

## My approach

Python loads each batch into DuckDB. The warehouse separates raw events, current records and daily totals so a discrepancy can be traced back to the original transactions.

**Incremental updates.** The raw layer keeps every event. For each order or payment ID in the new batch, dbt selects the change with the highest log sequence number (LSN) across its full history. This keeps order 439 `completed` even though an older `shipped` event arrived in batch 2. Keeping delete markers also prevents stale updates from restoring deleted records. Replays must preserve the original LSNs.

**Customer history.** A dbt snapshot tracks changes between exports. An incomplete export can make a customer appear deleted. Finance sees only the customer ID and current test flag.

**Daily revenue.** The report rebuilds after each batch so late payments and returns can change earlier totals. It sums successful payments by UTC order date and method, excluding deleted records, returned orders and test accounts. Three orders have no matching customer. The report keeps them eligible and a test flags them for review.

## Results

After both batches, `daily_revenue` showed **$93,556** for April 10–16. The incremental build matched a full refresh row for row across all five models checked.

### Reconciliation with Finance

Finance reported **$95,315** for the same week. The reconciliation test compared revenue and order counts by date and payment method.

Of the 31 rows, 27 matched. The other four accounted for the entire **$1,759 shortfall** and all fell on **April 13**.

| April 13 | Orders (dbt) | Orders (Finance) | dbt (USD) | Finance (USD) | Shortfall (USD) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bank transfer | 42 | 52 | 1,461 | 1,592 | 131 |
| Coupon | 48 | 57 | 805 | 944 | 139 |
| Credit card | 240 | 279 | 7,862 | 9,086 | 1,224 |
| Gift card | 30 | 40 | 1,059 | 1,324 | 265 |
| **Total** | | | **11,187** | **12,946** | **1,759** |

### Tracing the shortfall

On April 13, the payment feed went quiet for just over four hours. Between 09:59:15 and 14:00:15 UTC, the order feed recorded 214 events. To allow for late payments, the next check looked for each order ID in the full payment history across both batches. All 66 orders without a payment record were placed during that gap.

Seven were returned. Missing payment events are the most likely cause of the shortfall. The next step is to check the **59 completed orders** against the application’s payment ledger to establish how much of the difference they explain.

## Run locally

From the project folder in PowerShell with Python 3.12, run the batches in order.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --batch 1
.\.venv\Scripts\python.exe run.py --batch 2
.\.venv\Scripts\python.exe verify.py
```

The two build logs and comparison results are in `evidence/`. The pipeline diagram and SQL are in `docs/index.html`.
