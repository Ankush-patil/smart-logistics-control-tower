"""Tests for the shared support state (LSC-002)."""

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph.message import add_messages
from pydantic import ValidationError
from state import UNKNOWN_SLOT_VALUE, Slot, SupportState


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
