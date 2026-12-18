"""Discover batches, build a private candidate and promote it after dbt succeeds."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import duckdb

from load import fingerprint, load

ROOT = Path(__file__).resolve().parent
DB = ROOT / "warehouse.duckdb"
RUNS = ROOT / "runs"
DBT = Path(sys.executable).with_name("dbt.exe" if os.name == "nt" else "dbt")


def build(candidate, label, finance, refresh=False):
    command = [str(DBT), "build", "--profiles-dir", ".", "--no-use-colors"]
    if finance:
        command += ["--vars", '{"compare_finance": true}']
    if refresh:
        command.append("--full-refresh")
    env = {**os.environ, "SHOP_DB": candidate.as_posix(), "PYTHONIOENCODING": "utf-8",
           "DBT_SEND_ANONYMOUS_USAGE_STATS": "false", "DBT_VERSION_CHECK": "false"}
    log = RUNS / f"{label}.txt"
    print(f"Building {label} ...", flush=True)
    with log.open("wb") as output:
        result = subprocess.run(command, cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"dbt failed. Inspect {log}")
    print(log.read_text(encoding="utf-8").strip().splitlines()[-1])


def published():
    if not DB.exists():
        return {}
    with duckdb.connect(str(DB), read_only=True) as db:
        return dict(db.execute("select batch_id, checksum from raw.delivery").fetchall())


def process(batch, folder, checksum):
    # Same filesystem and database name keep rename atomic and view references valid.
    with TemporaryDirectory(dir=ROOT, prefix=".stage-") as stage:
        candidate = Path(stage) / DB.name
        if DB.exists():
            shutil.copyfile(DB, candidate)
        finance = load(folder, candidate, batch, checksum)
        build(candidate, f"batch_{batch}", finance)
        if finance:
            with duckdb.connect(str(candidate), read_only=True) as db:
                db.execute("""copy (select * from analytics_dbt_test__audit.finance_match
                            order by order_date, payment_method) to ? (header, format csv)""",
                           [str(RUNS / f"finance_{batch}.csv")])
        os.replace(candidate, DB)


def run(selected):
    done = published()
    folders = {}
    for path in (ROOT / "data").glob("batch_*"):
        match = re.fullmatch(r"batch_([1-9][0-9]*)", path.name)
        if path.is_dir() and match:
            folders[int(match[1])] = path
    if selected is not None:
        if selected not in folders:
            raise ValueError(f"Cannot find data/batch_{selected}")
        folders = {selected: folders[selected]}
    if not folders:
        raise ValueError("No batch folders found")
    expected = max(done, default=0) + 1
    for batch, folder in sorted(folders.items()):
        checksum = fingerprint(folder)
        if batch in done:
            if checksum != done[batch]:
                raise ValueError(f"Batch {batch} changed after publication. Restore the input.")
            print(f"Skipping completed batch {batch}")
            continue
        if batch != expected:
            raise ValueError(f"Expected batch {expected} before batch {batch}")
        process(batch, folder, checksum)
        print(f"Committed batch {batch}")
        expected += 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, help="Process only the next numbered delivery")
    args = parser.parse_args()
    RUNS.mkdir(exist_ok=True)
    # DuckDB takes a cross-process writer lock for the lifetime of this connection.
    with duckdb.connect(str(RUNS / "writer.duckdb")):
        run(args.batch)
