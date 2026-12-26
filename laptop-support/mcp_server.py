"""FastMCP tool server for Laptop Support Copilot (LSC-006)."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

from fastmcp import FastMCP

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from database import (  # noqa: E402
    DEFAULT_DB_PATH,
    create_work_order,
    get_connection,
    seed_db,
)
from ontology import IssueCategory  # noqa: E402

mcp = FastMCP("laptop_support_mcp")


def _get_db_path() -> str:
    """Resolve database path from environment override or default SQLite path."""
    return os.getenv("LAPTOP_SUPPORT_DB_PATH", str(DEFAULT_DB_PATH))


@mcp.tool()
def get_device_info(serial: str) -> dict:
    """Fetch customer, laptop model, OS version, and latest telemetry snapshot by serial."""
    db_path = _get_db_path()
    seed_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT c.customer_id, c.name AS customer_name, c.email, c.pincode,
                   d.serial, d.model, d.os_version, d.purchase_date,
                   t.cpu_temp_c, t.fan_rpm, t.fan_status,
                   t.smart_disk_health_pct, t.battery_health_pct,
                   t.last_error_code, t.recent_os_update, t.peer_tags_affected_count
            FROM devices d
            JOIN customers c ON d.customer_id = c.customer_id
            LEFT JOIN device_telemetry t ON d.serial = t.serial
            WHERE d.serial = ?
            """,
            (serial.strip(),),
        ).fetchone()
    if not row:
        return {"found": False, "serial": serial, "error": "Device serial not found."}
    return {"found": True, **dict(row)}


@mcp.tool()
def check_warranty(serial: str) -> dict:
    """Check warranty status, plan name, expiry date, and accidental damage coverage."""
    db_path = _get_db_path()
    seed_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM warranty WHERE serial = ?",
            (serial.strip(),),
        ).fetchone()
    if not row:
        return {"found": False, "serial": serial, "error": "Warranty record not found."}
    data = dict(row)
    data["accidental_damage_covered"] = bool(data["accidental_damage_covered"])
    return {"found": True, **data}


@mcp.tool()
def run_diagnostics(serial: str) -> dict:
    """Evaluate device telemetry and peer-tag signals to distinguish hardware failure vs. fleet/software bug."""
    db_path = _get_db_path()
    seed_db(db_path)
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM device_telemetry WHERE serial = ?",
            (serial.strip(),),
        ).fetchone()
    if not row:
        return {"found": False, "serial": serial, "error": "Telemetry not found."}

    data = dict(row)
    peer_affected = (
        data["peer_tags_affected_count"] >= 5 and data["recent_os_update"] == 1
    )
    hardware_fault = (
        data["fan_status"] == "failed"
        or data["smart_disk_health_pct"] < 30
        or data["battery_health_pct"] < 50
    )

    if peer_affected and not hardware_fault:
        diagnosis = "FLEET_SOFTWARE_REGRESSION"
        recommended_action = (
            "Apply software/driver rollback or indexing fix; do NOT dispatch hardware."
        )
    elif hardware_fault:
        diagnosis = "CONFIRMED_HARDWARE_FAULT"
        recommended_action = (
            "Proceed with warranty, spare-part, and technician dispatch checks."
        )
    else:
        diagnosis = "INCONCLUSIVE_MONITOR"
        recommended_action = "Run guided troubleshooting steps first."

    return {
        "found": True,
        "serial": serial,
        "diagnosis": diagnosis,
        "hardware_fault_detected": hardware_fault,
        "fleet_software_issue": peer_affected,
        "recommended_action": recommended_action,
        "telemetry": data,
    }


@mcp.tool()
def check_parts_inventory(
    compatible_model: str,
    pincode_region: str,
    issue_category: str | None = None,
    part_name: str | None = None,
) -> dict:
    """Check regional spare-part availability by model, pincode, and optional category or part name."""
    db_path = _get_db_path()
    seed_db(db_path)

    query = "SELECT * FROM parts_inventory WHERE compatible_model = ? AND pincode_region = ?"
    params: list[str] = [compatible_model.strip(), pincode_region.strip()]

    category_val: str | None = None
    if issue_category:
        category_val = IssueCategory(issue_category).value
        query += " AND issue_category = ?"
        params.append(category_val)

    if part_name:
        query += " AND LOWER(part_name) = LOWER(?)"
        params.append(part_name.strip())

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()

    parts = [dict(r) for r in rows]
    in_stock = [p for p in parts if p["stock_qty"] > 0]
    return {
        "compatible_model": compatible_model,
        "pincode_region": pincode_region,
        "issue_category": category_val,
        "part_name": part_name,
        "available": len(in_stock) > 0,
        "parts": parts,
    }


@mcp.tool()
def get_technician_slots(pincode_region: str, service_mode: str = "onsite") -> dict:
    """List unbooked technician slots for a pincode region and service mode (onsite, carry-in, mail-in)."""
    db_path = _get_db_path()
    seed_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM technician_slots
            WHERE pincode_region = ? AND service_mode = ? AND is_booked = 0
            """,
            (pincode_region.strip(), service_mode.strip().lower()),
        ).fetchall()
    slots = [dict(r) for r in rows]
    return {
        "pincode_region": pincode_region,
        "service_mode": service_mode,
        "available_count": len(slots),
        "slots": slots,
    }


@mcp.tool()
def create_dispatch_order(
    serial: str,
    customer_id: str,
    issue_category: str,
    part_name: str,
    service_mode: str,
    slot_id: str,
    slot_window: str,
    priority: str,
    queue_name: str,
    summary: str,
) -> dict:
    """Create a hardware dispatch work order and reserve the technician slot."""
    db_path = _get_db_path()
    seed_db(db_path)
    wo_id = f"WO-{uuid.uuid4().hex[:5].upper()}"
    order = create_work_order(
        work_order_id=wo_id,
        serial=serial,
        customer_id=customer_id,
        issue_category=issue_category,
        part_name=part_name,
        service_mode=service_mode,
        slot_id=slot_id,
        slot_window=slot_window,
        priority=priority,
        queue_name=queue_name,
        summary=summary,
        db_path=db_path,
    )
    return {"created": True, "work_order": order}


@mcp.tool()
def search_kb(query: str, issue_category: str | None = None) -> dict:
    """Search KB articles and resolved cases (delegates to retrieval module when wired)."""
    cat = IssueCategory(issue_category).value if issue_category else None
    try:
        from retrieval import search_knowledge_base  # Chandan's LSC-005 interface

        results = search_knowledge_base(query=query, category=cat)
        return {"query": query, "issue_category": cat, "results": results}
    except Exception:
        return {
            "query": query,
            "issue_category": cat,
            "results": [],
            "note": "KB retrieval index not yet initialized; returning empty fallback.",
        }


if __name__ == "__main__":
    mcp.run()
