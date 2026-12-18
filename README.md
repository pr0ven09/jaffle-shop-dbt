# Jaffle Shop | Daily revenue pipeline

This dbt project reconstructs current orders and payments, tracks customer history and reconciles daily revenue with Finance’s application extract. Python loads two sequential deliveries into DuckDB.

[Pipeline design and reconciliation](docs/index.html) · [Batch 1 output](evidence/batch_1.txt) · [Batch 2 output](evidence/batch_2.txt)

Open the HTML document locally for the data assessment, model lineage and searchable source.

## Project structure

- **Raw.** [load.py](load.py) appends order and payment events for replay. It archives each full customer export before the next replaces it. The [initial dataset](NOTICE.md) comes from [Storio’s Jaffle Shop seeds](https://github.com/albumprinter/Storio-DataEngineer-TechAssignment/tree/main/seeds).
- **State and history.** [Incremental models](models/state/) retain delete markers so late events cannot restore deleted records. The [customer snapshot](snapshots/customer_history.sql) tracks observed changes by `updated_at`. Finance receives only ID and current test flag. [Support](models/privacy/customers_masked.sql) receives masked contact fields.
- **Reporting.** The [mart](models/reporting/daily_revenue.sql) rebuilds to restate earlier dates after corrections. It counts distinct orders and sums successful payments in USD by UTC order date and method. It excludes deleted records, returned orders and current test accounts. Three orders without a match on `orders.user_id = customers.id` remain eligible.

## Incremental strategy and failure modes

The [CDC macro](macros/current.sql) reranks retained events for incoming IDs by descending source LSN. Per-key `delete+insert` handles late arrivals. New CDC fields such as `gateway` land as text and propagate through `append_new_columns` to internal state only.

Conflicting replays or incomparable LSNs can select the wrong state. An incomplete customer export can close valid versions. Changes between exports may go unobserved.

## Run and verify

Python 3.12, PowerShell, repository root. On POSIX use `.venv/bin/python`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --batch 1
.\.venv\Scripts\python.exe run.py --batch 2
.\.venv\Scripts\python.exe verify.py
```

Without `--batch`, [run.py](run.py) processes consecutive pending deliveries. It skips unchanged batches, rejects changed checksums and promotes successful builds atomically. Logs go to `runs/`.

[Verification](verify.py) preserves the snapshot on an isolated copy. Bidirectional `EXCEPT ALL` found [zero differences](evidence/parity.txt) across both state tables, both live views and the mart after a [full refresh](evidence/refresh.txt).

## Finance reconciliation

April 10–16, 2018 · Mart **$93,556** · Finance **$95,315**. Of 31 groups, 27 matched. All [four exceptions](evidence/finance_2.csv) occurred on April 13. Pairs show mart / Finance.

| Method | Orders | USD | Shortfall |
| --- | ---: | ---: | ---: |
| Bank transfer | 42 / 52 | 1,461 / 1,592 | $131 |
| Coupon | 48 / 57 | 805 / 944 | $139 |
| Credit card | 240 / 279 | 7,862 / 9,086 | $1,224 |
| Gift card | 30 / 40 | 1,059 / 1,324 | $265 |
| **Total USD** | | **11,187 / 12,946** | **$1,759** |

A payment CDC gap is the likely cause. Between 09:59:15 and 14:00:15 UTC, the feed contains 214 order events and no intervening payment events. [All 66 live orders without raw payments](analysis/reconciliation.sql) originated in that interval. Seven were returned. The aggregate extract cannot establish the missing amount per order.

## Next steps

Reconcile the remaining 59 completed orders against the payment ledger and replay confirmed gaps. Require Finance approval for unresolved exceptions before publication. Restrict access to raw exports and snapshot history.
