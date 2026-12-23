"""Turn the downloaded documents into citable chunks."""

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SPLITTER = RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=150)


@dataclass(frozen=True)
class Chunk:
    id: str
    title: str
    url: str
    page: int | None
    text: str

    def as_dict(self):
        return asdict(self)


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def pages(path):
    if path.suffix == ".pdf":
        for number, page in enumerate(PdfReader(path).pages, start=1):
            yield number, page.extract_text() or ""
    else:
        soup = BeautifulSoup(path.read_text(errors="replace"), "html.parser")
        main = soup.find("main") or soup.body
        for tag in main(["script", "style", "nav"]):
            tag.decompose()
        yield None, main.get_text("\n", strip=True)


def load_chunks(data=ROOT / "data", manifest=ROOT / "sources.json"):
    chunks = []
    for source in json.loads(Path(manifest).read_text()):
        path = Path(data) / source["file"]
        if "error" in source or not path.exists():
            continue
        for page, text in pages(path):
            for part in SPLITTER.split_text(text):
                part = clean(part)
                if len(part) < 40:
                    continue
                digest = hashlib.sha256(f"{source['url']}|{page}|{part}".encode()).hexdigest()[:10]
                chunks.append(Chunk(f"doc-{digest}", source["title"], source["url"], page, part))
    return list({chunk.id: chunk for chunk in chunks}.values())


def index_version(chunks):
    return hashlib.sha256("".join(sorted(chunk.id for chunk in chunks)).encode()).hexdigest()[:12]
