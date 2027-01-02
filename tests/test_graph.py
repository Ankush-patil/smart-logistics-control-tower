import pytest
from agents.dialog_manager import run_dialog_manager
from graph import build_graph, make_classify_node
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from ontology import ClassificationResult


def test_graph_preserves_state():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "thermal",
            "intent_confidence": 0.90,
            "hardware_suspected": False,
            "probe_count": 2,
        }
    )

    assert result["category"] == "thermal"
    assert result["probe_count"] == 2


def test_dialog_manager_node():
    state = {
        "category": "wifi_network",
        "intent": "wifi_network.intermittent_connection",
        "intent_confidence": 0.5,
        "hardware_suspected": False,
        "probe_count": 0,
        "messages": [HumanMessage(content="My laptop keeps losing Wi-Fi.")],
    }

    result = run_dialog_manager(state)

    assert result["slots"]
    assert result["next_question"] is not None
    assert result["pending_slots"]


def test_graph_asks_probe():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.5,
            "hardware_suspected": False,
            "probe_count": 0,
            "messages": [HumanMessage(content="My laptop keeps losing Wi-Fi.")],
        }
    )

    assert result["category"] == "wifi_network"
    assert result["slots"]
    assert result["pending_slots"]
    assert result["probe_count"] == 1
    assert result["next_question"] is None
    assert result["trace"][-1] == "ask_probe"

    assert len(result["messages"]) == 2
    assert isinstance(result["messages"][0], HumanMessage)
    assert isinstance(result["messages"][1], AIMessage)


def test_graph_remembers_conversation():
    memory = InMemorySaver()
    graph = build_graph(checkpointer=memory)

    config = {"configurable": {"thread_id": "customer-001"}}

    graph.invoke(
        {
            "category": "thermal",
            "severity": "critical",
            "probe_count": 0,
            "messages": [HumanMessage(content="My laptop is overheating.")],
        },
        config=config,
    )

    result = graph.invoke(
        {
            "messages": [HumanMessage(content="The laptop is Dell.")],
        },
        config=config,
    )

    assert result["category"] == "thermal"
    assert result["probe_count"] == 0
    assert len(result["messages"]) == 2
    assert result["messages"][0].content == "My laptop is overheating."
    assert result["messages"][1].content == "The laptop is Dell."


def test_graph_keeps_threads_separate():
    graph = build_graph(checkpointer=InMemorySaver())

    config_1 = {"configurable": {"thread_id": "thread-001"}}
    config_2 = {"configurable": {"thread_id": "thread-002"}}

    graph.invoke(
        {"category": "thermal", "severity": "critical"},
        config=config_1,
    )

    graph.invoke(
        {"category": "wifi_network", "severity": "critical"},
        config=config_2,
    )

    state_1 = graph.get_state(config_1).values
    state_2 = graph.get_state(config_2).values

    assert state_1["category"] == "thermal"
    assert state_2["category"] == "wifi_network"


def test_graph_processes_customer_reply():
    graph = build_graph(checkpointer=InMemorySaver())

    config = {"configurable": {"thread_id": "wifi-case-001"}}

    first = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.5,
            "hardware_suspected": False,
            "probe_count": 0,
            "messages": [HumanMessage(content="My laptop keeps losing Wi-Fi.")],
        },
        config=config,
    )

    pending = set(first["pending_slots"])

    assert pending
    assert first["probe_count"] == 1

    second = graph.invoke(
        {"messages": [HumanMessage(content="Only on my home Wi-Fi.")]},
        config=config,
    )

    assert second["category"] == "wifi_network"

    assert any(slot.name in pending and slot.filled for slot in second["slots"])


def test_graph_stops_probing_at_limit():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.5,
            "hardware_suspected": False,
            "probe_count": 4,
            "messages": [HumanMessage(content="My Wi-Fi keeps disconnecting.")],
        }
    )

    assert result["probe_count"] == 4
    assert result["next_question"] is None
    assert len(result["messages"]) == 1


def test_classify_node():
    def fake_classification(inputs):
        assert inputs["message"] == "My laptop overheats."

        return ClassificationResult(
            category="thermal",
            intent="thermal.overheating",
            symptoms=["overheating_at_idle"],
            entities={"model": "Dell"},
            confidence=0.92,
            hardware_suspected=False,
        )

    chain = RunnableLambda(fake_classification)
    node = make_classify_node(chain)

    state = {"messages": [HumanMessage(content="My laptop overheats.")]}

    update = node(state)

    assert update["category"] == "thermal"
    assert update["intent"] == "thermal.overheating"
    assert update["intent_confidence"] == 0.92
    assert update["entities"]["model"] == "Dell"
    assert update["hardware_suspected"] is False


def test_graph_classifies_new_case():
    def fake_classification(inputs):
        assert inputs["message"] == "My laptop overheats."

        return ClassificationResult(
            category="thermal",
            intent="thermal.overheating",
            symptoms=["overheating_at_idle"],
            entities={"model": "Dell"},
            confidence=0.92,
            hardware_suspected=False,
        )

    chain = RunnableLambda(fake_classification)

    graph = build_graph(classification_chain=chain)

    result = graph.invoke(
        {
            "messages": [HumanMessage(content="My laptop overheats.")],
        }
    )

    assert result["category"] == "thermal"
    assert result["intent"] == "thermal.overheating"
    assert result["intent_confidence"] == 0.92
    assert result["entities"]["model"] == "Dell"
    assert result["slots"]
    assert result["trace"][:2] == [
        "classify",
        "dialog_manager",
    ]


def test_follow_up_skips_classification():
    calls = []

    def fake_classification(inputs):
        calls.append(inputs["message"])

        return ClassificationResult(
            category="wifi_network",
            intent="wifi_network.intermittent_connection",
            symptoms=["intermittent_wifi_disconnects"],
            entities={"model": "Dell"},
            confidence=0.5,
            hardware_suspected=False,
        )

    graph = build_graph(
        checkpointer=InMemorySaver(),
        classification_chain=RunnableLambda(fake_classification),
    )

    config = {"configurable": {"thread_id": "wifi-002"}}

    graph.invoke(
        {"messages": [HumanMessage(content="My Wi-Fi keeps disconnecting.")]},
        config=config,
    )

    result = graph.invoke(
        {"messages": [HumanMessage(content="Only at home.")]},
        config=config,
    )

    assert result["category"] == "wifi_network"
    assert len(calls) == 1
    assert calls[0] == "My Wi-Fi keeps disconnecting."


def test_graph_routes_to_planner():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.9,
            "hardware_suspected": False,
            "probe_count": 0,
            "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
        }
    )

    assert result["category"] == "wifi_network"
    assert result["plan"]["status"] == "prepared"
    assert result["plan"]["steps"]
    assert result["probe_count"] == 0


def test_graph_routes_to_dispatch():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "power_battery",
            "intent": "power_battery.battery_swelling",
            "intent_confidence": 0.95,
            "hardware_suspected": True,
            "severity": "critical",
            "probe_count": 0,
            "messages": [HumanMessage(content="My laptop battery is swollen.")],
        }
    )

    assert result["dispatch_order"]["status"] == "prepared"
    assert result["dispatch_order"]["issue_category"] == "power_battery"
    assert result["probe_count"] == 0
    assert not result.get("plan")


def test_failed_fix_routes_to_dispatch():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.9,
            "hardware_suspected": False,
            "probe_count": 0,
            "resolved": False,
            "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
        }
    )

    assert result["plan"]["status"] == "prepared"
    assert result["dispatch_order"]["status"] == "prepared"
    assert result["resolved"] is False
    assert result["trace"][-2:] == ["planner", "dispatch"]


def test_resolved_fix_skips_dispatch():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.9,
            "hardware_suspected": False,
            "probe_count": 0,
            "resolved": True,
            "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
        }
    )

    assert result["plan"]["status"] == "prepared"
    assert result["resolved"] is True
    assert result.get("dispatch_order") is None


def test_planner_records_trace():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.9,
            "hardware_suspected": False,
            "probe_count": 0,
            "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
        }
    )

    assert "planner" in result["trace"]
    assert result["plan"]["status"] == "prepared"


def test_failed_fix_complete_trace():
    def fake_classification(inputs):
        return ClassificationResult(
            category="wifi_network",
            intent="wifi_network.intermittent_connection",
            symptoms=["intermittent_wifi_disconnects"],
            entities={"model": "Dell"},
            confidence=0.9,
            hardware_suspected=False,
        )

    graph = build_graph(
        classification_chain=RunnableLambda(fake_classification),
    )

    result = graph.invoke(
        {
            "messages": [HumanMessage(content="My Wi-Fi keeps disconnecting.")],
            "resolved": False,
        }
    )

    assert result["trace"] == [
        "classify",
        "dialog_manager",
        "planner",
        "dispatch",
    ]


def test_planner_counts_tool_call():
    graph = build_graph()

    result = graph.invoke(
        {
            "category": "wifi_network",
            "intent": "wifi_network.intermittent_connection",
            "intent_confidence": 0.9,
            "hardware_suspected": False,
            "tool_call_count": 9,
            "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
        }
    )

    assert result["tool_call_count"] == 10
    assert result["tool_result"]["status"] == "success"
    assert result["plan"]["status"] == "prepared"


def test_planner_blocks_tool_call_at_limit():
    graph = build_graph()

    with pytest.raises(ValueError, match="Tool call limit reached"):
        graph.invoke(
            {
                "category": "wifi_network",
                "intent": "wifi_network.intermittent_connection",
                "intent_confidence": 0.9,
                "hardware_suspected": False,
                "tool_call_count": 10,
                "messages": [HumanMessage(content="My Wi-Fi disconnects.")],
            }
        )
def test_graph_executes_injected_dispatch_node():
    def test_dispatch_node(state):
        return {
            "dispatch_order": {"status": "prepared"},
            "trace": ["real_dispatch"],
        }

    graph = build_graph(dispatch_node=test_dispatch_node)

    result = graph.invoke({
    "category": "thermal",
    "intent": "thermal.overheating",
    "intent_confidence": 0.95,
    "hardware_suspected": True,
    "severity": "critical",})

    assert result["dispatch_order"]["status"] == "prepared"
    assert "real_dispatch" in result["trace"]

def test_graph_dispatches_after_hardware_slots_filled():
    def dispatch_node(state):
        return {
            "dispatch_order": {"status": "prepared"},
            "trace": ["real_dispatch"],
        }

    graph = build_graph(dispatch_node=dispatch_node)

    result = graph.invoke({
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": True,
        "severity": "low",
        "device": {
            "serial": "ABC123",
            "model": "MacBook Pro M2",
        },
        "probe_count": 4,
    })

    assert result["dispatch_order"]["status"] == "prepared"
    assert "real_dispatch" in result["trace"]

import asyncio

from graph import build_graph


def test_graph_runs_async_dispatch():
    async def dispatch_node(state):
        return {
            "dispatch_order": {
                "action": "created",
                "order": {"work_order_id": "WO-001"},
            },
            "trace": ["async_dispatch"],
        }

    graph = build_graph(dispatch_node=dispatch_node)

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": True,
        "severity": "critical",
    }

    result = asyncio.run(graph.ainvoke(state))

    assert result["dispatch_order"]["action"] == "created"
    assert result["dispatch_order"]["order"]["work_order_id"] == "WO-001"
    assert "async_dispatch" in result["trace"]

import asyncio

from agents.dispatch import make_async_dispatch_node


def test_graph_runs_dispatch_factory(monkeypatch):
    async def fake_run_dispatch(state, client, **kwargs):
        return {
            "action": "created",
            "order": {"work_order_id": "WO-001"},
        }

    monkeypatch.setattr(
        "agents.dispatch.run_dispatch_async",
        fake_run_dispatch,
    )

    node = make_async_dispatch_node(
        client=None,
        part_name="cooling fan",
        service_approved=True,
    )

    graph = build_graph(dispatch_node=node)

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": True,
        "severity": "critical",
        "device": {"serial": "NXB-PRO-104"},
    }

    result = asyncio.run(graph.ainvoke(state))

    assert result["dispatch_order"]["action"] == "created"
    assert result["dispatch_order"]["order"]["work_order_id"] == "WO-001"
    assert "async_dispatch" in result["trace"]

from memory import init_customer_memory, save_customer_memory


def test_graph_loads_customer_memory(tmp_path):
    db_path = tmp_path / "customer_memory.db"

    init_customer_memory(db_path)

    save_customer_memory(
        db_path,
        customer_id="CUST-104",
        device_model="NexaBook Pro 14",
        previous_issue="thermal",
        resolution="Cooling fan replaced",
    )

    graph = build_graph(customer_memory_path=db_path)

    result = graph.invoke({
        "customer_id": "CUST-104",
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": False,
    })

    assert result["customer_context"]["customer_id"] == "CUST-104"
    assert result["customer_context"]["previous_issue"] == "thermal"

def test_graph_continues_without_customer_memory(tmp_path):
    from memory import init_customer_memory

    db_path = tmp_path / "customer_memory.db"
    init_customer_memory(db_path)

    graph = build_graph(customer_memory_path=db_path)

    result = graph.invoke({
        "customer_id": "CUST-999",
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": False,
    })

    assert result["customer_context"] == {}
    assert result["category"] == "thermal"
    assert "dialog_manager" in result["trace"]

from langchain_core.messages import AIMessage, HumanMessage

from graph import build_graph


def test_graph_summarizes_older_messages():
    def fake_summarizer(previous_summary, messages):
        return "Customer reported overheating and fan noise."

    graph = build_graph(
        summarize_fn=fake_summarizer,
        summary_limit=2,
    )

    state = {
        "category": "thermal",
        "intent": "thermal.overheating",
        "intent_confidence": 0.95,
        "hardware_suspected": False,
        "messages": [
            HumanMessage(content="My laptop overheats."),
            AIMessage(content="Do you hear fan noise?"),
            HumanMessage(content="Yes, the fan is noisy."),
            AIMessage(content="Thanks for confirming."),
        ],
    }

    result = graph.invoke(state)

    assert result["summary"] == (
        "Customer reported overheating and fan noise."
    )
    assert result["summary_message_count"] == 2
    assert len(result["messages"]) == 4