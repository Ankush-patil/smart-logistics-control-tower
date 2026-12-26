"""SQLite schema, repeatable seed data, and helper queries for Laptop Support Copilot (LSC-004)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from ontology import IssueCategory

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "laptop_support.db"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    phone TEXT NOT NULL,
    pincode TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS devices (
    serial TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    model TEXT NOT NULL,
    os_version TEXT NOT NULL,
    purchase_date TEXT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE IF NOT EXISTS warranty (
    warranty_id TEXT PRIMARY KEY,
    serial TEXT NOT NULL UNIQUE,
    plan_name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'expired')),
    accidental_damage_covered INTEGER NOT NULL DEFAULT 0 CHECK (accidental_damage_covered IN (0, 1)),
    expiry_date TEXT NOT NULL,
    FOREIGN KEY (serial) REFERENCES devices(serial)
);

CREATE TABLE IF NOT EXISTS device_telemetry (
    serial TEXT PRIMARY KEY,
    cpu_temp_c REAL NOT NULL,
    fan_rpm INTEGER NOT NULL,
    fan_status TEXT NOT NULL CHECK (fan_status IN ('ok', 'degraded', 'failed')),
    smart_disk_health_pct INTEGER NOT NULL,
    battery_health_pct INTEGER NOT NULL,
    last_error_code TEXT,
    recent_os_update INTEGER NOT NULL DEFAULT 0 CHECK (recent_os_update IN (0, 1)),
    peer_tags_affected_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (serial) REFERENCES devices(serial)
);

CREATE TABLE IF NOT EXISTS parts_inventory (
    part_id TEXT PRIMARY KEY,
    part_name TEXT NOT NULL,
    issue_category TEXT NOT NULL CHECK (
        issue_category IN (
            'thermal',
            'wifi_network',
            'power_battery',
            'display',
            'performance_software',
            'input_devices'
        )
    ),
    compatible_model TEXT NOT NULL,
    pincode_region TEXT NOT NULL,
    stock_qty INTEGER NOT NULL DEFAULT 0 CHECK (stock_qty >= 0),
    unit_cost_inr INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS technician_slots (
    slot_id TEXT PRIMARY KEY,
    pincode_region TEXT NOT NULL,
    queue_name TEXT NOT NULL,
    service_mode TEXT NOT NULL CHECK (service_mode IN ('onsite', 'carry-in', 'mail-in')),
    slot_window TEXT NOT NULL,
    is_booked INTEGER NOT NULL DEFAULT 0 CHECK (is_booked IN (0, 1))
);

CREATE TABLE IF NOT EXISTS work_orders (
    work_order_id TEXT PRIMARY KEY,
    serial TEXT NOT NULL,
    customer_id TEXT NOT NULL,
    issue_category TEXT NOT NULL CHECK (
        issue_category IN (
            'thermal',
            'wifi_network',
            'power_battery',
            'display',
            'performance_software',
            'input_devices'
        )
    ),
    part_name TEXT,
    service_mode TEXT NOT NULL CHECK (service_mode IN ('onsite', 'carry-in', 'mail-in')),
    slot_id TEXT,
    slot_window TEXT,
    priority TEXT NOT NULL CHECK (priority IN ('P1', 'P2', 'P3')),
    queue_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'ASSIGNED', 'CLOSED')),
    summary TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (serial) REFERENCES devices(serial),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (slot_id) REFERENCES technician_slots(slot_id)
);
"""


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection with foreign keys and Row factory enabled."""
    path = Path(db_path)
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create all database tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def seed_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Populate repeatable seed data using dummy laptop brands aligned with IssueCategory."""
    init_db(db_path)
    now = "2026-12-11T10:00:00Z"

    customers = [
        (
            "CUST-101",
            "Aarav Sharma",
            "aarav.sharma@example.com",
            "+91-9876500101",
            "560034",
        ),
        (
            "CUST-102",
            "Neha Verma",
            "neha.verma@example.com",
            "+91-9876500102",
            "560034",
        ),
        ("CUST-103", "Rohan Das", "rohan.das@example.com", "+91-9876500103", "751024"),
        (
            "CUST-104",
            "Priya Nair",
            "priya.nair@example.com",
            "+91-9876500104",
            "400001",
        ),
        (
            "CUST-105",
            "Vikram Menon",
            "vikram.menon@example.com",
            "+91-9876500105",
            "560034",
        ),
    ]

    devices = [
        # Demo 1 (thermal - software/fleet OS indexing spike, NO dispatch)
        ("APX-AIR-101", "CUST-101", "ApexBook Air M2", "ApexOS 15.1", "2024-05-12"),
        # Demo 2 (power_battery / input_devices - liquid spill -> Hardware dispatch)
        ("APX-PRO-102", "CUST-102", "ApexBook Pro 14", "ApexOS 15.1", "2025-02-18"),
        # Demo 3 (wifi_network - post-update driver drop across 14 peer tags -> Software fix)
        ("NXB-PRO-103", "CUST-103", "NexaBook Pro 14", "NexaOS 24.2", "2025-01-10"),
        # Telemetry-confirmed thermal fan failure (isolated tag -> Genuine dispatch)
        ("NXB-PRO-104", "CUST-104", "NexaBook Pro 14", "NexaOS 24.2", "2024-11-20"),
        # Edge case: Expired warranty + degraded SSD (performance_software)
        ("NXB-ULT-105", "CUST-105", "NexaBook Ultra 13", "NexaOS 23.1", "2022-03-15"),
    ]

    warranties = [
        ("WAR-101", "APX-AIR-101", "ApexCare+", "active", 1, "2027-05-12"),
        ("WAR-102", "APX-PRO-102", "ApexCare+", "active", 1, "2028-02-18"),
        ("WAR-103", "NXB-PRO-103", "NexaCare Pro", "active", 0, "2028-01-10"),
        ("WAR-104", "NXB-PRO-104", "NexaCare Pro Plus", "active", 1, "2027-11-20"),
        ("WAR-105", "NXB-ULT-105", "NexaCare Standard", "expired", 0, "2025-03-15"),
    ]

    telemetry = [
        # Hot on idle after OS update, fan healthy, 19 peer tags affected -> Software fix
        ("APX-AIR-101", 86.5, 3400, "ok", 96, 94, "THERMAL_INDEXING_SPIKE", 1, 19, now),
        # Liquid spill -> No power telemetry
        ("APX-PRO-102", 28.0, 0, "failed", 98, 95, "ERR_NO_POST_LIQUID", 0, 0, now),
        # Wi-Fi drop after driver update; 14 peer tags affected -> Software driver rollback
        ("NXB-PRO-103", 44.0, 2100, "ok", 97, 92, "WLAN_DRIVER_TIMEOUT", 1, 14, now),
        # Fan RPM = 0, temp 95C, 0 peer tags affected -> True hardware fan failure
        ("NXB-PRO-104", 95.0, 0, "failed", 95, 91, "ERR_CPU_FAN_00", 0, 0, now),
        # Degraded SSD (14% health), expired warranty
        ("NXB-ULT-105", 49.0, 2200, "ok", 14, 78, "SMART_BAD_SECTORS", 0, 0, now),
    ]

    # Covers all 6 IssueCategory values from ontology.py
    parts = [
        (
            "PRT-001",
            "cooling fan",
            IssueCategory.THERMAL.value,
            "NexaBook Pro 14",
            "400001",
            5,
            3500,
        ),
        (
            "PRT-002",
            "wifi module",
            IssueCategory.WIFI_NETWORK.value,
            "NexaBook Pro 14",
            "751024",
            3,
            2800,
        ),
        (
            "PRT-003",
            "logic board",
            IssueCategory.POWER_BATTERY.value,
            "ApexBook Pro 14",
            "560034",
            4,
            42000,
        ),
        (
            "PRT-004",
            "battery pack",
            IssueCategory.POWER_BATTERY.value,
            "ApexBook Air M2",
            "560034",
            7,
            11500,
        ),
        (
            "PRT-005",
            "display assembly",
            IssueCategory.DISPLAY.value,
            "NexaBook Pro 14",
            "560034",
            2,
            18500,
        ),
        # Out-of-stock edge case part
        (
            "PRT-006",
            "nvme ssd",
            IssueCategory.PERFORMANCE_SOFTWARE.value,
            "NexaBook Ultra 13",
            "560034",
            0,
            8500,
        ),
        (
            "PRT-007",
            "keyboard deck",
            IssueCategory.INPUT_DEVICES.value,
            "ApexBook Pro 14",
            "560034",
            6,
            12000,
        ),
    ]

    slots = [
        ("SLT-001", "560034", "Bengaluru South", "onsite", "Tue 10:00–12:00", 0),
        ("SLT-002", "560034", "Bengaluru South", "carry-in", "Tue 14:00–16:00", 0),
        ("SLT-003", "400001", "Mumbai Fort", "onsite", "Wed 10:00–12:00", 0),
        ("SLT-004", "751024", "Bhubaneswar Patia", "onsite", "Wed 15:00–17:00", 0),
        ("SLT-005", "560034", "Bengaluru South", "mail-in", "Thu 09:00–18:00", 0),
    ]

    with get_connection(db_path) as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO customers VALUES (?, ?, ?, ?, ?)", customers
        )
        conn.executemany(
            "INSERT OR IGNORE INTO devices VALUES (?, ?, ?, ?, ?)", devices
        )
        conn.executemany(
            "INSERT OR IGNORE INTO warranty VALUES (?, ?, ?, ?, ?, ?)", warranties
        )
        conn.executemany(
            "INSERT OR IGNORE INTO device_telemetry VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            telemetry,
        )
        conn.executemany(
            "INSERT OR IGNORE INTO parts_inventory VALUES (?, ?, ?, ?, ?, ?, ?)", parts
        )
        conn.executemany(
            "INSERT OR IGNORE INTO technician_slots VALUES (?, ?, ?, ?, ?, ?)", slots
        )


def create_work_order(
    *,
    work_order_id: str,
    serial: str,
    customer_id: str,
    issue_category: IssueCategory | str,
    part_name: str | None,
    service_mode: str,
    slot_id: str | None,
    slot_window: str | None,
    priority: str,
    queue_name: str,
    summary: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict:
    """Insert a work order validated against IssueCategory and book the technician slot."""
    category_value = (
        issue_category.value
        if isinstance(issue_category, IssueCategory)
        else IssueCategory(issue_category).value
    )
    created_at = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO work_orders (
                work_order_id, serial, customer_id, issue_category, part_name,
                service_mode, slot_id, slot_window, priority, queue_name, status, summary, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?, ?)
            """,
            (
                work_order_id,
                serial,
                customer_id,
                category_value,
                part_name,
                service_mode,
                slot_id,
                slot_window,
                priority,
                queue_name,
                summary,
                created_at,
            ),
        )
        if slot_id:
            conn.execute(
                "UPDATE technician_slots SET is_booked = 1 WHERE slot_id = ?",
                (slot_id,),
            )
        row = conn.execute(
            "SELECT * FROM work_orders WHERE work_order_id = ?",
            (work_order_id,),
        ).fetchone()
    return dict(row)


if __name__ == "__main__":
    seed_db()
    with get_connection() as connection:
        for table in (
            "customers",
            "devices",
            "warranty",
            "device_telemetry",
            "parts_inventory",
            "technician_slots",
            "work_orders",
        ):
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"{table}: {count} rows")
