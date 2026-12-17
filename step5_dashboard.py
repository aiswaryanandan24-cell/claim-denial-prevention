"""Step 5: turn the output tables into index.html, a dashboard GitHub Pages can host."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).parent


def read(name):
    with open(ROOT / "outputs" / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(x):
    return float(x) if x not in ("", None) else 0.0


def main():
    codes = [dict(code=r["hcpcs"], year=int(num(r["report_year"])), n=int(num(r["claims"])),
                  failed=int(num(r["failed_claims"]))) for r in read("check_codes_by_year")]
    reasons = [dict(code=r["hcpcs"], name=r["error_code"], failed=int(num(r["failed_claims"])))
               for r in read("check_code_reasons")]
    allr = [dict(year=int(num(r["report_year"])), name=r["error_code"], failed=int(num(r["failed_claims"])),
                 pct=num(r["pct_of_failed_claims"])) for r in read("check_reasons_by_claim")]
    types = [dict(year=int(num(r["report_year"])), name=r["claim_type"], n=int(num(r["claims"])),
                  failed=int(num(r["failed_claims"]))) for r in read("rpt_by_claim_type")]
    years = sorted({t["year"] for t in types})[-2:]
    data = dict(total=int(sum(num(r["claims"]) for r in read("rpt_by_year"))), codes=codes, codeReasons=reasons,
                reasons=[r for r in allr if r["year"] in years], types=[t for t in types if t["year"] in years],
                years=years)
    html = (ROOT / "dashboard_template.html").read_text(encoding="utf-8")
    (ROOT / "index.html").write_text(html.replace("__DATA__", json.dumps(data)), encoding="utf-8")
    print("Step 5 done. Open index.html in a browser.")


if __name__ == "__main__":
    main()
