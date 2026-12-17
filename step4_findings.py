"""Step 4: stress-test the main findings before they go on a dashboard."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).parent
QUERIES = {
# Claim-level, so long claims with many failed lines don't dominate.
"check_reasons_by_claim": """
    WITH failed AS (SELECT DISTINCT report_year, claim_key, error_code
                    FROM fact_cert_review WHERE is_failed = 1),
         total AS (SELECT report_year, count(DISTINCT claim_key) AS n FROM failed GROUP BY 1)
    SELECT f.report_year, f.error_code, count(*) AS failed_claims,
           round(100.0 * count(*) / any_value(t.n), 1) AS pct_of_failed_claims
    FROM failed f JOIN total t USING (report_year)
    WHERE f.report_year > (SELECT max(report_year) - 3 FROM fact_cert_review)
    GROUP BY 1, 2 ORDER BY 1, 3 DESC""",
# Does each code fail often every year, or only once?
"check_codes_by_year": """
    WITH c AS (SELECT hcpcs, report_year, claim_key, max(is_failed) AS failed
               FROM fact_cert_review
               WHERE hcpcs IN ('99491','99439','99496','99306')
                 AND report_year > (SELECT max(report_year) - 5 FROM fact_cert_review)
               GROUP BY 1, 2, 3)
    SELECT hcpcs, report_year, count(*) AS claims, sum(failed)::INT AS failed_claims,
           round(100.0 * avg(failed), 1) AS sample_fail_pct
    FROM c GROUP BY 1, 2 ORDER BY 1, 2""",
"check_code_reasons": """
    SELECT hcpcs, error_code, count(DISTINCT claim_key) AS failed_claims
    FROM fact_cert_review
    WHERE is_failed = 1 AND hcpcs IN ('99491','99439','99496','99306')
      AND report_year > (SELECT max(report_year) - 3 FROM fact_cert_review)
    GROUP BY 1, 2 ORDER BY 1, 3 DESC""",
# Are the four gene-test results really the same few claims?
"check_gene_test_overlap": """
    WITH c AS (SELECT claim_key, count(DISTINCT hcpcs) AS gene_codes_on_claim
               FROM fact_cert_review
               WHERE is_failed = 1 AND hcpcs IN ('81273','81319','81300','81297')
                 AND report_year > (SELECT max(report_year) - 3 FROM fact_cert_review)
               GROUP BY 1)
    SELECT gene_codes_on_claim, count(*) AS failed_claims FROM c GROUP BY 1 ORDER BY 1""",
}


def findings(db=ROOT / "data/claims.duckdb", out=ROOT / "outputs"):
    Path(out).mkdir(exist_ok=True)
    con = duckdb.connect(str(db), read_only=True)
    for name, sql in QUERIES.items():
        df = con.execute(sql).df()
        df.to_csv(Path(out) / f"{name}.csv", index=False)
        print(f"\n=== {name} ===\n{df.to_string(index=False)}")
    con.close()
    print("\nStep 4 done.")


if __name__ == "__main__":
    findings()
