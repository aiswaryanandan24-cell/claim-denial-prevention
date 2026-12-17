"""Checks the pipeline on a tiny MADE-UP dataset with known answers. Run: python tests/test_pipeline.py"""
import sys
import tempfile
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).parents[1]))
from step2_build import build
from step3_root_causes import report

HEAD = "claim_control_number,Part,DRG,HCPCS Procedure Code,Provider Type,Type of Bill,Review Decision,Error Code\n"
rows = []
for i in range(40):  # 40 visit claims, 10 fail
    bad = i < 10
    rows.append(f"{i},1. Part B,,99213,Family  Practice,,{'Disagree' if bad else 'Agree'},{'Insufficient Documentation' if bad else '-'}")
rows.append("0,1. Part B,,00100,Family Practice,,Agree,-")          # second line of failed claim 0
rows.append("100,1. Part B,,140,Anesthesiology,,Agree,Overturned")  # stripped zeros; overturned is not a failure
rows.append("101,4. Part A(Inpatient Hospital PPS),552,,DRG Hospital,111,Disagree,Medical Necessity")
rows.append("102,3. Part A(Excluding Inpatient Hospital PPS),,GEGD1,SNF,212,Agree,-")

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    for y in (2024, 2025):
        (d / f"cert_{y}.csv").write_text(HEAD + "\n".join(rows) + "\n", encoding="utf-8")
    build(d, d / "t.duckdb")
    report(d / "t.duckdb", d / "out")
    con = duckdb.connect(str(d / "t.duckdb"))
    q = lambda s: con.execute(s).fetchall()
    assert q("SELECT claims, failed_claims FROM rpt_by_year") == [(43, 11), (43, 11)]
    assert q("SELECT claims, failed_claims, sample_fail_pct FROM rpt_by_provider_type") == [(80, 20, 25.0)]
    assert q("SELECT count(*) FROM fact_cert_review WHERE hcpcs='00140' AND service_group='Anesthesia' AND is_failed=0") == [(2,)]
    assert q("SELECT DISTINCT service_group FROM fact_cert_review WHERE hcpcs='GEGD1'") == [("Facility payment group",)]
    low = q("SELECT cautious_fail_pct FROM rpt_by_code")[0][0]
    assert abs(low - 16.8) < 0.15, low  # 95% Wilson lower bound for 20/80
    con.close()
print("\nALL TESTS PASSED")
