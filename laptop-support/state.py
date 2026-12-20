"""Shared support conversation state and slot types."""

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel


class Slot(BaseModel):
    """A support detail that may need to be collected from the customer."""

    name: str
    value: str | None = None
    required: bool = True


class SupportState(TypedDict, total=False):
    """Partial shared state for one support conversation."""

    messages: Annotated[list[AnyMessage], add_messages]
    intent: str
    intent_confidence: float
    hardware_suspected: bool
    severity: Literal["low", "high", "critical"]
    slots: list[Slot]
    probe_count: int
