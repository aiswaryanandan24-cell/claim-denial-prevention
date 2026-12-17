"""Step 2: load the CSVs into DuckDB, clean them, and run data-quality checks."""
import re
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).parent
COLUMNS = ["claim_control_number", "part", "drg", "hcpcs_procedure_code",
           "provider_type", "type_of_bill", "review_decision", "error_code"]


BLANK = "SELECT count(*) FROM fact_cert_review WHERE decision = ''"


def read_year(path):
    year = int(re.search(r"cert_(\d{4})", path.name).group(1))
    options = dict(dtype=str, keep_default_na=False)
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", **options)
    except UnicodeDecodeError:
        df = pd.read_csv(path, encoding="cp1252", **options)
    df.columns = [re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_") for c in df.columns]
    missing = set(COLUMNS) - set(df.columns)
    if missing:
        sys.exit(f"{path.name}: missing columns {sorted(missing)}. Found {list(df.columns)}")
    return df[COLUMNS].assign(report_year=year)


def build(raw=ROOT / "data/raw/cert", db=ROOT / "data/claims.duckdb"):
    files = sorted(Path(raw).glob("cert_*.csv"))
    if not files:
        sys.exit("No CERT files found. Run step1_download.py first.")
    raw_df = pd.concat([read_year(f) for f in files], ignore_index=True)
    con = duckdb.connect(str(db))
    con.register("incoming", raw_df)
    con.execute("CREATE OR REPLACE TABLE raw_cert AS SELECT * FROM incoming")
    con.execute((ROOT / "sql/01_clean.sql").read_text(encoding="utf-8"))

    def one(q):
        return con.execute(q).fetchone()[0]

    must_be_zero = {
        "rows lost in cleaning": "SELECT (SELECT count(*) FROM raw_cert) - (SELECT count(*) FROM fact_cert_review)",
        "missing claim numbers": "SELECT count(*) FROM raw_cert WHERE trim(claim_control_number) = ''",
        "unexpected review decisions": "SELECT count(*) FROM fact_cert_review WHERE is_failed IS NULL AND decision <> ''",
        "too many blank decisions (over 10)": "SELECT greatest(count(*) - 10, 0) FROM fact_cert_review WHERE decision = ''",
        "unknown claim types": "SELECT count(*) FROM fact_cert_review WHERE claim_type = 'Unknown'",
    }
    print(f"Loaded {len(raw_df):,} claim lines, {one('SELECT count(*) FROM fact_cert_claim'):,} claims, {len(files)} years")
    bad = 0
    for name, q in must_be_zero.items():
        n = one(q)
        bad += n != 0
        print(f"  {'PASS' if n == 0 else 'FAIL'}  {name}: {n:,}")
    print(f"  INFO  codes with leading zeros restored: {one('SELECT count(*) FROM fact_cert_review WHERE code_was_padded'):,}")
    print(f"  INFO  failed lines with no reason given: {one('SELECT count(*) FROM fact_cert_review WHERE is_failed=1 AND error_code IS NULL'):,}")
    print(f"  INFO  blank decisions left out of rates: {one(BLANK):,}")
    con.close()
    if bad:
        sys.exit("A check failed. Fix it before using the results.")
    print("Step 2 done.")


if __name__ == "__main__":
    build()
