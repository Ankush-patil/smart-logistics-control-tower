import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from state import SupportState
from tool_budget import execute_budgeted_tool, reserve_tool_call


def test_reserve_first_tool_call():
    assert reserve_tool_call(0) == 1


def test_reserve_tenth_tool_call():
    assert reserve_tool_call(9) == 10


def test_reject_tool_call_after_limit():
    with pytest.raises(ValueError, match="Tool call limit reached"):
        reserve_tool_call(10)


def test_execute_tool_within_budget():
    def fake_warranty_tool():
        return {"warranty_active": True}

    update = execute_budgeted_tool(
        fake_warranty_tool,
        tool_call_count=0,
    )

    assert update["tool_call_count"] == 1
    assert update["tool_result"]["status"] == "success"
    assert update["tool_result"]["data"]["warranty_active"] is True


def test_tool_not_executed_after_limit():
    calls = []

    def fake_warranty_tool():
        calls.append("executed")
        return {"warranty_active": True}

    with pytest.raises(ValueError, match="Tool call limit reached"):
        execute_budgeted_tool(
            fake_warranty_tool,
            tool_call_count=10,
        )

    assert calls == []


def test_tool_budget_persists_across_invocations():
    calls = []

    def fake_tool():
        calls.append("executed")
        return {"warranty_active": True}

    def tool_node(state: SupportState):
        return execute_budgeted_tool(
            fake_tool,
            state.get("tool_call_count", 0),
        )

    builder = StateGraph(SupportState)
    builder.add_node("tool", tool_node)
    builder.add_edge(START, "tool")
    builder.add_edge("tool", END)

    graph = builder.compile(checkpointer=InMemorySaver())

    config = {"configurable": {"thread_id": "tool-test-001"}}

    # Simulate nine previous tool calls.
    result = graph.invoke(
        {"category": "thermal", "tool_call_count": 9},
        config=config,
    )

    assert result["tool_call_count"] == 10

    # The checkpoint supplies the previous count.
    with pytest.raises(ValueError, match="Tool call limit reached"):
        graph.invoke(
            {"category": "thermal"},
            config=config,
        )

    assert len(calls) == 1
