"""Look up regional centers by county, and read published caseload counts."""

import json
import os
import re
from pathlib import Path

from bs4 import BeautifulSoup

from .corpus import ROOT, Chunk, clean

LISTINGS_URL = "https://www.dds.ca.gov/rc/listings/"
CASELOAD_URL = "https://www.dds.ca.gov/transparency/facts-stats/"
CASELOAD = Path(os.environ.get("CASELOAD_PATH", ROOT.parent / "warehouse" / "out" / "caseload.json"))


def load_directory(path=ROOT / "data" / "listings.html"):
    soup = BeautifulSoup(Path(path).read_text(errors="replace"), "html.parser")
    text = (soup.find("main") or soup.body).get_text("\n", strip=True)
    centers = []
    for block in re.split(r"\n(?=[^\n]+\nExecutive Director:)", "\n" + text):
        name = block.strip().split("\n")[0]
        served = re.search(r"Counties Served:\n(.+?)\nWebsite", block, re.S)
        phone = re.search(r"Phone:\n([^\n]+)", block)
        if served and phone:
            centers.append({"name": clean(name), "phone": clean(phone[1]), "served": clean(served[1])})
    return centers


def county_evidence(centers, county):
    name = re.sub(r"\s+county$", "", clean(county), flags=re.I)
    if not name:
        return []
    pattern = re.compile(rf"\b{re.escape(name)}\b", re.I)
    slug = lambda value: re.sub(r"[^a-z]+", "-", value.lower()).strip("-")
    return [
        Chunk(f"center-{slug(center['name'])}", "Regional center listings", LISTINGS_URL, None,
              f"{center['name']}. Phone: {center['phone']}. Serves: {center['served']}")
        for center in centers if pattern.search(center["served"])
    ]


def caseload_evidence(center, path=CASELOAD):
    if not Path(path).exists():
        return []
    rows = [row for row in json.loads(Path(path).read_text()) if center.lower() in row["regional_center"].lower()]
    if not rows:
        return []
    month = max(row["month"] for row in rows)
    rows = [row for row in rows if row["month"] == month]
    counts = "; ".join(
        f"{row['status']}: {'1 to 10 (suppressed)' if row['suppressed'] else row['low']}" for row in rows)
    name = rows[0]["regional_center"]
    slug = re.sub(r"[^a-z]+", "-", name.lower())
    return [Chunk(f"caseload-{slug}-{month}", "Monthly caseload reports", CASELOAD_URL, None,
                  f"{name} caseload, {month}. {counts}")]
