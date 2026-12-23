"""Download the public source documents and record where each one came from."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www.dds.ca.gov"
UPLOADS = f"{BASE}/wp-content/uploads"
SOURCES = {
    "eligibility.html": ("Regional center eligibility", f"{BASE}/general/eligibility/"),
    "ipp.html": ("Individual Program Plan", f"{BASE}/rc/ipp/"),
    "listings.html": ("Regional center listings", f"{BASE}/rc/listings/"),
    "appeals.html": ("Appeals, complaints, and comments", f"{BASE}/general/appeals-complaints-comments/"),
    "eligibility-guide.pdf": ("Eligibility guide for parents", f"{UPLOADS}/2024/11/Eligibility_Guide_for_Parents_20240927.pdf"),
    "provisional-faqs.pdf": ("Provisional eligibility FAQs", f"{UPLOADS}/2022/06/ProvisionalEligibility_FAQs_20241018.pdf"),
    "lanterman-guide.pdf": ("A Consumer's Guide to the Lanterman Act", f"{UPLOADS}/2021/03/Consumer_Guide_To_The_Lanterman_Act.pdf"),
    "your-plan.pdf": ("Your Plan", f"{UPLOADS}/2024/09/Your_Plan.pdf"),
}


def fetch(item):
    name, (title, url) = item
    entry = {"file": name, "title": title, "url": url, "fetched": date.today().isoformat()}
    try:
        response = httpx.get(url, timeout=45, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
    except httpx.HTTPError as error:
        return entry | {"error": f"{type(error).__name__}: {error}"}
    (ROOT / "data" / name).write_bytes(response.content)
    return entry | {"sha256": hashlib.sha256(response.content).hexdigest()}


def main():
    (ROOT / "data").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        entries = list(pool.map(fetch, SOURCES.items()))
    (ROOT / "sources.json").write_text(json.dumps(entries, indent=2) + "\n")
    failed = [entry["file"] for entry in entries if "error" in entry]
    print(f"{len(entries) - len(failed)} fetched, {len(failed)} failed {failed or ''}")
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
