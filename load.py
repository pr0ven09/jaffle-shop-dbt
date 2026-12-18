"""Land a complete, immutable delivery into the candidate database."""
import csv
import hashlib
import re
from pathlib import Path

import duckdb

EVENT = """event_id varchar, kafka_offset bigint, op varchar, lsn bigint,
           source_ts timestamptz, ingested_at timestamptz, id bigint"""
SCHEMAS = {
    "cdc_orders": EVENT + """, user_id bigint, status varchar,
                            created_at timestamptz, updated_at timestamptz""",
    "cdc_payments": EVENT + """, order_id bigint, payment_method varchar, amount bigint,
                              status varchar, created_at timestamptz, updated_at timestamptz""",
    "customers": """id bigint primary key, first_name varchar, last_name varchar,
                    email varchar, phone varchar, created_at timestamptz,
                    updated_at timestamptz not null, is_test boolean not null""",
    "finance_daily_revenue": """order_date date, payment_method varchar,
                              order_count bigint not null, amount decimal(18,2) not null,
                              primary key (order_date, payment_method)""",
}


def fingerprint(folder: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.csv")):
        digest.update(path.name.encode())
        with path.open("rb") as source:
            digest.update(hashlib.file_digest(source, "sha256").digest())
    return digest.hexdigest()


def import_csv(db, path, name, batch):
    # Keep a fixed contract even when a CDC file has just a header.
    db.execute(f"create temp table incoming ({SCHEMAS[name]})")
    expected = {row[0] for row in db.execute("describe incoming").fetchall()}
    with path.open(encoding="utf-8-sig", newline="") as source:
        header = next(csv.reader(source), [])
    if len(set(header)) != len(header) or not expected.issubset(header):
        raise ValueError(f"Duplicate or missing required columns in {path.name}")

    # Preserve additive CDC fields as text. Customer and Finance schemas require review.
    extra = sorted(set(header) - expected)
    if extra and not name.startswith("cdc_"):
        raise ValueError(f"Unapproved columns in {path.name}: {extra}")
    for field in extra:
        if not re.fullmatch(r"[a-z][a-z0-9_]*", field) or field in {"batch_id", "is_deleted"}:
            raise ValueError(f"Invalid or reserved field in {path.name}: {field}")
        db.execute(f'alter table incoming add column "{field}" varchar')

    db.execute("""insert into incoming by name
                  select * from read_csv(?, header=true, all_varchar=true,
                                         delim=',', quote='"', escape='"')""", [str(path)])
    if name.startswith("cdc_"):
        db.execute(f"""create table if not exists raw.{name} as
                       select *, 0 as batch_id from incoming where false""")
        for field in extra:
            db.execute(f'alter table raw.{name} add column if not exists "{field}" varchar')
        db.execute(f"insert into raw.{name} by name select *, ? as batch_id from incoming", [batch])
    else:
        if not db.execute("select count(*) from incoming").fetchone()[0]:
            raise ValueError(f"Empty export in {path.name}")
        target = "customers" if name == "customers" else "finance"
        db.execute(f"create or replace table raw.{target} as select * from incoming")
        if name == "customers":
            db.execute("""create table if not exists raw.customer_exports as
                          select *, 0 as batch_id from incoming where false""")
            db.execute("insert into raw.customer_exports select *, ? from incoming", [batch])
    db.execute("drop table incoming")


def load(folder: Path, warehouse: Path, batch: int, checksum: str) -> bool:
    finance = (folder / "finance_daily_revenue.csv").is_file()
    with duckdb.connect(str(warehouse)) as db:
        db.execute("set timezone='UTC'")
        db.begin()
        db.execute("create schema if not exists raw")
        db.execute("""create table if not exists raw.delivery (
            batch_id integer primary key, checksum varchar, has_finance boolean,
            loaded_at timestamptz default current_timestamp)""")
        for name in SCHEMAS:
            if name == "finance_daily_revenue" and not finance:
                continue
            import_csv(db, folder / f"{name}.csv", name, batch)
        if fingerprint(folder) != checksum:
            raise ValueError("Delivery changed during load. Retry with a stable folder.")
        db.execute("insert into raw.delivery values (?, ?, ?, default)", [batch, checksum, finance])
        db.commit()
    return finance
