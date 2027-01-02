"""Shared support conversation state and slot types (LSC-002).

Every agent node reads and writes this one LangGraph state. Add new fields here
rather than ad hoc in a node, so the trace stays consistent.
"""

from operator import add
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field, field_validator

UNKNOWN_SLOT_VALUE = "unknown"

# Pydantic types stored in the state; pass to the checkpointer serializer, e.g.
# SqliteSaver(conn, serde=JsonPlusSerializer(allowed_msgpack_modules=CHECKPOINT_ALLOWED_TYPES)).
CHECKPOINT_ALLOWED_TYPES: list[tuple[str, str]] = [("state", "Slot")]


class Slot(BaseModel):
    """One piece of diagnostic information the Dialog Manager tracks."""

    name: str = Field(min_length=1)
    value: str | None = None
    required: bool = True

    @field_validator("value")
    @classmethod
    def _blank_is_missing(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @property
    def filled(self) -> bool:
        """True once answered, including "unknown", so it is never asked again."""
        return self.value is not None


class SupportState(TypedDict, total=False):
    """One state object per chat thread, shared by every node in the graph."""

    messages: Annotated[list[AnyMessage], add_messages]  # short-term memory
    customer_id: str
    device: dict[str, Any]  # model, serial, os version (MCP / input guard)

    # Conversational agent (LSC-001 / LSC-008)
    category: str | None  # IssueCategory value, e.g. "thermal"
    intent: str  # e.g. "thermal.overheating"
    intent_confidence: float
    entities: dict[str, str]
    hardware_suspected: bool
    severity: Literal["low", "high", "critical"] | None

    # Dialog Manager (LSC-009)
    slots: list[Slot]  # built from the ontology slot schema
    probe_count: int  # hard cap 4, enforced in code
    next_question: str | None  # question the ask_probe node sends
    pending_slots: list[str]  # slots the last question asked for

    # Planner / Dispatch / guardrails
    retrieved: list[dict[str, Any]]  # KB + past cases, with ids
    plan: dict[str, Any] | None  # steps + citations
    dispatch_order: dict[str, Any] | None
    guard_flags: list[str]
    resolved: bool | None

    trace: Annotated[list[str], add]
    tool_call_count: int
    tool_result: dict[str, Any] | None

    # Keep all existing fields

    customer_id: str
    customer_context: dict

    summary: str
    summary_message_count: int
