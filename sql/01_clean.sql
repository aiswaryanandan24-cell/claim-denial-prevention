-- One row per reviewed claim line. Codes stay as text.
CREATE OR REPLACE TABLE fact_cert_review AS
WITH trimmed AS (
    SELECT
        report_year,
        trim(claim_control_number)                        AS claim_number,
        trim(part)                                        AS part_raw,
        nullif(nullif(trim(drg), ''), '-')                AS drg,
        nullif(nullif(upper(trim(hcpcs_procedure_code)), ''), '-') AS hcpcs_raw,
        nullif(regexp_replace(trim(provider_type), '\s+', ' ', 'g'), '') AS provider_type,
        nullif(nullif(trim(type_of_bill), ''), '-')       AS type_of_bill,
        lower(trim(review_decision))                      AS decision,
        nullif(nullif(trim(error_code), ''), '-')         AS error_code
    FROM raw_cert
), coded AS (
    SELECT *,
        -- Restore leading zeros that spreadsheets strip from numeric codes.
        CASE WHEN regexp_full_match(hcpcs_raw, '\d{3,4}') THEN lpad(hcpcs_raw, 5, '0')
             ELSE hcpcs_raw END AS hcpcs
    FROM trimmed
)
SELECT
    report_year,
    report_year || '-' || claim_number AS claim_key,   -- claim numbers are only used within a year
    CASE WHEN part_raw LIKE '1.%' THEN 'Part B'
         WHEN part_raw LIKE '2.%' THEN 'Medical equipment'
         WHEN part_raw LIKE '3.%' THEN 'Part A (not inpatient PPS)'
         WHEN part_raw LIKE '4.%' THEN 'Inpatient hospital (PPS)'
         ELSE 'Unknown' END AS claim_type,
    drg, hcpcs, provider_type, type_of_bill,
    CASE
        WHEN hcpcs IS NULL THEN 'No procedure code'
        WHEN NOT regexp_full_match(hcpcs, '\d{5}|[A-Z]\d{4}|\d{4}[A-Z]') THEN 'Facility payment group'
        WHEN regexp_full_match(hcpcs, '\d{5}') THEN
            CASE WHEN hcpcs < '02000' THEN 'Anesthesia'
                 WHEN hcpcs < '70000' THEN 'Surgery'
                 WHEN hcpcs < '80000' THEN 'Radiology'
                 WHEN hcpcs < '90000' THEN 'Laboratory and pathology'
                 WHEN hcpcs BETWEEN '99202' AND '99499' OR hcpcs = '99201' THEN 'Office, hospital and other visits'
                 ELSE 'Medicine services' END
        WHEN hcpcs LIKE 'A0%' THEN 'Ambulance'
        WHEN hcpcs LIKE 'A%'  THEN 'Medical supplies'
        WHEN hcpcs LIKE 'E%' OR hcpcs LIKE 'K%' THEN 'Durable medical equipment'
        WHEN hcpcs LIKE 'L%'  THEN 'Orthotics and prosthetics'
        WHEN hcpcs LIKE 'J%'  THEN 'Drugs'
        WHEN hcpcs LIKE 'G%'  THEN 'Medicare-specific services (G codes)'
        ELSE 'Other codes' END AS service_group,
    decision,
    CASE decision WHEN 'disagree' THEN 1 WHEN 'agree' THEN 0 END AS is_failed,
    error_code,
    hcpcs IS DISTINCT FROM hcpcs_raw AS code_was_padded
FROM coded;

-- One row per claim. A claim fails if any of its lines failed.
CREATE OR REPLACE TABLE fact_cert_claim AS
SELECT claim_key, report_year, min(claim_type) AS claim_type,
       count(*) AS line_count, max(is_failed) AS is_failed
FROM fact_cert_review
GROUP BY claim_key, report_year;
