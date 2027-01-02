"""Troubleshooting and work-order planning agent."""
"""Planner Agent for evidence-based troubleshooting."""

from collections.abc import Callable

from pydantic import BaseModel, Field
from state import SupportState


from context_builder import (
    build_customer_context,
    build_conversation_summary,
)

def validate_planner_input(state: SupportState) -> None:
    """Validate the minimum information required by the Planner."""

    category = state.get("category")
    intent = state.get("intent")

    if not category or not category.strip():
        raise ValueError("Planner requires a category.")

    if not intent or not intent.strip():
        raise ValueError("Planner requires an intent.")




class TroubleshootingStep(BaseModel):
    instruction: str = Field(min_length=1)
    citation_ids: list[str] = Field(min_length=1)


class PlannerResult(BaseModel):
    steps: list[TroubleshootingStep] = Field(min_length=1)


def build_search_query(state: SupportState) -> str:
    """Build a query from the available diagnostic details."""
    validate_planner_input(state)

    parts = [
        state["category"],
        state["intent"],
    ]

    for slot in state.get("slots", []):
        if slot.filled and slot.value != "unknown":
            parts.append(f"{slot.name}: {slot.value}")

    return " ".join(parts)

def retrieve_evidence(
    state: SupportState,
    search_fn: Callable[..., list[dict]],
) -> list[dict]:
    """Retrieve knowledge relevant to the support case."""

    query = build_search_query(state)

    entities = state.get("entities") or {}
    model = entities.get("model")

    return search_fn(
        query=query,
        category=state["category"],
        model=model,
        top_k=3,
    )

def format_evidence(evidence: list[dict]) -> str:
    """Format retrieved passages for the Planner prompt."""

    if not evidence:
        return "No supporting evidence retrieved."

    passages = []

    for item in evidence:
        passage = (
            f"Source ID: {item['id']}\n"
            f"Title: {item['title']}\n"
            f"Content: {item['text']}"
        )

        passages.append(passage)

    return "\n\n".join(passages)

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT


def build_planner_chain(model: BaseChatModel):
    """Build a chain that returns a structured PlannerResult."""

    prompt = ChatPromptTemplate.from_messages([
        ("system", PLANNER_SYSTEM_PROMPT),
        ("human", PLANNER_USER_PROMPT),
    ])

    structured_model = model.with_structured_output(
        PlannerResult,
        method="function_calling",
        strict=False,
    )

    return prompt | structured_model

def validate_citations(
    plan: PlannerResult,
    evidence: list[dict],
) -> None:
    """Reject citations absent from the retrieved evidence."""

    valid_ids = {item["id"] for item in evidence}

    for step in plan.steps:
        for citation_id in step.citation_ids:
            if citation_id not in valid_ids:
                raise ValueError(
                    f"Unknown citation ID: {citation_id}"
                )

class InsufficientEvidenceError(ValueError):
    """No supporting evidence was retrieved."""


class RetrievalError(RuntimeError):
    """The knowledge search could not complete."""

def retrieve_required_evidence(
    state: SupportState,
    search_fn: Callable[..., list[dict]],
) -> list[dict]:
    """Retrieve evidence or report why planning cannot continue."""

    validate_planner_input(state)

    try:
        evidence = retrieve_evidence(state, search_fn)
    except Exception as exc:
        raise RetrievalError("Knowledge retrieval failed.") from exc

    if not evidence:
        raise InsufficientEvidenceError("No supporting evidence retrieved.")

    return evidence

from typing import Literal


def determine_fix_outcome(
    resolved: bool | None,
) -> Literal["close", "dispatch", "await_feedback"]:
    """Determine the next action from the confirmed fix outcome."""

    if resolved is True:
        return "close"

    if resolved is False:
        return "dispatch"

    return "await_feedback"

from tool_budget import execute_budgeted_tool


def retrieve_budgeted_evidence(
    state: SupportState,
    search_fn: Callable[..., list[dict]],
) -> dict:
    """Retrieve evidence within the tool-call budget."""
    validate_planner_input(state)

    update = execute_budgeted_tool(
        lambda: retrieve_required_evidence(state, search_fn),
        state.get("tool_call_count", 0),
    )

    return {
        **update,
        "trace": ["planner:knowledge_search"],
    }

def run_planner(state: SupportState, search_fn, chain) -> dict:
    """Retrieve evidence and generate a validated troubleshooting plan."""

    # 1. Retrieve supporting evidence
    evidence = retrieve_required_evidence(state, search_fn)

    # 2. Prepare prompt inputs
    issue_query = build_search_query(state)
    customer_context = build_customer_context(state)
    summary = build_conversation_summary(state)

    prompt_query = (
        f"Current issue: {issue_query}\n"
        f"Customer history:\n{customer_context}\n"
        f"\nConversation summary:\n{summary}"
    )
    formatted = format_evidence(evidence)

    # 3. Generate structured plan
    plan = chain.invoke({
    "issue_query": prompt_query,
    "evidence": formatted,
    })

    # 4. Validate citations
    validate_citations(plan, evidence)

    # 5. Return state update
    return {
        "retrieved": evidence,
        "plan": plan.model_dump(),
        "trace": ["planner"],
    }

def make_planner_node(search_fn, chain):
    def planner_node(state: SupportState) -> dict:
        return run_planner(state, search_fn, chain)

    return planner_node