"""Step 3: run the root-cause queries and export tables for Power BI."""
from pathlib import Path

import duckdb

ROOT = Path(__file__).parent
REPORTS = ["rpt_by_year", "rpt_by_claim_type", "rpt_by_reason",
           "rpt_by_provider_type", "rpt_by_service_group", "rpt_by_code"]


def report(db=ROOT / "data/claims.duckdb", out=ROOT / "outputs"):
    Path(out).mkdir(exist_ok=True)
    con = duckdb.connect(str(db))
    con.execute((ROOT / "sql/02_root_causes.sql").read_text(encoding="utf-8"))
    for name in REPORTS:
        df = con.execute(f"SELECT * FROM {name}").df()
        df.to_csv(Path(out) / f"{name}.csv", index=False)
        print(f"\n=== {name} ===")
        print((df.tail(8) if name in REPORTS[:3] else df.head(8)).to_string(index=False))
    con.close()
    print(f"\nStep 3 done. Tables saved in {out}")
    print("Reminder: these rates describe the reviewed sample, not all Medicare claims.")


if __name__ == "__main__":
    report()
