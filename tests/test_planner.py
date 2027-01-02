import pytest
from agents.planner import (
    InsufficientEvidenceError,
    RetrievalError,
    TroubleshootingStep,
    build_search_query,
    format_evidence,
    retrieve_evidence,
    retrieve_required_evidence,
    run_planner,
    validate_citations,
    validate_planner_input,
)
from state import Slot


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

from agents.planner import PlannerResult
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


def fake_search(**kwargs):
    return [
        {
            "id": "KB-001",
            "title": "Thermal troubleshooting",
            "text": "Check CPU usage.",
        }
    ]


class FakePlannerChain:
    def invoke(self, inputs):
        return PlannerResult(
            steps=[
                TroubleshootingStep(
                    instruction="Check CPU usage.",
                    citation_ids=["KB-001"],
                )
            ]
        )

def test_run_planner_returns_valid_plan():
    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "slots": [
            Slot(name="thermal_context", value="idle")
        ],
    }

    result = run_planner(
        state,
        fake_search,
        FakePlannerChain(),
    )

    assert result["retrieved"][0]["id"] == "KB-001"
    assert result["plan"]["steps"][0]["citation_ids"] == ["KB-001"]
    assert result["trace"] == ["planner"]




def test_validate_citations_rejects_unknown_id():
    evidence = [
        {"id": "KB-001"},
    ]

    plan = PlannerResult(
        steps=[
            TroubleshootingStep(
                instruction="Check CPU usage.",
                citation_ids=["KB-999"],
            )
        ]
    )

    with pytest.raises(ValueError, match="Unknown citation ID"):
        validate_citations(plan, evidence)




def test_run_planner_rejects_missing_evidence():
    def empty_search(**kwargs):
        return []

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
    }

    with pytest.raises(InsufficientEvidenceError):
        run_planner(state, empty_search, None)



def test_run_planner_handles_retrieval_failure():
    def failing_search(**kwargs):
        raise ConnectionError("Qdrant unavailable")

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
    }

    with pytest.raises(RetrievalError) as exc_info:
        run_planner(state, failing_search, None)

    assert isinstance(exc_info.value.__cause__, ConnectionError)

def test_run_planner_rejects_invalid_citation():
    def fake_search(**kwargs):
        return [
            {
                "id": "KB-001",
                "title": "Thermal troubleshooting",
                "text": "Check CPU usage.",
            }
        ]

    class FakeInvalidChain:
        def invoke(self, inputs):
            return PlannerResult(
                steps=[
                    TroubleshootingStep(
                        instruction="Check CPU usage.",
                        citation_ids=["KB-999"],
                    )
                ]
            )

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
    }

    with pytest.raises(ValueError, match="Unknown citation ID"):
        run_planner(state, fake_search, FakeInvalidChain())


from graph import route_entry


@pytest.mark.parametrize(
    "resolved, expected_route",
    [
        (True, "close"),
        (False, "dispatch"),
        (None, "dialog_manager"),
    ],
)
def test_route_entry_handles_feedback(resolved, expected_route):
    state = {
        "category": "wifi_network",
        "plan": {"steps": [{"instruction": "Check Wi-Fi settings."}]},
        "resolved": resolved,
    }

    assert route_entry(state) == expected_route

def test_route_entry_ignores_feedback_without_plan():
    state = {
        "category": "wifi_network",
        "resolved": False,
    }

    assert route_entry(state) == "dialog_manager"


from graph import build_graph
from langgraph.checkpoint.memory import InMemorySaver


def test_failed_fix_routes_to_dispatch():
    graph = build_graph(
        checkpointer=InMemorySaver(),
        planner_search_fn=fake_search,
        planner_chain=FakePlannerChain(),
    )

    config = {
        "configurable": {"thread_id": "feedback-test-001"}
    }

    # Turn 1: Generate a plan
    first = graph.invoke(
        {
            "category": "thermal",
            "intent": "thermal.overheating",
            "intent_confidence": 0.95,
            "hardware_suspected": False,
        },
        config=config,
    )

    assert first["plan"]["steps"]

    # Turn 2: Customer confirms the fix failed
    second = graph.invoke(
        {"resolved": False},
        config=config,
    )

    assert second["trace"][-1] == "dispatch"

from agents.planner import (
    PlannerResult,
    TroubleshootingStep,
    run_planner,
)


def test_planner_includes_customer_context():
    captured = {}

    def fake_search(**kwargs):
        return [
            {
                "id": "KB-001",
                "title": "Thermal troubleshooting",
                "text": "Check CPU usage.",
            }
        ]

    class FakePlannerChain:
        def invoke(self, inputs):
            captured.update(inputs)

            return PlannerResult(
                steps=[
                    TroubleshootingStep(
                        instruction="Check CPU usage.",
                        citation_ids=["KB-001"],
                    )
                ]
            )

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "customer_context": {
            "device_model": "NexaBook Pro 14",
            "previous_issue": "thermal",
            "resolution": "Cooling fan replaced",
        },
    }

    run_planner(state, fake_search, FakePlannerChain())

    assert "Cooling fan replaced" in captured["issue_query"]
    assert "NexaBook Pro 14" in captured["issue_query"]
    assert "thermal.overheating" in captured["issue_query"]

def test_planner_includes_conversation_summary():
    captured = {}

    def fake_search(**kwargs):
        return [
            {
                "id": "KB-001",
                "title": "Thermal troubleshooting",
                "text": "Check CPU usage.",
            }
        ]

    class FakePlannerChain:
        def invoke(self, inputs):
            captured.update(inputs)

            return PlannerResult(
                steps=[
                    TroubleshootingStep(
                        instruction="Check CPU usage.",
                        citation_ids=["KB-001"],
                    )
                ]
            )

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "summary": "The laptop overheats while charging.",
    }

    run_planner(state, fake_search, FakePlannerChain())

    assert "The laptop overheats while charging." in captured["issue_query"]