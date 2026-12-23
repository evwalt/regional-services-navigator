"""Vector stores behind one interface: OpenSearch k-NN, and an in-process NumPy index for local use."""

import hashlib
import os
from functools import lru_cache

import numpy as np

from .corpus import ROOT, Chunk

MODEL = "BAAI/bge-small-en-v1.5"
DIMENSION = 384


@lru_cache(maxsize=1)
def model():
    from fastembed import TextEmbedding

    return TextEmbedding(MODEL, specific_model_path=str(ROOT / "data" / "model"))


def embed_documents(texts):
    """Embed once per set of texts, and reuse the saved vectors on later starts."""
    digest = hashlib.sha256("\0".join([MODEL, *texts]).encode()).hexdigest()[:16]
    path = ROOT / "data" / f"vectors-{digest}.npy"
    if path.exists():
        return np.load(path)
    vectors = np.array(list(model().embed(texts, batch_size=16)), dtype=np.float32)
    path.parent.mkdir(exist_ok=True)
    np.save(path, vectors)
    return vectors


def embed_query(text):
    return np.array(next(iter(model().query_embed(text))), dtype=np.float32)


class NumpyStore:
    name = "numpy"

    def __init__(self, chunks):
        self.chunks = chunks
        vectors = embed_documents([f"{chunk.title}. {chunk.text}" for chunk in chunks])
        self.vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def search(self, query, k=5):
        vector = embed_query(query)
        scores = self.vectors @ (vector / np.linalg.norm(vector))
        return [(self.chunks[i], float(scores[i])) for i in np.argsort(-scores)[:k]]


class OpenSearchStore:
    name = "opensearch"

    def __init__(self, chunks, url, index):
        from opensearchpy import OpenSearch, helpers

        self.client = OpenSearch(url, timeout=30)
        self.index = index
        self.client.indices.delete(index=index, ignore_unavailable=True)
        self.client.indices.create(index=index, body={
            "settings": {"index": {"knn": True}},
            "mappings": {"properties": {
                "vector": {"type": "knn_vector", "dimension": DIMENSION, "method": {
                    "name": "hnsw", "space_type": "cosinesimil", "engine": "lucene"}},
                "chunk": {"type": "object", "enabled": False},
            }},
        })
        vectors = embed_documents([f"{chunk.title}. {chunk.text}" for chunk in chunks])
        helpers.bulk(self.client, (
            {"_index": index, "_id": chunk.id, "vector": vector.tolist(), "chunk": chunk.as_dict()}
            for chunk, vector in zip(chunks, vectors, strict=True)
        ), refresh=True)

    def search(self, query, k=5):
        body = {"size": k, "query": {"knn": {"vector": {"vector": embed_query(query).tolist(), "k": k}}}}
        hits = self.client.search(index=self.index, body=body)["hits"]["hits"]
        return [(Chunk(**hit["_source"]["chunk"]), hit["_score"]) for hit in hits]


def build_store(chunks, version):
    url = os.environ.get("OPENSEARCH_URL")
    return OpenSearchStore(chunks, url, f"navigator-{version}") if url else NumpyStore(chunks)
