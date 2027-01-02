import asyncio

import aiosqlite
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from agents.conversational import create_chat_model
from context_builder import make_llm_summarizer
from graph import build_graph
from state import CHECKPOINT_ALLOWED_TYPES


async def main():
    model = create_chat_model()
    summarizer = make_llm_summarizer(model)

    async with aiosqlite.connect("support_checkpoints.db") as conn:
        serializer = JsonPlusSerializer(
            allowed_msgpack_modules=CHECKPOINT_ALLOWED_TYPES,
        )

        saver = AsyncSqliteSaver(
            conn,
            serde=serializer,
        )

        graph = build_graph(
            checkpointer=saver,
            summarize_fn=summarizer,
            summary_limit=2,
        )

        config = {
            "configurable": {
                "thread_id": "memory-demo-003",
            }
        }

        result = await graph.ainvoke(
            {
                "category": "thermal",
                "intent": "thermal.overheating",
                "intent_confidence": 0.95,
                "hardware_suspected": False,
                "messages": [
                    HumanMessage(content="My laptop overheats."),
                    HumanMessage(content="The fan is noisy."),
                    HumanMessage(content="It happens when charging."),
                ],
            },
            config=config,
        )

        print("Summary:", result.get("summary"))
        print(
            "Summarized messages:",
            result.get("summary_message_count"),
        )


if __name__ == "__main__":
    asyncio.run(main())