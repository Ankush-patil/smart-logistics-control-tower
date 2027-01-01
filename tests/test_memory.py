import asyncio

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langchain_core.messages import HumanMessage

from graph import build_graph


def test_checkpoint_survives_restart(tmp_path):
    db_path = str(tmp_path / "checkpoints.db")
    config = {"configurable": {"thread_id": "case-001"}}

    async def save():
        async with AsyncSqliteSaver.from_conn_string(db_path) as saver:
            graph = build_graph(checkpointer=saver)

            await graph.ainvoke(
                {
                    "category": "thermal",
                    "intent": "thermal.overheating",
                    "intent_confidence": 0.5,
                    "hardware_suspected": False,
                    "messages": [HumanMessage(content="My laptop overheats.")],
                },
                config=config,
            )

    async def restore():
        async with AsyncSqliteSaver.from_conn_string(db_path) as saver:
            graph = build_graph(checkpointer=saver)
            snapshot = await graph.aget_state(config)
            return snapshot.values

    asyncio.run(save())
    state = asyncio.run(restore())

    assert state["category"] == "thermal"
    assert state["messages"][0].content == "My laptop overheats."


def test_persistent_threads_are_isolated(tmp_path):
    db_path = str(tmp_path / "checkpoints.db")

    config_a = {"configurable": {"thread_id": "case-001"}}
    config_b = {"configurable": {"thread_id": "case-002"}}

    async def run_test():
        async with AsyncSqliteSaver.from_conn_string(db_path) as saver:
            graph = build_graph(checkpointer=saver)

            await graph.aupdate_state(
                config_a,
                {"category": "thermal"},
                as_node="classify",
            )

            await graph.aupdate_state(
                config_b,
                {"category": "wifi_network"},
                as_node="classify",
            )

            state_a = await graph.aget_state(config_a)
            state_b = await graph.aget_state(config_b)

            assert state_a.values["category"] == "thermal"
            assert state_b.values["category"] == "wifi_network"

    asyncio.run(run_test())




