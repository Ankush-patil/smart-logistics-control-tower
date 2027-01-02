from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver


def create_checkpointer(db_path: str):
    return AsyncSqliteSaver.from_conn_string(db_path)


import sqlite3
from pathlib import Path


def init_customer_memory(db_path: str | Path) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS customer_memory (
                customer_id TEXT PRIMARY KEY,
                device_model TEXT,
                previous_issue TEXT,
                resolution TEXT
            )
        """)

def save_customer_memory(
    db_path: str | Path,
    customer_id: str,
    device_model: str,
    previous_issue: str,
    resolution: str,
) -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO customer_memory (
                customer_id, device_model,
                previous_issue, resolution
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(customer_id) DO UPDATE SET
                device_model = excluded.device_model,
                previous_issue = excluded.previous_issue,
                resolution = excluded.resolution
            """,
            (customer_id, device_model, previous_issue, resolution),
        )

def get_customer_memory(
    db_path: str | Path,
    customer_id: str,
) -> dict | None:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute(
            """
            SELECT customer_id, device_model,
                   previous_issue, resolution
            FROM customer_memory
            WHERE customer_id = ?
            """,
            (customer_id,),
        ).fetchone()

    return dict(row) if row else None

from state import SupportState


def make_customer_memory_node(db_path):
    def customer_memory_node(state: SupportState) -> dict:
        customer_id = state.get("customer_id")

        if not customer_id:
            return {"customer_context": {}}

        memory = get_customer_memory(db_path, customer_id)

        return {
            "customer_context": memory or {},
        }

    return customer_memory_node