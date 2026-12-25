"""Tests for the shared support state (LSC-002)."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import ValidationError
from state import CHECKPOINT_ALLOWED_TYPES, UNKNOWN_SLOT_VALUE, Slot, SupportState


def test_slot_defaults_to_missing_and_required() -> None:
    slot = Slot(name="model")

    assert slot.value is None
    assert slot.required is True
    assert slot.filled is False


@pytest.mark.parametrize("value", ["", "   ", "\n"])
def test_blank_slot_value_counts_as_missing(value: str) -> None:
    assert Slot(name="model", value=value).filled is False


def test_unknown_answer_counts_as_filled() -> None:
    slot = Slot(name="model", value=UNKNOWN_SLOT_VALUE)

    assert slot.filled is True


def test_slot_requires_a_name() -> None:
    with pytest.raises(ValidationError):
        Slot(name="")


def test_slots_survive_a_checkpoint_round_trip(
    caplog: pytest.LogCaptureFixture,
) -> None:
    serde = JsonPlusSerializer(allowed_msgpack_modules=CHECKPOINT_ALLOWED_TYPES)
    graph = StateGraph(SupportState)
    graph.add_node(
        "fill", lambda state: {"slots": [Slot(name="model", value="Air M2")]}
    )
    graph.add_edge(START, "fill")
    graph.add_edge("fill", END)
    app = graph.compile(checkpointer=InMemorySaver(serde=serde))
    config = {"configurable": {"thread_id": "t1"}}

    app.invoke({"messages": [HumanMessage("hi")]}, config)
    slots = app.get_state(config).values["slots"]

    assert slots == [Slot(name="model", value="Air M2")]
    assert "unregistered type" not in caplog.text


def test_state_before_and_after_a_customer_answer() -> None:
    before: SupportState = {
        "messages": [HumanMessage("My laptop is overheating", id="h1")],
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.71,
        "slots": [Slot(name="when"), Slot(name="model")],
        "probe_count": 0,
    }

    after: SupportState = {
        **before,
        "messages": add_messages(
            before["messages"],
            [
                AIMessage("When does it get hot?", id="a1"),
                HumanMessage("when idle", id="h2"),
            ],
        ),
        "slots": [Slot(name="when", value="idle"), Slot(name="model")],
        "probe_count": 1,
    }

    assert [m.id for m in after["messages"]] == ["h1", "a1", "h2"]
    assert [slot.filled for slot in after["slots"]] == [True, False]
    assert before["slots"][0].filled is False


def test_support_state_appends_messages_across_graph_nodes() -> None:
    def respond(_: SupportState) -> dict[str, list[AIMessage]]:
        return {"messages": [AIMessage(content="How can I help?")]}

    graph = StateGraph(SupportState)
    graph.add_node("respond", respond)
    graph.add_edge(START, "respond")
    graph.add_edge("respond", END)

    result = graph.compile().invoke(
        {"messages": [HumanMessage(content="My laptop is hot")]}
    )

    assert [message.content for message in result["messages"]] == [
        "My laptop is hot",
        "How can I help?",
    ]
