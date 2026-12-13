"""Unit tests for SQLite schema, repeatable seeding, and ontology alignment (LSC-004)."""

import sys
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parent.parent / "laptop-support"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from database import create_work_order, get_connection, seed_db
from ontology import ISSUE_CATEGORIES, IssueCategory


def test_seed_db_is_repeatable(tmp_path: Path) -> None:
    db_file = tmp_path / "test_support.db"

    seed_db(db_file)
    seed_db(db_file)

    with get_connection(db_file) as conn:
        assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM devices").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM warranty").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM device_telemetry").fetchone()[0] == 5
        assert conn.execute("SELECT COUNT(*) FROM parts_inventory").fetchone()[0] == 7
        assert conn.execute("SELECT COUNT(*) FROM technician_slots").fetchone()[0] == 5


def test_parts_cover_all_six_ontology_categories(tmp_path: Path) -> None:
    db_file = tmp_path / "test_support.db"
    seed_db(db_file)

    expected_categories = {cat.value for cat in ISSUE_CATEGORIES}
    with get_connection(db_file) as conn:
        rows = conn.execute("SELECT DISTINCT issue_category FROM parts_inventory").fetchall()
        seeded_categories = {row["issue_category"] for row in rows}

    assert seeded_categories == expected_categories


def test_customer_device_warranty_telemetry_join(tmp_path: Path) -> None:
    db_file = tmp_path / "test_support.db"
    seed_db(db_file)

    with get_connection(db_file) as conn:
        row = conn.execute(
            """
            SELECT c.name, c.pincode, d.model, w.plan_name, w.status,
                   t.fan_status, t.peer_tags_affected_count
            FROM customers c
            JOIN devices d ON c.customer_id = d.customer_id
            JOIN warranty w ON d.serial = w.serial
            JOIN device_telemetry t ON d.serial = t.serial
            WHERE d.serial = 'NXB-PRO-104'
            """
        ).fetchone()

    assert row is not None
    assert row["model"] == "NexaBook Pro 14"
    assert row["plan_name"] == "NexaCare Pro Plus"
    assert row["status"] == "active"
    assert row["fan_status"] == "failed"
    assert row["peer_tags_affected_count"] == 0


def test_create_work_order_enforces_ontology_and_books_slot(tmp_path: Path) -> None:
    db_file = tmp_path / "test_support.db"
    seed_db(db_file)

    order = create_work_order(
        work_order_id="WO-48213",
        serial="APX-PRO-102",
        customer_id="CUST-102",
        issue_category=IssueCategory.POWER_BATTERY,
        part_name="logic board",
        service_mode="onsite",
        slot_id="SLT-001",
        slot_window="Tue 10:00–12:00",
        priority="P2",
        queue_name="Bengaluru South",
        summary="Coffee spill; ApexCare+ accidental damage covered; logic board reserved.",
        db_path=db_file,
    )

    assert order["work_order_id"] == "WO-48213"
    assert order["issue_category"] == "power_battery"
    with get_connection(db_file) as conn:
        slot = conn.execute(
            "SELECT is_booked FROM technician_slots WHERE slot_id = 'SLT-001'"
        ).fetchone()
    assert slot["is_booked"] == 1

    with pytest.raises(ValueError):
        create_work_order(
            work_order_id="WO-99999",
            serial="APX-PRO-102",
            customer_id="CUST-102",
            issue_category="hardware_suspected",  # Not a valid IssueCategory
            part_name="logic board",
            service_mode="onsite",
            slot_id=None,
            slot_window=None,
            priority="P2",
            queue_name="Bengaluru South",
            summary="Invalid category test",
            db_path=db_file,
        )