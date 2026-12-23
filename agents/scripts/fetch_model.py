"""Download the embedding model (BAAI/bge-small-en-v1.5, ONNX) and check it against a pinned hash."""

import hashlib
from pathlib import Path

import httpx

TARGET = Path(__file__).resolve().parents[1] / "data" / "model"
BASE = "https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-Q/resolve/main"
FILES = ["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "model_optimized.onnx"]
MODEL_SHA256 = "51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431"


def main():
    TARGET.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        path = TARGET / name
        if not path.exists():
            response = httpx.get(f"{BASE}/{name}", timeout=60, follow_redirects=True)
            response.raise_for_status()
            path.write_bytes(response.content)
    digest = hashlib.sha256((TARGET / FILES[-1]).read_bytes()).hexdigest()
    if digest != MODEL_SHA256:
        raise SystemExit(f"unexpected model hash {digest}")
    print("model ready")


if __name__ == "__main__":
    main()
