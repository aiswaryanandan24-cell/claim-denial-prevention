# Medicare Payment Integrity Analytics: Why Claims Fail and What to Fix First

![Python](https://img.shields.io/badge/Python-1F5FBF) ![SQL](https://img.shields.io/badge/SQL-12305A) ![DuckDB](https://img.shields.io/badge/DuckDB-1F5FBF) ![pandas](https://img.shields.io/badge/pandas-12305A) ![Power BI](https://img.shields.io/badge/Power%20BI-1F5FBF) ![JavaScript](https://img.shields.io/badge/HTML%20%2F%20JavaScript-12305A)

Finds why Medicare claims fail payment review, using 694,771 real reviewed claims from CMS's CERT program.
> **Real public data:** This project uses the Comprehensive Error Rate Testing (CERT) files published by CMS, the US agency that runs Medicare, for report years 2011–2025. Each year, CMS reviews a sample of claims to check whether they were paid correctly. The columns used here contain no patient or provider names. [See the CMS dataset](https://data.cms.gov/provider-compliance/fee-for-service-error-rate-improper-payment/medicare-fee-for-service-comprehensive-error-rate-testing)
> 
**Live dashboard:** https://aiswaryanandan24-cell.github.io/claim-denial-prevention/

## Tools used
| Tool | Used for |
|---|---|
| Python (pandas) | Downloading and loading 15 years of CMS files |
| SQL (DuckDB) | Cleaning 2.8M claim lines, quality checks and root-cause analysis |
| Power BI (DAX, Power Query) | Interactive report with a related data model |
| HTML, CSS, JavaScript | Live web dashboard |
| GitHub Pages | Hosting |

## Main findings (within the reviewed sample)
- In report year 2025, 18.2% of reviewed claims failed (6,827 of 37,581).
- Insufficient documentation was the top reason in each of the last three years (43.1% of failed claims in 2025).
- First nursing home visits (99306) failed review in 301 of 435 claims (69%) over report years 2021-2025. Incorrect coding was involved in 84% of failures in 2023-2025.
- An early finding about care management codes was downgraded after a year-by-year check showed most claims came from one year.

## Power BI report
<img width="1348" height="755" alt="Power BI report showing why Medicare claims fail review" src="https://github.com/user-attachments/assets/2e079d11-f909-4988-bfe3-806e8153c80c" />

Rates describe CMS's reviewed sample, not national error rates.

## Run it
```
pip install -r requirements.txt
python step1_download.py
python step2_build.py
python step3_root_causes.py
python step4_findings.py
python step5_dashboard.py
```
Results are saved in `outputs/` as CSV files, and step 5 builds the dashboard, `index.html`.

Test with made-up data: `python tests/test_pipeline.py`

## How to read the results
- `sample_fail_pct`: share of reviewed claims where the reviewer disagreed with the payment.
- `cautious_fail_pct`: the low end of a 95% range. Rankings use it so small groups don't reach the top by chance.
- `top_reason`: the most common error reason in that group.
- Provider, service and code tables cover the latest three report years and groups with 30 or more claims.

## Limits
- CERT is a stratified sample and the file has no weights, so these are not national error rates.
- The ranges treat claims as a simple random sample, so they are approximate.
- CERT shows payment errors found on review, not insurer denials.
- "Overturned" lines marked Agree are counted as passed.
- One 2022 line (claim 2268268) has a blank review decision. It is left out of line counts by reason; its claim still counts as failed because its other lines failed.

## Source
[CMS CERT dataset](https://data.cms.gov/provider-compliance/fee-for-service-error-rate-improper-payment/medicare-fee-for-service-comprehensive-error-rate-testing)
