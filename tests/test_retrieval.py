"""Unit and integration tests for LSC-003 (KB/Case ingestion) and LSC-005 (Hybrid Retrieval)."""

import json
import sys
from pathlib import Path

import pytest
from qdrant_client import QdrantClient

APP_DIR = Path(__file__).resolve().parents[1] / "laptop-support"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ontology import IssueCategory  # noqa: E402
from retrieval import (  # noqa: E402
    HybridRetriever,
    ingest_kb_articles,
    ingest_resolved_cases,
    normalize_category,
    search_knowledge_base,
)
from seed_knowledge import CASES_FILE, generate_files  # noqa: E402

VALID_CATEGORIES = {cat.value for cat in IssueCategory}


@pytest.fixture(scope="module")
def retriever():
    generate_files()
    client = QdrantClient(":memory:")
    kb_count = ingest_kb_articles(client)
    case_count = ingest_resolved_cases(client)
    assert kb_count > 0
    assert case_count > 0

    hr = HybridRetriever(client=client)
    yield hr
    hr.close()
    client.close()


def test_resolved_cases_json_matches_ontology():
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    assert len(cases) >= 6
    for case in cases:
        assert case["category"] in VALID_CATEGORIES
        assert case["is_synthetic"] is True


def test_normalize_category():
    assert normalize_category("thermal.overheating") == IssueCategory.THERMAL.value
    assert normalize_category("wifi_network") == IssueCategory.WIFI_NETWORK.value
    assert (
        normalize_category("power_battery.no_power")
        == IssueCategory.POWER_BATTERY.value
    )
    assert normalize_category("invalid") is None


def test_hybrid_retrieval_top_3_and_metadata(retriever):
    results = retriever.retrieve(
        query="ApexBook Air M2 overheating after ApexOS 15.1 update THERMAL_INDEXING_SPIKE",
        category="thermal.overheating",
        model="ApexBook Air M2",
        top_k=3,
    )
    assert len(results) == 3
    for r in results:
        assert r["category"] == IssueCategory.THERMAL.value
        assert r["model"] in {"ApexBook Air M2", "All Models"}
        assert r["is_synthetic"] is True
    scores = [r["rerank_score"] for r in results]
    assert scores == sorted(scores, reverse=True)


def test_category_filter_isolates_wifi_network(retriever):
    results = retriever.retrieve(
        query="WLAN_DRIVER_TIMEOUT Wi-Fi keeps dropping after NexaOS 24.2 update",
        category=IssueCategory.WIFI_NETWORK.value,
        model="NexaBook Pro 14",
        top_k=3,
    )
    assert len(results) >= 1
    assert all(r["category"] == IssueCategory.WIFI_NETWORK.value for r in results)


def test_bm25_exact_telemetry_code_match(retriever):
    results = retriever.retrieve(
        query="THERMAL_INDEXING_SPIKE",
        category=IssueCategory.THERMAL.value,
        mode="bm25",
        rerank=False,
        top_k=2,
    )
    assert any(r["id"] in {"KB-001", "CASE-1001"} for r in results)


def test_mcp_search_knowledge_base_interface_exists():
    assert callable(search_knowledge_base)
