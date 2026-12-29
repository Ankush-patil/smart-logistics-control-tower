import pytest
from agents.planner import (
    InsufficientEvidenceError,
    RetrievalError,
    build_search_query,
    format_evidence,
    retrieve_evidence,
    retrieve_required_evidence,
    validate_citations,
    validate_planner_input,
)


def test_valid_planner_input():
    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
    }

    assert validate_planner_input(state) is None


def test_missing_category():
    state = {
        "intent": "wifi_network.intermittent_connection",
    }

    with pytest.raises(ValueError, match="Planner requires a category"):
        validate_planner_input(state)


def test_missing_intent():
    state = {
        "category": "wifi_network",
    }

    with pytest.raises(ValueError, match="Planner requires an intent"):
        validate_planner_input(state)


def test_blank_category():
    state = {
        "category": "   ",
        "intent": "wifi_network.intermittent_connection",
    }

    with pytest.raises(ValueError, match="Planner requires a category"):
        validate_planner_input(state)

from agents.planner import PlannerResult, TroubleshootingStep
from pydantic import ValidationError


def test_valid_planner_result():
    result = PlannerResult(
        steps=[
            TroubleshootingStep(
                instruction="Check the Wi-Fi connection.",
                citation_ids=["KB-001"],
            )
        ]
    )

    assert len(result.steps) == 1
    assert result.steps[0].citation_ids == ["KB-001"]


def test_step_requires_citation():
    with pytest.raises(ValidationError):
        TroubleshootingStep(
            instruction="Check the Wi-Fi connection.",
            citation_ids=[],
        )


def test_plan_requires_steps():
    with pytest.raises(ValidationError):
        PlannerResult(steps=[])

from state import Slot


def test_build_search_query():
    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "slots": [
            Slot(name="model", value="Dell Latitude"),
            Slot(name="recent_change"),
        ],
    }

    query = build_search_query(state)

    assert "wifi_network" in query
    assert "Dell Latitude" in query
    assert "recent_change" not in query


def test_search_query_skips_unknown_slots():
    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "slots": [
            Slot(name="model", value="unknown"),
        ],
    }

    assert "unknown" not in build_search_query(state)




def test_retrieve_evidence():
    def fake_search(query, category, model, top_k):
        assert "wifi_network" in query
        assert category == "wifi_network"
        assert model == "Dell Latitude"
        assert top_k == 3

        return [
            {
                "id": "KB-001",
                "title": "Wi-Fi troubleshooting",
                "text": "Check network adapter settings.",
            }
        ]

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "entities": {"model": "Dell Latitude"},
    }

    evidence = retrieve_evidence(state, fake_search)

    assert len(evidence) == 1
    assert evidence[0]["id"] == "KB-001"




def test_format_evidence():
    evidence = [
        {
            "id": "KB-001",
            "title": "Wi-Fi troubleshooting",
            "text": "Check network adapter settings.",
        }
    ]

    result = format_evidence(evidence)

    assert "Source ID: KB-001" in result
    assert "Title: Wi-Fi troubleshooting" in result
    assert "Content: Check network adapter settings." in result


def test_format_empty_evidence():
    assert format_evidence([]) == "No supporting evidence retrieved."

from prompts import PLANNER_USER_PROMPT


def test_planner_prompt_includes_evidence():
    prompt = PLANNER_USER_PROMPT.format(
        issue_query="Wi-Fi disconnects",
        evidence="Source ID: KB-001",
    )

    assert "Wi-Fi disconnects" in prompt
    assert "Source ID: KB-001" in prompt


from agents.planner import (
    build_planner_chain,
)
from langchain_core.runnables import RunnableLambda


def test_build_planner_chain():
    class FakeModel:
        def with_structured_output(self, schema, **kwargs):
            assert schema is PlannerResult

            def respond(prompt):
                assert "Wi-Fi disconnects" in prompt.to_string()

                return PlannerResult(
                    steps=[
                        {
                            "instruction": "Check adapter settings.",
                            "citation_ids": ["KB-001"],
                        }
                    ]
                )

            return RunnableLambda(respond)

    chain = build_planner_chain(FakeModel())

    result = chain.invoke({
        "issue_query": "Wi-Fi disconnects",
        "evidence": "Source ID: KB-001",
    })

    assert isinstance(result, PlannerResult)
    assert result.steps[0].citation_ids == ["KB-001"]




def test_valid_citation():
    plan = PlannerResult(
        steps=[
            TroubleshootingStep(
                instruction="Check adapter settings.",
                citation_ids=["KB-001"],
            )
        ]
    )

    evidence = [{"id": "KB-001"}]

    assert validate_citations(plan, evidence) is None


def test_unknown_citation_is_rejected():
    plan = PlannerResult(
        steps=[
            TroubleshootingStep(
                instruction="Check adapter settings.",
                citation_ids=["KB-999"],
            )
        ]
    )

    evidence = [{"id": "KB-001"}]

    with pytest.raises(ValueError, match="Unknown citation ID: KB-999"):
        validate_citations(plan, evidence)

def test_retrieve_required_evidence_empty():
    def fake_search(**kwargs):
        return []

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
    }

    with pytest.raises(
        InsufficientEvidenceError,
        match="No supporting evidence",
    ):
        retrieve_required_evidence(state, fake_search)

def test_retrieve_required_evidence_failure():
    def fake_search(**kwargs):
        raise ConnectionError("Qdrant unavailable")

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
    }

    with pytest.raises(RetrievalError, match="Knowledge retrieval failed"):
        retrieve_required_evidence(state, fake_search)


from agents.planner import determine_fix_outcome


def test_fix_succeeded():
    assert determine_fix_outcome(True) == "close"


def test_fix_failed():
    assert determine_fix_outcome(False) == "dispatch"


def test_fix_pending():
    assert determine_fix_outcome(None) == "await_feedback"


from agents.planner import retrieve_budgeted_evidence


def test_retrieval_counts_tool_call():
    def fake_search(**kwargs):
        return [{"id": "KB-001", "text": "Check Wi-Fi settings."}]

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "tool_call_count": 9,
    }

    update = retrieve_budgeted_evidence(state, fake_search)

    assert update["tool_call_count"] == 10
    assert update["tool_result"]["status"] == "success"
    assert update["trace"] == ["planner:knowledge_search"]


def test_retrieval_blocked_at_limit():
    calls = []

    def fake_search(**kwargs):
        calls.append("executed")
        return [{"id": "KB-001"}]

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "tool_call_count": 10,
    }

    with pytest.raises(ValueError, match="Tool call limit reached"):
        retrieve_budgeted_evidence(state, fake_search)

    assert calls == []




def test_complete_planner_flow():
    def fake_search(**kwargs):
        return [
            {
                "id": "KB-001",
                "title": "Wi-Fi troubleshooting",
                "text": "Check the network adapter settings.",
            }
        ]

    def fake_llm(inputs):
        assert "KB-001" in inputs["evidence"]

        return PlannerResult(
            steps=[
                {
                    "instruction": "Check the network adapter settings.",
                    "citation_ids": ["KB-001"],
                }
            ]
        )

    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "tool_call_count": 0,
    }

    update = retrieve_budgeted_evidence(state, fake_search)
    assert update["tool_result"]["status"] == "success"

    evidence = update["tool_result"]["data"]

    chain = RunnableLambda(fake_llm)
    plan = chain.invoke({
        "issue_query": "Wi-Fi disconnects",
        "evidence": format_evidence(evidence),
    })

    validate_citations(plan, evidence)

    assert update["tool_call_count"] == 1
    assert plan.steps[0].citation_ids == ["KB-001"]