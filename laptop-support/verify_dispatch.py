import sqlite3
from pathlib import Path

db_path = Path("/tmp/laptop_dispatch_demo.db")

with sqlite3.connect(
    f"{db_path.as_uri()}?mode=ro",
    uri=True,
) as conn:
    conn.row_factory = sqlite3.Row

    order = conn.execute(
        """
        SELECT *
        FROM work_orders
        WHERE work_order_id = ?
        """,
        ("WO-BEE00",),
    ).fetchone()

    slot = conn.execute(
        """
        SELECT slot_id, is_booked
        FROM technician_slots
        WHERE slot_id = ?
        """,
        ("SLT-003",),
    ).fetchone()

    print("Work order:", dict(order) if order else None)
    print("Technician slot:", dict(slot) if slot else None)