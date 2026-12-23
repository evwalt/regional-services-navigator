"""Download every monthly caseload workbook linked from the public Facts and Stats page."""

import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent
PAGE = "https://www.dds.ca.gov/transparency/facts-stats/"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def fetch(url):
    path = ROOT / "data" / "workbooks" / url.rsplit("/", 1)[1]
    try:
        if not path.exists():
            response = httpx.get(url, timeout=40, headers=HEADERS)
            response.raise_for_status()
            path.write_bytes(response.content)
    except httpx.HTTPError as error:
        return {"file": path.name, "url": url, "error": type(error).__name__}
    return {"file": path.name, "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    (ROOT / "data" / "workbooks").mkdir(parents=True, exist_ok=True)
    page = httpx.get(PAGE, timeout=40, headers=HEADERS).text
    links = re.findall(r'href="(https://www\.dds\.ca\.gov/wp-content/uploads/[^"]+\.xlsx)"', page)
    urls = [url for url in dict.fromkeys(links) if "caseload" in url.lower()]
    with ThreadPoolExecutor(6) as pool:
        entries = sorted(pool.map(fetch, urls), key=lambda entry: entry["url"])
    (ROOT / "sources.json").write_text(json.dumps(entries, indent=1) + "\n")
    print(f"{len(entries)} linked, {sum('error' in entry for entry in entries)} failed")


if __name__ == "__main__":
    main()
