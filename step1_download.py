"""Step 1: download the official CERT claim-review files from data.cms.gov."""
import shutil
import sys
import urllib.request
from pathlib import Path

RAW = Path(__file__).parent / "data" / "raw" / "cert"
BASE = "https://data.cms.gov/sites/default/files/"
FILES = {
    2011: "2021-01/Nov11%20PartAPartB%20Public%20Data.csv",
    2012: "2021-01/Nov12%20PartAPartB%20Public%20Data_0.csv",
    2013: "2021-01/Nov13%20PartAPartB%20Public%20Data.csv",
    2014: "2021-01/Nov14%20PartAPartB%20Public%20Data.csv",
    2015: "2021-01/Nov15%20PartAPartB%20Public%20Data.csv",
    2016: "2021-01/Nov16%20PartAPartB%20Public%20Data_0.csv",
    2017: "2021-01/Nov17%20PartAPartB%20Public%20Data_0.csv",
    2018: "2021-01/Medicare_FFS_CERT_Data_2018.csv",
    2019: "2021-01/Medicare_FFS_CERT_Data_2019.csv",
    2020: "2021-01/2020%20PartAPartB%20Public%20Data.csv",
    2021: "2022-01/4267ffed-b89a-402a-8c70-a048b32ae642/2021%20PartAPartB%20Public%20Data.csv",
    2022: "2022-12/16676776-b9f0-4740-8345-5cc3f84e63db/2022%20PartAPartB%20Public%20Data.csv",
    2023: "2023-12/8e1e39c7-859f-455b-9eab-6bb3d63e516c/2023%20PartAPartB%20Public%20Data.csv",
    2024: "2024-11/9512fdeb-578d-428e-bddb-458338517cfb/2024%20PartAPartB%20Public%20Data.csv",
    2025: "2026-01/53600220-96ac-49b3-bee7-83452b2b1df9/2025%20PartAPartB%20Public%20Data.csv",
}


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    failed = []
    for year, path in FILES.items():
        target = RAW / f"cert_{year}.csv"
        if target.exists():
            print(f"{year}: already downloaded")
            continue
        part = target.with_suffix(".part")
        try:
            req = urllib.request.Request(BASE + path, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r, open(part, "wb") as f:
                shutil.copyfileobj(r, f)
            if b"claim" not in part.read_bytes()[:500].lower():
                raise ValueError("the file does not look like CERT data")
            part.replace(target)
            print(f"{year}: downloaded {target.stat().st_size / 1e6:.1f} MB")
        except Exception as e:
            part.unlink(missing_ok=True)
            failed.append(year)
            print(f"{year}: FAILED ({e})\n   Download it in your browser: {BASE + path}\n   Save it as: {target}")
    if failed:
        sys.exit(f"Missing years: {failed}. Run this again, or save those files by hand.")
    print("Step 1 done.")


if __name__ == "__main__":
    main()
