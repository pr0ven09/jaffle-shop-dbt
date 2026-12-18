"""Compare the published state with a full rebuild on an isolated copy."""
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import duckdb

from run import DB, ROOT, RUNS, build

TABLES = ("int_orders", "int_payments", "orders", "payments", "daily_revenue")


def verify():
    with TemporaryDirectory(dir=ROOT, prefix=".stage-") as stage:
        candidate = Path(stage) / DB.name
        shutil.copyfile(DB, candidate)
        with duckdb.connect(str(candidate)) as db:
            finance = db.execute("select has_finance from raw.delivery order by batch_id desc limit 1").fetchone()[0]
            for table in TABLES:
                db.execute(f"create table main.saved_{table} as select * from analytics.{table}")

        build(candidate, "refresh", finance, refresh=True)
        failed = False
        with duckdb.connect(str(candidate)) as db, (RUNS / "parity.txt").open("w") as log:
            for table in TABLES:
                a, b = f"main.saved_{table}", f"analytics.{table}"
                delta = db.execute(f"""select count(*) from (
                    (select * from {a} except all select * from {b})
                    union all
                    (select * from {b} except all select * from {a})
                )""").fetchone()[0]
                rows = db.execute(f"select count(*) from {a}").fetchone()[0]
                line = f"{table}: {rows} incremental rows, {delta} differences"
                print(line)
                print(line, file=log)
                failed |= delta != 0
        if failed:
            raise SystemExit("Incremental parity failed")


if __name__ == "__main__":
    RUNS.mkdir(exist_ok=True)
    with duckdb.connect(str(RUNS / "writer.duckdb")):
        verify()
