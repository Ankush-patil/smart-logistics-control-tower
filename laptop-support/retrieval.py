"""Hybrid knowledge-base retrieval and reranking (LSC-003 ingestion + LSC-005 hybrid search)."""

import json
import sys
from pathlib import Path
from typing import Literal, Optional

from fastembed.rerank.cross_encoder import TextCrossEncoder
from qdrant_client import QdrantClient, models

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ontology import IssueCategory  # noqa: E402

KB_DIR = APP_DIR / "data" / "kb"
CASES_FILE = APP_DIR / "data" / "resolved_cases.json"
DEFAULT_DB_PATH = APP_DIR / "qdrant_db"

DENSE_MODEL = "BAAI/bge-small-en-v1.5"
SPARSE_MODEL = "Qdrant/bm25"
RERANKER_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"

VALID_CATEGORIES = {cat.value for cat in IssueCategory}


def normalize_category(category_or_intent: Optional[str]) -> Optional[str]:
    """Maps raw categories ('wifi_network') or dot-prefixed intents ('thermal.overheating')
    to valid IssueCategory values."""
    if not category_or_intent:
        return None
    prefix = category_or_intent.strip().lower().split(".")[0]
    return prefix if prefix in VALID_CATEGORIES else None


def parse_markdown_with_frontmatter(md_path: Path) -> tuple[dict, str]:
    """Extracts YAML-like frontmatter metadata and Markdown body."""
    raw = md_path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        return {}, raw

    _, frontmatter, body = raw.split("---", 2)
    meta: dict = {}
    for line in frontmatter.strip().splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            val = val.strip()
            meta[key.strip()] = True if val.lower() == "true" else val
    return meta, body.strip()


def create_hybrid_collection(client: QdrantClient, name: str) -> None:
    """Creates (or recreates) a Qdrant collection with dense + BM25 sparse vectors."""
    if client.collection_exists(name):
        client.delete_collection(name)

    client.create_collection(
        collection_name=name,
        vectors_config={
            "meaning": models.VectorParams(size=384, distance=models.Distance.COSINE)
        },
        sparse_vectors_config={
            "words": models.SparseVectorParams(modifier=models.Modifier.IDF)
        },
    )


def ingest_kb_articles(client: QdrantClient, kb_dir: Path = KB_DIR) -> int:
    """Indexes Markdown KB articles (excluding README.md) into 'kb_articles'."""
    create_hybrid_collection(client, "kb_articles")
    points = []
    idx = 0

    for md_file in sorted(kb_dir.glob("*.md")):
        if md_file.name.lower() == "readme.md":
            continue
        meta, body = parse_markdown_with_frontmatter(md_file)
        chunks = [c.strip() for c in body.split("\n## ") if c.strip()]
        for chunk_num, chunk in enumerate(chunks):
            text = chunk if chunk.startswith("#") else f"## {chunk}"
            payload = {
                "source_type": "kb_article",
                "doc_id": meta.get("doc_id", md_file.stem),
                "title": meta.get("title", md_file.stem),
                "category": meta.get("category", "general"),
                "model": meta.get("model", "All Models"),
                "chunk_index": chunk_num,
                "is_synthetic": meta.get("is_synthetic", True),
                "text": text,
            }
            points.append(
                models.PointStruct(
                    id=idx,
                    vector={
                        "meaning": models.Document(text=text, model=DENSE_MODEL),
                        "words": models.Document(text=text, model=SPARSE_MODEL),
                    },
                    payload=payload,
                )
            )
            idx += 1

    if points:
        client.upsert(collection_name="kb_articles", points=points)
    return len(points)


def ingest_resolved_cases(client: QdrantClient, cases_file: Path = CASES_FILE) -> int:
    """Indexes JSON resolved cases into 'resolved_cases'."""
    create_hybrid_collection(client, "resolved_cases")
    if not cases_file.exists():
        return 0

    cases = json.loads(cases_file.read_text(encoding="utf-8"))
    points = []
    for idx, case in enumerate(cases):
        searchable_text = (
            f"Symptoms: {case['symptoms']}\n"
            f"Root Cause: {case['root_cause']}\n"
            f"Resolution: {' '.join(case['resolution_steps'])}"
        )
        payload = {
            "source_type": "resolved_case",
            "case_id": case["case_id"],
            "category": case["category"],
            "model": case["model"],
            "outcome": case["outcome"],
            "is_synthetic": case.get("is_synthetic", True),
            "text": searchable_text,
        }
        points.append(
            models.PointStruct(
                id=idx,
                vector={
                    "meaning": models.Document(text=searchable_text, model=DENSE_MODEL),
                    "words": models.Document(text=searchable_text, model=SPARSE_MODEL),
                },
                payload=payload,
            )
        )

    if points:
        client.upsert(collection_name="resolved_cases", points=points)
    return len(points)


def build_metadata_filter(
    category: Optional[str] = None,
    model: Optional[str] = None,
) -> Optional[models.Filter]:
    """Builds a Qdrant Filter on category and laptop model (with 'All Models' fallback)."""
    must_conditions = []

    clean_category = normalize_category(category)
    if clean_category:
        must_conditions.append(
            models.FieldCondition(
                key="category",
                match=models.MatchValue(value=clean_category),
            )
        )

    if model and model.strip():
        must_conditions.append(
            models.Filter(
                should=[
                    models.FieldCondition(
                        key="model",
                        match=models.MatchValue(value=model.strip()),
                    ),
                    models.FieldCondition(
                        key="model",
                        match=models.MatchValue(value="All Models"),
                    ),
                ]
            )
        )

    return models.Filter(must=must_conditions) if must_conditions else None


class HybridRetriever:
    """Hybrid retriever combining BM25, dense embeddings, RRF (k=60), and cross-encoder reranking."""

    def __init__(
        self,
        db_path: str | Path = DEFAULT_DB_PATH,
        client: Optional[QdrantClient] = None,
    ):
        self._owns_client = client is None
        self.client = client if client is not None else QdrantClient(path=str(db_path))
        self.reranker = TextCrossEncoder(RERANKER_MODEL)

    def close(self) -> None:
        if self._owns_client and self.client is not None:
            self.client.close()
            self.client = None

    def __enter__(self) -> "HybridRetriever":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def _search_collection(
        self,
        query: str,
        collection: str,
        query_filter: Optional[models.Filter],
        mode: Literal["hybrid", "dense", "bm25"] = "hybrid",
        prefetch_limit: int = 10,
    ) -> list[dict]:
        if not self.client.collection_exists(collection):
            return []

        if mode == "dense":
            res = self.client.query_points(
                collection_name=collection,
                query=models.Document(text=query, model=DENSE_MODEL),
                using="meaning",
                query_filter=query_filter,
                limit=prefetch_limit,
                with_payload=True,
            )
        elif mode == "bm25":
            res = self.client.query_points(
                collection_name=collection,
                query=models.Document(text=query, model=SPARSE_MODEL),
                using="words",
                query_filter=query_filter,
                limit=prefetch_limit,
                with_payload=True,
            )
        else:
            meaning_prefetch = models.Prefetch(
                query=models.Document(text=query, model=DENSE_MODEL),
                using="meaning",
                filter=query_filter,
                limit=prefetch_limit,
            )
            words_prefetch = models.Prefetch(
                query=models.Document(text=query, model=SPARSE_MODEL),
                using="words",
                filter=query_filter,
                limit=prefetch_limit,
            )
            res = self.client.query_points(
                collection_name=collection,
                prefetch=[meaning_prefetch, words_prefetch],
                query=models.RrfQuery(rrf=models.Rrf(k=60)),
                limit=prefetch_limit,
                with_payload=True,
            )

        candidates = []
        for point in res.points:
            payload = dict(point.payload or {})
            source_id = payload.get("doc_id") or payload.get("case_id") or str(point.id)
            candidates.append(
                {
                    "id": source_id,
                    "collection": collection,
                    "source_type": payload.get("source_type", collection),
                    "title": payload.get("title", source_id),
                    "category": payload.get("category", "unknown"),
                    "model": payload.get("model", "All Models"),
                    "is_synthetic": payload.get("is_synthetic", True),
                    "text": payload.get("text", ""),
                    "retrieval_score": float(point.score),
                }
            )
        return candidates

    def retrieve(
        self,
        query: str,
        category: Optional[str] = None,
        model: Optional[str] = None,
        sources: tuple[str, ...] = ("kb_articles", "resolved_cases"),
        mode: Literal["hybrid", "dense", "bm25"] = "hybrid",
        rerank: bool = True,
        top_k: int = 3,
    ) -> list[dict]:
        """Returns the top_k passages formatted for SupportState['retrieved']."""
        if not query or not query.strip():
            return []

        query_filter = build_metadata_filter(category=category, model=model)
        candidates = []
        for collection in sources:
            candidates.extend(
                self._search_collection(
                    query=query,
                    collection=collection,
                    query_filter=query_filter,
                    mode=mode,
                    prefetch_limit=10,
                )
            )

        if not candidates and model:
            relaxed_filter = build_metadata_filter(category=category, model=None)
            for collection in sources:
                candidates.extend(
                    self._search_collection(
                        query=query,
                        collection=collection,
                        query_filter=relaxed_filter,
                        mode=mode,
                        prefetch_limit=10,
                    )
                )

        if not candidates:
            return []

        if rerank:
            scores = list(self.reranker.rerank(query, [c["text"] for c in candidates]))
            for candidate, score in zip(candidates, scores):
                candidate["rerank_score"] = float(score)
            candidates.sort(key=lambda c: c["rerank_score"], reverse=True)
        else:
            for candidate in candidates:
                candidate["rerank_score"] = candidate["retrieval_score"]
            candidates.sort(key=lambda c: c["retrieval_score"], reverse=True)

        return candidates[:top_k]


def search_support_knowledge(
    query: str,
    category: Optional[str] = None,
    model: Optional[str] = None,
    top_k: int = 3,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict]:
    """Entry point for the Planner Agent and MCP search_kb tool."""
    with HybridRetriever(db_path=db_path) as retriever:
        return retriever.retrieve(
            query=query,
            category=category,
            model=model,
            top_k=top_k,
        )


if __name__ == "__main__":
    client = QdrantClient(path=str(DEFAULT_DB_PATH))
    try:
        kb_count = ingest_kb_articles(client)
        case_count = ingest_resolved_cases(client)
        print(
            f"Indexed {kb_count} KB chunks into 'kb_articles' and {case_count} cases into 'resolved_cases'"
        )
    finally:
        client.close()

    hits = search_support_knowledge(
        query="MacBook Air M2 overheating after macOS update",
        category="thermal.overheating",
        model="MacBook Air M2",
    )
    for rank, h in enumerate(hits, 1):
        print(
            f"[{rank}] {h['id']} ({h['collection']}) | cat={h['category']} | model={h['model']} | score={h['rerank_score']:.4f}"
        )


def search_knowledge_base(
    query: str,
    category: str | None = None,
    model: str | None = None,
    top_k: int = 3,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict]:
    """MCP interface expected by mcp_server.search_kb (LSC-005)."""
    return search_support_knowledge(
        query=query,
        category=category,
        model=model,
        top_k=top_k,
        db_path=db_path,
    )
