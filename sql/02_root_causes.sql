-- All rates describe the REVIEWED SAMPLE. They are not national error rates.
CREATE OR REPLACE VIEW rpt_by_year AS
SELECT report_year, count(*) AS claims, sum(is_failed) AS failed_claims,
       round(100.0 * avg(is_failed), 1) AS sample_fail_pct
FROM fact_cert_claim GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE VIEW rpt_by_claim_type AS
SELECT report_year, claim_type, count(*) AS claims, sum(is_failed) AS failed_claims,
       round(100.0 * avg(is_failed), 1) AS sample_fail_pct
FROM fact_cert_claim GROUP BY 1, 2 ORDER BY 1, 5 DESC;

CREATE OR REPLACE VIEW rpt_by_reason AS
SELECT report_year, coalesce(error_code, 'Not stated') AS error_reason, count(*) AS failed_lines,
       round(100.0 * count(*) / sum(count(*)) OVER (PARTITION BY report_year), 1) AS pct_of_failed_lines
FROM fact_cert_review WHERE is_failed = 1 GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- Latest three years. Groups under 30 claims are left out as too small to trust.
CREATE OR REPLACE VIEW recent AS
SELECT * FROM fact_cert_review
WHERE report_year > (SELECT max(report_year) - 3 FROM fact_cert_review);

CREATE OR REPLACE MACRO wilson_low(x, n) AS
    (x/n + 1.9208/n - 1.96*sqrt((x/n)*(1-x/n)/n + 0.9604/(n*n))) / (1 + 3.8416/n);

CREATE OR REPLACE MACRO rank_group(col) AS TABLE
WITH claims AS (
    SELECT col AS grp, claim_key, max(is_failed) AS failed FROM recent
    WHERE col IS NOT NULL GROUP BY 1, 2
), reasons AS (
    SELECT col AS grp, mode(error_code) AS top_reason FROM recent
    WHERE is_failed = 1 GROUP BY 1
)
SELECT c.grp AS group_name, count(*) AS claims, sum(failed) AS failed_claims,
       round(100.0 * avg(failed), 1) AS sample_fail_pct,
       round(100 * wilson_low(sum(failed)::DOUBLE, count(*)::DOUBLE), 1) AS cautious_fail_pct,
       any_value(r.top_reason) AS top_reason
FROM claims c LEFT JOIN reasons r USING (grp)
GROUP BY c.grp HAVING count(*) >= 30
ORDER BY cautious_fail_pct DESC, claims DESC;

CREATE OR REPLACE VIEW rpt_by_provider_type AS SELECT * FROM rank_group(provider_type);
CREATE OR REPLACE VIEW rpt_by_service_group AS SELECT * FROM rank_group(service_group);
CREATE OR REPLACE VIEW rpt_by_code          AS SELECT * FROM rank_group(hcpcs);
