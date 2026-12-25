"""Dialog Manager agent for the Laptop Support Copilot (LSC-009).

Fills the slot schema for the detected issue, asks only for missing required
slots (at most two per question), and never asks more than four questions.
The LLM extracts slot values and phrases the question; plain code enforces the
rules, so the cap and "never re-ask" hold even when the LLM misbehaves.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable
from ontology import DialogDecision, SlotSpec, slot_schema_for
from prompts import DIALOG_MANAGER_SYSTEM_PROMPT
from pydantic import BaseModel
from state import UNKNOWN_SLOT_VALUE, Slot

MAX_PROBES = 4
CONFIDENCE_THRESHOLD = 0.85
MAX_SLOTS_PER_QUESTION = 2
HISTORY_MESSAGES = 6

DIALOG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", DIALOG_MANAGER_SYSTEM_PROMPT),
        (
            "human",
            "Category: {category}\n"
            "Intent: {intent}\n\n"
            "Slots:\n{slots}\n\n"
            "Previous question asked for: {pending_slots}\n\n"
            "Recent conversation:\n{history}\n\n"
            "Latest customer message:\n<customer_message>\n{message}\n</customer_message>",
        ),
    ]
)

DialogChain = Runnable[dict[str, str], DialogDecision]
Route = Literal["ask_probe", "planner", "dispatch"]


def build_dialog_chain(model: BaseChatModel) -> DialogChain:
    """Build the Dialog Manager chain using the supplied chat model."""

    structured_model = model.with_structured_output(
        DialogDecision,
        method="function_calling",
        strict=False,
    )

    return DIALOG_PROMPT | structured_model


# ---------------------------------------------------------------------------
# Slot handling (pure functions)
# ---------------------------------------------------------------------------

_DEVICE_KEYS = {"model": "model", "serial": "serial", "os_version": "os_version"}
_PLACEHOLDER = re.compile(r"\[[A-Z_]+\]")
_PINCODE = re.compile(r"(?<!\d)[1-9]\d{5}(?!\d)")
_DONT_KNOW = re.compile(
    r"\b(?:don'?t|do\s+not|dont)\s+know\b|\bnot\s+sure\b|\bno\s+idea\b|\bcan'?t\s+(?:check|find|see)\b|\bpata\s+nahi\b",
    re.IGNORECASE,
)
_SERVICE_MODES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "mail-in",
        re.compile(r"\bmail(?:-?in)?\b|\bcourier\b|\bship\b|\bpost\b", re.IGNORECASE),
    ),
    (
        "carry-in",
        re.compile(
            r"\bcarry-?in\b|\bservice\s+cent(?:er|re)\b|\bdrop(?:\s+it)?\s+(?:off|at)\b|\bwalk-?in\b|\bstore\b",
            re.IGNORECASE,
        ),
    ),
    (
        "onsite",
        re.compile(
            r"\bon-?site\b|\btechnician\b|\bhome\s+visit\b|\bvisit\b|\bcome\s+(?:home|over|to)\b",
            re.IGNORECASE,
        ),
    ),
)


def _category_of(state: Mapping[str, Any]) -> str | None:
    category = state.get("category")
    if category:
        return str(getattr(category, "value", category))
    intent = state.get("intent") or ""
    return intent.split(".", 1)[0] or None


def _hardware_route(state: Mapping[str, Any]) -> bool:
    # severity "high" (e.g. liquid spill) is a hardware case even if the classifier missed it.
    return bool(state.get("hardware_suspected")) or state.get("severity") in (
        "high",
        "critical",
    )


def _normalize_service_mode(value: str) -> str | None:
    return next(
        (mode for mode, pattern in _SERVICE_MODES if pattern.search(value)), None
    )


def clean_slot_value(name: str, value: str | None) -> str | None:
    """Validate one proposed slot value; returns None when it must be rejected."""
    if value is None:
        return None
    value = value.strip()
    if not value or _PLACEHOLDER.search(value):
        return None
    if value.lower() == UNKNOWN_SLOT_VALUE:
        return UNKNOWN_SLOT_VALUE
    if name == "pincode":
        match = _PINCODE.search(value)
        return match.group(0) if match else None
    if name == "service_mode":
        return _normalize_service_mode(value)
    return value


def build_slots(
    schema: Sequence[SlotSpec],
    existing: Sequence[Slot | Mapping[str, Any]] = (),
    entities: Mapping[str, str] | BaseModel | None = None,
    device: Mapping[str, Any] | None = None,
) -> list[Slot]:
    """Slots for the schema, keeping earlier answers, then classifier entities and device data."""
    known = {}
    for slot in existing:
        slot = slot if isinstance(slot, Slot) else Slot.model_validate(slot)
        if slot.filled:
            known[slot.name] = slot.value
    if isinstance(entities, BaseModel):
        entities = entities.model_dump(exclude_none=True)
    entities = {key.lower(): value for key, value in (entities or {}).items()}
    device = device or {}

    slots = []
    for spec in schema:
        value = known.get(spec.name)
        for alias in spec.entity_aliases:
            if value is None and entities.get(alias):
                value = clean_slot_value(spec.name, entities[alias])
        if (
            value is None
            and spec.name in _DEVICE_KEYS
            and device.get(_DEVICE_KEYS[spec.name])
        ):
            value = clean_slot_value(spec.name, str(device[_DEVICE_KEYS[spec.name]]))
        slots.append(Slot(name=spec.name, value=value, required=spec.required))
    return slots


def missing_required(slots: Sequence[Slot]) -> list[Slot]:
    return [slot for slot in slots if slot.required and not slot.filled]


def _set_value(slots: list[Slot], name: str, value: str | None) -> bool:
    value = clean_slot_value(name, value)
    if value is None:
        return False
    for index, slot in enumerate(slots):
        if slot.name == name:
            # Keep a real answer rather than overwrite it with "unknown".
            if value == UNKNOWN_SLOT_VALUE and slot.filled:
                return False
            slots[index] = slot.model_copy(update={"value": value})
            return True
    return False


def apply_rule_based_extraction(
    slots: list[Slot],
    message: str,
    pending_slots: Sequence[str] = (),
    llm_used: bool = False,
) -> None:
    """Deterministic extraction for structured slots (pincode, service mode, "don't know")."""
    missing = {slot.name for slot in slots if not slot.filled}
    if "pincode" in missing:
        match = _PINCODE.search(message)
        if match:
            _set_value(slots, "pincode", match.group(0))
    if "service_mode" in missing:
        mode = _normalize_service_mode(message)
        if mode:
            _set_value(slots, "service_mode", mode)
    # Without the LLM, a short "I don't know" answers the slots that were just asked.
    if not llm_used and _DONT_KNOW.search(message) and len(message.split()) <= 8:
        for name in pending_slots:
            if name in missing:
                _set_value(slots, name, UNKNOWN_SLOT_VALUE)
    # Without the LLM, keep the raw reply for the slots it answered, so they are not asked again.
    if not llm_used and message.strip():
        still_missing = {slot.name for slot in slots if not slot.filled}
        for name in pending_slots:
            if name in still_missing and name not in ("pincode", "service_mode"):
                _set_value(slots, name, message.strip())


def template_question(specs: Sequence[SlotSpec]) -> str:
    """Fallback question for up to two slots, from the schema wording."""
    questions = [spec.question for spec in specs[:MAX_SLOTS_PER_QUESTION]]
    if len(questions) == 1:
        return questions[0]
    second = questions[1][0].lower() + questions[1][1:]
    return f"{questions[0]} Also, {second}"


# ---------------------------------------------------------------------------
# Prompt inputs
# ---------------------------------------------------------------------------


def _text_of(message: BaseMessage) -> str:
    content = message.content
    if isinstance(content, str):
        return content
    return " ".join(
        part if isinstance(part, str) else part.get("text", "") for part in content
    ).strip()


def _latest_customer_message(
    messages: Sequence[BaseMessage],
) -> tuple[str, list[BaseMessage]]:
    for index in range(len(messages) - 1, -1, -1):
        if isinstance(messages[index], HumanMessage):
            return _text_of(messages[index]), list(messages[:index])
    return "", list(messages)


def _format_history(messages: Sequence[BaseMessage]) -> str:
    lines = []
    for message in messages[-HISTORY_MESSAGES:]:
        if isinstance(message, HumanMessage):
            lines.append(f"Customer: {_text_of(message)}")
        elif (
            isinstance(message, AIMessage)
            and not message.tool_calls
            and _text_of(message)
        ):
            lines.append(f"Assistant: {_text_of(message)}")
    return "\n".join(lines) or "(none)"


def _format_slots(slots: Sequence[Slot], specs: Mapping[str, SlotSpec]) -> str:
    lines = []
    for slot in slots:
        kind = "required" if slot.required else "optional"
        value = slot.value if slot.filled else "MISSING"
        lines.append(
            f"- {slot.name} ({kind}): {specs[slot.name].description} = {value}"
        )
    return "\n".join(lines)


def build_prompt_inputs(
    state: Mapping[str, Any],
    slots: Sequence[Slot],
    schema: Sequence[SlotSpec],
) -> dict[str, str]:
    message, earlier = _latest_customer_message(state.get("messages") or [])
    return {
        "category": _category_of(state) or "unknown",
        "intent": state.get("intent") or "unknown",
        "slots": _format_slots(slots, {spec.name: spec for spec in schema}),
        "pending_slots": ", ".join(state.get("pending_slots") or []) or "(none)",
        "history": _format_history(earlier),
        "message": message,
    }


# ---------------------------------------------------------------------------
# Agent step, graph nodes and router
# ---------------------------------------------------------------------------


def _valid_llm_question(
    decision: DialogDecision | None, missing_names: list[str]
) -> bool:
    if (
        decision is None
        or not (decision.question or "").strip()
        or not decision.asked_slots
    ):
        return False
    asked = decision.asked_slots
    return len(asked) <= MAX_SLOTS_PER_QUESTION and set(asked) <= set(missing_names)


def run_dialog_manager(
    state: Mapping[str, Any], chain: DialogChain | None = None
) -> dict[str, Any]:
    """One Dialog Manager step: update slots and decide the next question (if any)."""
    hardware = _hardware_route(state)
    schema = slot_schema_for(_category_of(state), hardware)
    slots = build_slots(
        schema, state.get("slots") or [], state.get("entities"), state.get("device")
    )
    update: dict[str, Any] = {
        "slots": slots,
        "next_question": None,
        "pending_slots": [],
    }

    # Critical safety cases (swollen battery, burning smell, ...) skip probing entirely.
    if state.get("severity") == "critical":
        return update

    inputs = build_prompt_inputs(state, slots, schema)
    decision: DialogDecision | None = None
    if chain is not None and inputs["message"]:
        try:
            decision = chain.invoke(inputs)
        except Exception:  # noqa: BLE001 - fall back to schema questions, never break the chat
            decision = None

    if decision is not None:
        for item in decision.filled_slots:
            _set_value(slots, item.name, item.value)
    apply_rule_based_extraction(
        slots, inputs["message"], state.get("pending_slots") or [], decision is not None
    )

    missing = missing_required(slots)
    probe_count = int(state.get("probe_count") or 0)
    confident = float(state.get("intent_confidence") or 0.0) >= CONFIDENCE_THRESHOLD
    if not missing or probe_count >= MAX_PROBES or (confident and not hardware):
        return update

    missing_names = [slot.name for slot in missing]
    if _valid_llm_question(decision, missing_names):
        update["next_question"] = decision.question.strip()
        update["pending_slots"] = list(decision.asked_slots)
    else:
        specs = {spec.name: spec for spec in schema}
        targets = [specs[name] for name in missing_names[:MAX_SLOTS_PER_QUESTION]]
        update["next_question"] = template_question(targets)
        update["pending_slots"] = [spec.name for spec in targets]
    return update


def make_dialog_manager_agent(
    chain: DialogChain | None = None,
) -> Callable[[Mapping[str, Any]], dict[str, Any]]:
    """Create the dialog_manager graph node; without a chain it uses schema questions only."""

    def dialog_manager_agent(state: Mapping[str, Any]) -> dict[str, Any]:
        return run_dialog_manager(state, chain)

    return dialog_manager_agent


def ask_probe(state: Mapping[str, Any]) -> dict[str, Any]:
    """Send the pending question to the customer and count it against the budget."""
    question = state.get("next_question")
    probe_count = int(state.get("probe_count") or 0)
    if not question or probe_count >= MAX_PROBES:
        return {"next_question": None}
    return {
        "messages": [AIMessage(content=question)],
        "probe_count": probe_count + 1,
        "next_question": None,
    }


def route_after_dm(state: Mapping[str, Any]) -> Route:
    """Router after dialog_manager: ask, or hand off to the Planner or Dispatch."""
    if state.get("severity") == "critical":
        return "dispatch"
    if state.get("next_question") and int(state.get("probe_count") or 0) < MAX_PROBES:
        return "ask_probe"
    return "dispatch" if _hardware_route(state) else "planner"
