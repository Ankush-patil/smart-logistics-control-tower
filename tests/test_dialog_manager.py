"""Tests for the Dialog Manager agent (LSC-009)."""

from typing import Any
from unittest.mock import Mock

import pytest
from agents.dialog_manager import (
    DIALOG_PROMPT,
    MAX_PROBES,
    ask_probe,
    build_dialog_chain,
    build_slots,
    clean_slot_value,
    make_dialog_manager_agent,
    route_after_dm,
    run_dialog_manager,
)
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_core.runnables import RunnableLambda
from langgraph.graph.message import add_messages
from ontology import (
    DISPATCH_SLOT_SCHEMA,
    GENERIC_SLOT_SCHEMA,
    SLOT_SCHEMAS,
    DialogDecision,
    ExtractedEntities,
    IssueCategory,
    SlotUpdate,
    slot_schema_for,
)
from prompts import DIALOG_MANAGER_SYSTEM_PROMPT
from state import UNKNOWN_SLOT_VALUE, Slot


def _state(
    message: str = "My laptop is overheating", **overrides: Any
) -> dict[str, Any]:
    state: dict[str, Any] = {
        "messages": [HumanMessage(message, id="h0")],
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.71,
        "entities": {},
        "hardware_suspected": False,
        "severity": None,
        "device": {},
        "slots": [],
        "probe_count": 0,
    }
    state.update(overrides)
    return state


def _fake_chain(
    *decisions: DialogDecision | Exception, calls: list | None = None
) -> RunnableLambda:
    queue = list(decisions)

    def run(inputs: dict[str, str]) -> DialogDecision:
        if calls is not None:
            calls.append(inputs)
        decision = queue.pop(0)
        if isinstance(decision, Exception):
            raise decision
        return decision

    return RunnableLambda(run)


def _values(slots: list[Slot]) -> dict[str, str | None]:
    return {slot.name: slot.value for slot in slots}


def _apply(state: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    merged = {**state, **update}
    if "messages" in update:
        merged["messages"] = add_messages(state["messages"], update["messages"])
    return merged


def _customer_says(state: dict[str, Any], text: str, turn: int) -> dict[str, Any]:
    return _apply(state, {"messages": [HumanMessage(text, id=f"h{turn}")]})


def _dm_turn(state: dict[str, Any], chain=None) -> tuple[dict[str, Any], str]:
    """dialog_manager -> route -> (ask_probe), like the graph does on one turn."""
    state = _apply(state, run_dialog_manager(state, chain))
    route = route_after_dm(state)
    if route == "ask_probe":
        state = _apply(state, ask_probe(state))
    return state, route


# --- prompt and chain --------------------------------------------------------------------------


def test_dialog_prompt_uses_system_prompt_and_wraps_customer_message() -> None:
    messages = DIALOG_PROMPT.format_messages(
        category="thermal",
        intent="thermal.overheating",
        slots="- when",
        pending_slots="(none)",
        history="(none)",
        message="it gets hot",
    )

    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == DIALOG_MANAGER_SYSTEM_PROMPT
    assert "<customer_message>\nit gets hot\n</customer_message>" in messages[1].content


def test_dialog_prompt_input_variables() -> None:
    assert set(DIALOG_PROMPT.input_variables) == {
        "category",
        "intent",
        "slots",
        "pending_slots",
        "history",
        "message",
    }


def test_build_dialog_chain_uses_structured_output() -> None:
    expected = DialogDecision(question="Which model is it?", asked_slots=["model"])
    fake_model = Mock(spec=BaseChatModel)
    fake_model.with_structured_output.return_value = RunnableLambda(
        lambda prompt: expected
    )

    chain = build_dialog_chain(fake_model)
    result = chain.invoke(
        {
            "category": "thermal",
            "intent": "thermal.overheating",
            "slots": "",
            "pending_slots": "",
            "history": "",
            "message": "hot",
        }
    )

    assert result == expected
    fake_model.with_structured_output.assert_called_once_with(
        DialogDecision,
        method="function_calling",
        strict=False,
    )


# --- slot schemas ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "schema", [*SLOT_SCHEMAS.values(), DISPATCH_SLOT_SCHEMA, GENERIC_SLOT_SCHEMA]
)
def test_schemas_have_unique_names_and_a_required_slot(schema) -> None:
    names = [spec.name for spec in schema]
    assert len(names) == len(set(names))
    assert any(spec.required for spec in schema)


def test_every_category_has_a_schema() -> None:
    assert set(SLOT_SCHEMAS) == set(IssueCategory)


@pytest.mark.parametrize(
    ("category", "hardware", "expected"),
    [
        ("thermal", False, SLOT_SCHEMAS[IssueCategory.THERMAL]),
        (IssueCategory.DISPLAY, False, SLOT_SCHEMAS[IssueCategory.DISPLAY]),
        ("thermal", True, DISPATCH_SLOT_SCHEMA),
        (None, False, GENERIC_SLOT_SCHEMA),
        ("not_a_category", False, GENERIC_SLOT_SCHEMA),
    ],
)
def test_slot_schema_for(category, hardware, expected) -> None:
    assert slot_schema_for(category, hardware) == expected


# --- slot building and validation --------------------------------------------------------------


def test_build_slots_prefills_from_entities_and_device_and_keeps_answers() -> None:
    slots = build_slots(
        SLOT_SCHEMAS[IssueCategory.THERMAL],
        existing=[Slot(name="when", value="idle")],
        entities={"Model": "MacBook Air M2", "activity": "video export"},
        device={"model": "ignored because entity wins"},
    )

    values = _values(slots)
    assert values["when"] == "idle"  # earlier answer beats the entity
    assert values["model"] == "MacBook Air M2"
    assert values["recent_change"] is None


def test_build_slots_accepts_classifier_extracted_entities_model() -> None:
    slots = build_slots(
        SLOT_SCHEMAS[IssueCategory.THERMAL],
        entities=ExtractedEntities(model="MacBook Air M2", activity="video export"),
    )

    values = _values(slots)
    assert values["model"] == "MacBook Air M2"
    assert values["when"] == "video export"


def test_build_slots_takes_serial_from_device_set_by_input_guard() -> None:
    slots = build_slots(DISPATCH_SLOT_SCHEMA, device={"serial": "C02XK1ABMD6T"})
    assert _values(slots)["serial"] == "C02XK1ABMD6T"


@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        ("serial", "[SERIAL]", None),
        ("model", "  ", None),
        ("model", "Unknown", UNKNOWN_SLOT_VALUE),
        ("pincode", "it's 560034", "560034"),
        ("pincode", "Koramangala", None),
        ("service_mode", "technician visit please", "onsite"),
        ("service_mode", "I'll drop it at the service centre", "carry-in"),
        ("service_mode", "courier it", "mail-in"),
        ("service_mode", "whatever", None),
    ],
)
def test_clean_slot_value(name, value, expected) -> None:
    assert clean_slot_value(name, value) == expected


# --- one Dialog Manager step -------------------------------------------------------------------


def test_first_turn_without_llm_asks_top_two_missing_slots() -> None:
    update = run_dialog_manager(_state())

    assert update["pending_slots"] == ["when", "model"]
    assert "hot mostly when idle" in update["next_question"]
    assert "laptop model" in update["next_question"]


def test_llm_extracts_slots_and_its_question_is_used() -> None:
    calls: list[dict[str, str]] = []
    chain = _fake_chain(
        DialogDecision(
            filled_slots=[
                SlotUpdate(name="when", value="idle"),
                SlotUpdate(name="model", value="MacBook Air M2"),
            ],
            question="Did anything change recently, like a macOS update?",
            asked_slots=["recent_change"],
        ),
        calls=calls,
    )

    update = run_dialog_manager(_state("MacBook Air M2, hot even when idle"), chain)

    assert _values(update["slots"])["when"] == "idle"
    assert (
        update["next_question"] == "Did anything change recently, like a macOS update?"
    )
    assert update["pending_slots"] == ["recent_change"]
    assert "when (required)" in calls[0]["slots"] and "MISSING" in calls[0]["slots"]
    assert calls[0]["message"] == "MacBook Air M2, hot even when idle"


@pytest.mark.parametrize(
    "decision",
    [
        DialogDecision(
            question="Which model is it?",
            asked_slots=["when", "model", "recent_change"],
        ),  # >2 slots
        DialogDecision(
            question="Which surface?", asked_slots=["surface"]
        ),  # optional slot
        DialogDecision(
            question="What's your blood group?", asked_slots=["blood_group"]
        ),  # unknown slot
        DialogDecision(question="Which model?", asked_slots=[]),  # unverifiable
        DialogDecision(question="  ", asked_slots=["when"]),  # empty
        DialogDecision(question=None, asked_slots=[]),  # LLM thinks nothing is missing
        ValueError("malformed output"),  # LLM failure
    ],
)
def test_invalid_llm_question_falls_back_to_schema_question(decision) -> None:
    update = run_dialog_manager(_state(), _fake_chain(decision))

    assert update["pending_slots"] == ["when", "model"]
    assert update["next_question"].startswith("Does it get hot mostly")


def test_filled_slots_are_never_asked_again() -> None:
    chain = _fake_chain(
        DialogDecision(question="Which model is it?", asked_slots=["model"])
    )
    state = _state(
        slots=[Slot(name="when", value="idle"), Slot(name="model", value="XPS 13")]
    )

    update = run_dialog_manager(state, chain)

    assert update["pending_slots"] == ["recent_change"]
    assert "model" not in update["next_question"].lower()


def test_llm_cannot_invent_slots_or_copy_masked_placeholders() -> None:
    chain = _fake_chain(
        DialogDecision(
            filled_slots=[
                SlotUpdate(name="blood_group", value="O+"),
                SlotUpdate(name="model", value="[SERIAL]"),
            ]
        )
    )

    update = run_dialog_manager(_state(), chain)

    assert "blood_group" not in _values(update["slots"])
    assert _values(update["slots"])["model"] is None


def test_customer_correction_overwrites_but_unknown_does_not() -> None:
    chain = _fake_chain(
        DialogDecision(
            filled_slots=[
                SlotUpdate(name="model", value="MacBook Pro 14"),
                SlotUpdate(name="when", value="unknown"),
            ]
        )
    )
    state = _state(
        slots=[Slot(name="when", value="idle"), Slot(name="model", value="MacBook Air")]
    )

    values = _values(run_dialog_manager(state, chain)["slots"])

    assert values["model"] == "MacBook Pro 14"
    assert values["when"] == "idle"


def test_dont_know_marks_pending_slots_unknown_without_llm() -> None:
    state = _state(
        "not sure, sorry",
        pending_slots=["recent_change"],
        slots=[Slot(name="when", value="idle"), Slot(name="model", value="Air M2")],
    )

    update = run_dialog_manager(state)

    assert _values(update["slots"])["recent_change"] == UNKNOWN_SLOT_VALUE
    assert update["next_question"] is None


def test_high_confidence_software_issue_skips_probing() -> None:
    state = _state(intent_confidence=0.92)

    update = run_dialog_manager(state, _fake_chain(DialogDecision()))

    assert update["next_question"] is None
    assert route_after_dm(_apply(state, update)) == "planner"


def test_hardware_route_ignores_confidence_and_uses_dispatch_schema() -> None:
    state = _state(
        "Spilled coffee, now it won't turn on",
        intent_confidence=0.95,
        hardware_suspected=True,
        severity="high",
        entities={"damage_type": "liquid spill"},
    )

    update = run_dialog_manager(state)

    assert [slot.name for slot in update["slots"]] == [
        spec.name for spec in DISPATCH_SLOT_SCHEMA
    ]
    assert _values(update["slots"])["damage_type"] == "liquid spill"
    assert update["pending_slots"] == ["serial", "pincode"]


def test_switching_to_hardware_keeps_matching_answers() -> None:
    state = _state(
        hardware_suspected=True,
        slots=[
            Slot(name="model", value="Air M2"),
            Slot(name="serial", value="C02XK1ABMD6T"),
        ],
    )

    values = _values(run_dialog_manager(state)["slots"])

    assert values["serial"] == "C02XK1ABMD6T"
    assert "model" not in values


def test_category_change_keeps_shared_slots() -> None:
    state = _state(
        category="display",
        slots=[
            Slot(name="when", value="after sleep"),
            Slot(name="recent_change", value="update"),
        ],
    )

    values = _values(run_dialog_manager(state)["slots"])

    assert values["when"] == "after sleep"
    assert "recent_change" not in values


def test_critical_severity_skips_probing_and_llm() -> None:
    calls: list = []
    state = _state(
        "my battery is swollen", severity="critical", hardware_suspected=False
    )

    update = run_dialog_manager(state, _fake_chain(calls=calls))

    assert update["next_question"] is None
    assert calls == []
    assert [slot.name for slot in update["slots"]] == [
        spec.name for spec in DISPATCH_SLOT_SCHEMA
    ]
    assert route_after_dm(_apply(state, update)) == "dispatch"


def test_no_question_once_probe_budget_is_used() -> None:
    update = run_dialog_manager(_state(probe_count=MAX_PROBES))
    assert update["next_question"] is None


def test_unknown_category_uses_generic_schema() -> None:
    update = run_dialog_manager(
        _state("it's broken", category=None, intent="", intent_confidence=0.3)
    )
    assert update["pending_slots"] == ["symptom_details", "model"]


def test_node_factory_uses_the_chain() -> None:
    node = make_dialog_manager_agent(
        _fake_chain(DialogDecision(question="Which model?", asked_slots=["model"]))
    )
    assert node(_state())["next_question"] == "Which model?"


# --- ask_probe and routing ---------------------------------------------------------------------


def test_ask_probe_sends_question_and_counts_it() -> None:
    update = ask_probe(_state(next_question="Which model is it?", probe_count=1))

    assert update["probe_count"] == 2
    assert update["next_question"] is None
    assert isinstance(update["messages"][0], AIMessage)
    assert update["messages"][0].content == "Which model is it?"


def test_ask_probe_never_exceeds_the_cap() -> None:
    update = ask_probe(_state(next_question="One more?", probe_count=MAX_PROBES))
    assert "messages" not in update


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"next_question": "Q?", "probe_count": 0}, "ask_probe"),
        ({"next_question": "Q?", "probe_count": MAX_PROBES}, "planner"),
        ({"next_question": None}, "planner"),
        ({"next_question": None, "hardware_suspected": True}, "dispatch"),
        ({"next_question": "Q?", "severity": "critical"}, "dispatch"),
        ({"next_question": "Serial?", "severity": "high"}, "ask_probe"),
        ({"next_question": None, "severity": "high"}, "dispatch"),
    ],
)
def test_route_after_dm(overrides, expected) -> None:
    assert route_after_dm(_state(**overrides)) == expected


def test_high_severity_spill_collects_dispatch_slots() -> None:
    state = _state("I spilled coffee on it", severity="high", hardware_suspected=False)

    update = run_dialog_manager(state)

    assert {slot.name for slot in update["slots"]} >= {"serial", "pincode"}
    assert update["next_question"]


# --- multi-turn conversations (architecture demo scripts) --------------------------------------


def test_overheating_conversation_two_probes_then_planner() -> None:
    chain = _fake_chain(
        DialogDecision(
            question="Does it get hot when idle or under load? Which MacBook is it?",
            asked_slots=["when", "model"],
        ),
        DialogDecision(
            filled_slots=[
                SlotUpdate(name="model", value="MacBook Air M2"),
                SlotUpdate(name="when", value="idle"),
            ],
            question="Did anything change about a week ago?",
            asked_slots=["recent_change"],
        ),
        DialogDecision(
            filled_slots=[SlotUpdate(name="recent_change", value="macOS update")]
        ),
    )
    state = _state()

    state, route = _dm_turn(state, chain)
    assert (route, state["probe_count"]) == ("ask_probe", 1)

    state = _customer_says(
        state, "MacBook Air M2, gets hot even when idle since last week", 1
    )
    state, route = _dm_turn(state, chain)
    assert (route, state["probe_count"]) == ("ask_probe", 2)

    state = _customer_says(state, "yes I updated macOS", 2)
    state, route = _dm_turn(state, chain)
    assert (route, state["probe_count"]) == ("planner", 2)
    assert _values(state["slots"]) == {
        "when": "idle",
        "model": "MacBook Air M2",
        "recent_change": "macOS update",
        "fan_noise": None,
        "surface": None,
    }


def test_coffee_spill_conversation_reaches_dispatch_without_llm() -> None:
    state = _state(
        "I spilled coffee on my MacBook Pro and now it won't turn on",
        category="power_battery",
        intent="power_battery.no_power",
        intent_confidence=0.88,
        hardware_suspected=True,
        severity="high",
        entities={"damage_type": "liquid spill"},
    )

    state, route = _dm_turn(state)
    assert route == "ask_probe" and state["pending_slots"] == ["serial", "pincode"]

    # The input guard masked the serial and stored the raw value in device["serial"].
    state = _apply(
        _customer_says(state, "[SERIAL]", 1), {"device": {"serial": "C02XK1ABMD6T"}}
    )
    state, route = _dm_turn(state)
    assert route == "ask_probe" and state["pending_slots"] == [
        "pincode",
        "service_mode",
    ]

    state = _customer_says(state, "560034, technician visit please", 2)
    state, route = _dm_turn(state)

    assert (route, state["probe_count"]) == ("dispatch", 2)
    assert _values(state["slots"]) == {
        "serial": "C02XK1ABMD6T",
        "damage_type": "liquid spill",
        "pincode": "560034",
        "service_mode": "onsite",
        "preferred_slot": None,
    }


def test_without_llm_a_reply_fills_the_slots_it_answered() -> None:
    state = _state(
        "MacBook Air M2, hot even when idle", pending_slots=["when", "model"]
    )

    update = run_dialog_manager(state)

    assert _values(update["slots"])["model"] == "MacBook Air M2, hot even when idle"
    assert update["pending_slots"] == ["recent_change"]


def test_unhelpful_customer_is_never_asked_more_than_four_questions() -> None:
    chain = _fake_chain(*[DialogDecision() for _ in range(7)])  # LLM extracts nothing
    state = _state(intent_confidence=0.2)
    routes = []
    for turn in range(1, 8):
        state, route = _dm_turn(state, chain)
        routes.append(route)
        state = _customer_says(state, "hmm", turn)

    assert state["probe_count"] == MAX_PROBES
    assert routes == ["ask_probe"] * MAX_PROBES + ["planner"] * 3
    asked = [m.content for m in state["messages"] if isinstance(m, AIMessage)]
    assert len(asked) == MAX_PROBES
