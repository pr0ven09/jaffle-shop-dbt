# Daily revenue at Jaffle Shop

Jaffle Shop is a fictional online store. Its Finance team tracks revenue by the day an order was placed. If a customer orders on Friday and pays on Saturday, the payment counts toward Friday’s sales. If they return the order a week later, Friday’s total changes again.

I built this pipeline to keep those daily totals up to date. Python loads each batch into DuckDB. The dbt models update the affected orders and payments, then rebuild the report so earlier days reflect any corrections.

## How the pipeline handles late updates

In the first batch, order **439** was already marked `completed`. In the second, an older `shipped` event arrived for the same order. Had I used arrival time, the order would have gone backwards.

I kept the raw events so dbt can check the history of each ID in the incoming batch. The incremental models keep the event with the highest PostgreSQL log sequence number (LSN), including deletes. That prevents a late update from restoring a deleted record, provided the source preserves LSNs on replay.

Customers arrive in a daily export. A dbt snapshot keeps their history, while Finance sees only the ID and current test flag. An incomplete export can make a missing customer look deleted.

The report sums successful payments and counts distinct orders by UTC order date and payment method. It excludes deleted records, returned orders and test accounts. I kept three orders with no matching customer and flagged them for review.

## What happened on April 13?

For April 10–16, 2018, my report showed 93,556 USD against Finance’s 95,315 USD. I traced the entire **$1,759 shortfall** to four payment methods on April 13. The other 27 rows matched.

| Payment method | dbt orders | Finance orders | dbt (USD) | Finance (USD) | Gap (USD) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bank transfer | 42 | 52 | 1,461 | 1,592 | 131 |
| Coupon | 48 | 57 | 805 | 944 | 139 |
| Credit card | 240 | 279 | 7,862 | 9,086 | 1,224 |
| Gift card | 30 | 40 | 1,059 | 1,324 | 265 |
| **April 13 total** | | | **11,187** | **12,946** | **1,759** |

Between 09:59:15 and 14:00:15 UTC, the store recorded 214 order events but no payment events. To allow for late payments, I checked each order against the full payment history. All 66 orders with no matching payment fell within that gap.

Seven were returned. I’d check the other 59 against the application’s payment ledger next. A gap in the payment feed is the most likely explanation, but daily totals alone can’t tell us which transactions were missed.

## Run it locally

Run these commands from the project folder in PowerShell with Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --batch 1
.\.venv\Scripts\python.exe run.py --batch 2
.\.venv\Scripts\python.exe verify.py
```

The last command compares the incremental results with a full refresh on a copy of the database. All five models matched.

The build logs and comparisons are in `evidence/`. The pipeline diagram and SQL are in `docs/index.html`.
