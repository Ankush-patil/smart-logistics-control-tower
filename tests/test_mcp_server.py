"""Unit tests for all 7 FastMCP tools (LSC-006)."""

import asyncio
import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parent.parent / "laptop-support"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

import mcp_server


@pytest.fixture()
def temp_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "test_mcp.db"
    monkeypatch.setenv("LAPTOP_SUPPORT_DB_PATH", str(db_file))
    return db_file


def test_get_db_path_uses_default_when_environment_variable_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("LAPTOP_SUPPORT_DB_PATH", raising=False)

    assert mcp_server._get_db_path() == str(mcp_server.DEFAULT_DB_PATH)


def test_get_db_path_uses_environment_override(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "custom.db"
    monkeypatch.setenv("LAPTOP_SUPPORT_DB_PATH", str(db_file))

    assert mcp_server._get_db_path() == str(db_file)


def test_mcp_exposes_exact_seven_tools() -> None:
    tools = asyncio.run(mcp_server.mcp.list_tools())
    tool_names = {t.name for t in tools}
    assert tool_names == {
        "get_device_info",
        "check_warranty",
        "run_diagnostics",
        "search_kb",
        "check_parts_inventory",
        "get_technician_slots",
        "create_dispatch_order",
    }


def test_diagnostics_distinguishes_software_vs_hardware(temp_db: Path) -> None:
    sw_diag = mcp_server.run_diagnostics("APX-AIR-101")
    assert sw_diag["diagnosis"] == "FLEET_SOFTWARE_REGRESSION"
    assert sw_diag["fleet_software_issue"] is True
    assert sw_diag["hardware_fault_detected"] is False

    hw_diag = mcp_server.run_diagnostics("NXB-PRO-104")
    assert hw_diag["diagnosis"] == "CONFIRMED_HARDWARE_FAULT"
    assert hw_diag["hardware_fault_detected"] is True


def test_warranty_parts_slots_and_dispatch_flow(temp_db: Path) -> None:
    device = mcp_server.get_device_info("APX-PRO-102")
    assert device["found"] is True
    assert device["pincode"] == "560034"

    warranty = mcp_server.check_warranty("APX-PRO-102")
    assert warranty["status"] == "active"
    assert warranty["accidental_damage_covered"] is True

    parts = mcp_server.check_parts_inventory(
        compatible_model="ApexBook Pro 14",
        pincode_region="560034",
        part_name="logic board",
    )
    assert parts["available"] is True

    slots = mcp_server.get_technician_slots(pincode_region="560034", service_mode="onsite")
    assert slots["available_count"] >= 1
    chosen_slot = slots["slots"][0]

    order_res = mcp_server.create_dispatch_order(
        serial="APX-PRO-102",
        customer_id=device["customer_id"],
        issue_category="power_battery",
        part_name="logic board",
        service_mode="onsite",
        slot_id=chosen_slot["slot_id"],
        slot_window=chosen_slot["slot_window"],
        priority="P2",
        queue_name=chosen_slot["queue_name"],
        summary="Coffee spill; ApexCare+ covered; logic board reserved.",
    )
    assert order_res["created"] is True
    assert order_res["work_order"]["work_order_id"].startswith("WO-")

    # Slot should no longer appear as available
    remaining = mcp_server.get_technician_slots(pincode_region="560034", service_mode="onsite")
    assert remaining["available_count"] == 0