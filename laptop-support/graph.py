"""LangGraph orchestration for the Laptop Support Copilot."""

from agents.conversational import classify_issue
from agents.dialog_manager import (
    ask_probe,
    make_dialog_manager_agent,
    route_after_dm,
)
from agents.planner import make_planner_node
from context_builder import make_summarization_node
from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, StateGraph
from memory import make_customer_memory_node
from state import SupportState
from tool_budget import execute_budgeted_tool


# 1. Entry routing

def route_entry(state: SupportState):
    """Choose the next node based on the current case state."""

    if state.get("plan"):
        if state.get("resolved") is False:
            return "dispatch"

        if state.get("resolved") is True:
            return "close"

    if state.get("category"):
        return "dialog_manager"

    return "classify"


# 2. Classification node

def make_classify_node(chain):
    """Create a classification node using the supplied chain."""

    def classify_node(state: SupportState) -> dict:
        messages = state.get("messages", [])

        customer_message = next(
            (
                message
                for message in reversed(messages)
                if isinstance(message, HumanMessage)
            ),
            None,
        )

        if customer_message is None:
            raise ValueError("Customer message is required.")

        if not isinstance(customer_message.content, str):
            raise ValueError("Customer message must contain text.")

        if chain is None:
            raise ValueError("Classification chain is required.")

        result = classify_issue(
            customer_message.content,
            chain,
        )

        return {
            "category": result.category.value,
            "intent": result.intent.value,
            "intent_confidence": result.confidence,
            "entities": result.entities.model_dump(
                exclude_none=True
            ),
            "hardware_suspected": result.hardware_suspected,
            "trace": ["classify"],
        }

    return classify_node


# 3. Fake Planner for testing

def fake_planner(state: SupportState) -> dict:
    """Return a simulated Planner result."""

    def fake_knowledge_search():
        return {"article_id": "KB-001"}

    tool_update = execute_budgeted_tool(
        fake_knowledge_search,
        state.get("tool_call_count", 0),
    )

    return {
        **tool_update,
        "plan": {
            "steps": ["Check the Wi-Fi connection."],
            "status": "prepared",
        },
        "trace": ["planner"],
    }


# 4. Fake Dispatch for testing

def fake_dispatch(state: SupportState) -> dict:
    """Return a simulated Dispatch result."""

    return {
        "dispatch_order": {
            "status": "prepared",
            "issue_category": state.get("category"),
        },
        "trace": ["dispatch"],
        "tool_call_count": state.get("tool_call_count", 0),
        "tool_result": state.get("tool_result"),
    }


# 5. Planner routing

def route_after_planner(state: SupportState):
    """Route failed fixes to Dispatch."""

    if state.get("resolved") is False:
        return "dispatch"

    return "end"


# 6. Build the graph

def build_graph(
    checkpointer=None,
    classification_chain=None,
    planner_search_fn=None,
    planner_chain=None,
    dispatch_node=None,
    customer_memory_path=None,
    summarize_fn=None,
    summary_limit=6,
):
    """Build and compile the support workflow."""

    builder = StateGraph(SupportState)

    # --------------------------------------------------
    # Register classification
    # --------------------------------------------------

    builder.add_node(
        "classify",
        make_classify_node(classification_chain),
    )

    # --------------------------------------------------
    # Register Dialog Manager
    # --------------------------------------------------

    dialog_manager = make_dialog_manager_agent()

    def traced_dialog_manager(state: SupportState) -> dict:
        update = dialog_manager(state)

        return {
            **update,
            "trace": ["dialog_manager"],
        }

    builder.add_node(
        "dialog_manager",
        traced_dialog_manager,
    )

    # --------------------------------------------------
    # Register follow-up question node
    # --------------------------------------------------

    def traced_ask_probe(state: SupportState) -> dict:
        update = ask_probe(state)

        return {
            **update,
            "trace": ["ask_probe"],
        }

    builder.add_node(
        "ask_probe",
        traced_ask_probe,
    )

    # --------------------------------------------------
    # Register Planner
    # --------------------------------------------------

    if planner_search_fn is not None and planner_chain is not None:
        builder.add_node(
            "planner",
            make_planner_node(
                planner_search_fn,
                planner_chain,
            ),
        )
    else:
        builder.add_node(
            "planner",
            fake_planner,
        )

    # --------------------------------------------------
    # Register Dispatch
    # --------------------------------------------------

    if dispatch_node is not None:
        builder.add_node(
            "dispatch",
            dispatch_node,
        )
    else:
        builder.add_node(
            "dispatch",
            fake_dispatch,
        )

    # --------------------------------------------------
    # Register customer memory
    # --------------------------------------------------

    if customer_memory_path is not None:
        builder.add_node(
            "customer_memory",
            make_customer_memory_node(
                customer_memory_path
            ),
        )

    # --------------------------------------------------
    # Register conversation summarization
    # --------------------------------------------------

    if summarize_fn is not None:
        builder.add_node(
            "summarize",
            make_summarization_node(
                summarize_fn,
                limit=summary_limit,
            ),
        )

    # --------------------------------------------------
    # Define entry routes
    # --------------------------------------------------

    entry_routes = {
        "classify": "classify",
        "dialog_manager": "dialog_manager",
        "dispatch": "dispatch",
        "close": END,
    }

    # --------------------------------------------------
    # Connect memory and summarization
    # --------------------------------------------------

    if summarize_fn is not None:

        builder.add_edge(
            START,
            "summarize",
        )

        if customer_memory_path is not None:

            builder.add_edge(
                "summarize",
                "customer_memory",
            )

        else:

            builder.add_conditional_edges(
                "summarize",
                route_entry,
                entry_routes,
            )

    elif customer_memory_path is not None:

        builder.add_edge(
            START,
            "customer_memory",
        )

    else:

        builder.add_conditional_edges(
            START,
            route_entry,
            entry_routes,
        )

    # --------------------------------------------------
    # Route after loading customer memory
    # --------------------------------------------------

    if customer_memory_path is not None:

        builder.add_conditional_edges(
            "customer_memory",
            route_entry,
            entry_routes,
        )

    # --------------------------------------------------
    # Classification to Dialog Manager
    # --------------------------------------------------

    builder.add_edge(
        "classify",
        "dialog_manager",
    )

    # --------------------------------------------------
    # Route after Dialog Manager
    # --------------------------------------------------

    builder.add_conditional_edges(
        "dialog_manager",
        route_after_dm,
        {
            "ask_probe": "ask_probe",
            "planner": "planner",
            "dispatch": "dispatch",
        },
    )

    # --------------------------------------------------
    # End turn after asking a question
    # --------------------------------------------------

    builder.add_edge(
        "ask_probe",
        END,
    )

    # --------------------------------------------------
    # Route after Planner
    # --------------------------------------------------

    builder.add_conditional_edges(
        "planner",
        route_after_planner,
        {
            "dispatch": "dispatch",
            "end": END,
        },
    )

    # --------------------------------------------------
    # End after Dispatch
    # --------------------------------------------------

    builder.add_edge(
        "dispatch",
        END,
    )

    # --------------------------------------------------
    # Compile graph
    # --------------------------------------------------

    return builder.compile(
        checkpointer=checkpointer,
    )