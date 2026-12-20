# Component Notes: SQLite Database & Seed Data (`LSC-004`)

- **Owner:** Prakash Panda (Supporting: Kiran Salunkhe)
- **Module:** `laptop-support/database.py`
- **Tests:** `tests/test_database.py`
- **Status:** Complete / Ready for `LSC-006` (FastMCP Tools) and `LSC-011` (Dispatch Agent)

---

## 1. Setup & Configuration

- **Runtime:** Python 3.12 managed via `uv` (`uv sync --locked`)
- **Database Engine:** Built-in Python `sqlite3` with `PRAGMA foreign_keys = ON` and `sqlite3.Row` factory enabled
- **Default Database File Path:** `laptop-support/data/laptop_support.db` (configurable via `db_path` parameter; `:memory:` or `tmp_path` supported for unit tests)
- **Git Handling:** Binary `*.db` files are excluded via `.gitignore`; developers generate the local database using the repeatable seed command below.

---

## 2. Run Commands

Initialize the schema and populate repeatable seed data:

```bash
uv run python laptop-support/database.py
```

Run the database unit test suite:

```bash
uv run pytest tests/test_database.py -v
```

---

## 3. Interface Contract

### 3.1 Python Functions (`laptop-support/database.py`)

| Function | Signature | Behavior |
| :--- | :--- | :--- |
| `get_connection` | `(db_path: str \| Path = DEFAULT_DB_PATH) -> sqlite3.Connection` | Creates parent directory if needed, enables `foreign_keys = ON`, and sets `row_factory = sqlite3.Row`. |
| `init_db` | `(db_path: str \| Path = DEFAULT_DB_PATH) -> None` | Executes `CREATE TABLE IF NOT EXISTS` for all 7 tables and enforces `IssueCategory` `CHECK` constraints. |
| `seed_db` | `(db_path: str \| Path = DEFAULT_DB_PATH) -> None` | Idempotently inserts baseline customers, dummy laptops, warranties, telemetry snapshots, parts inventory, and technician slots (`INSERT OR IGNORE`). |
| `create_work_order` | `(*, work_order_id, serial, customer_id, issue_category, part_name, service_mode, slot_id, slot_window, priority, queue_name, summary, db_path=DEFAULT_DB_PATH) -> dict` | Validates `issue_category` against `ontology.IssueCategory`, inserts an `OPEN` work order, marks the reserved `slot_id` as `is_booked = 1`, and returns the inserted row as a `dict`. |

### 3.2 SQLite Tables & Schema

- **`customers`**: `customer_id` (PK), `name`, `email`, `phone`, `pincode`
- **`devices`**: `serial` (PK), `customer_id` (FK), `model`, `os_version`, `purchase_date`
- **`warranty`**: `warranty_id` (PK), `serial` (FK, UNIQUE), `plan_name`, `status` (`active` \| `expired`), `accidental_damage_covered` (`0` \| `1`), `expiry_date`
- **`device_telemetry`**: `serial` (PK, FK), `cpu_temp_c`, `fan_rpm`, `fan_status` (`ok` \| `degraded` \| `failed`), `smart_disk_health_pct`, `battery_health_pct`, `last_error_code`, `recent_os_update` (`0` \| `1`), `peer_tags_affected_count`, `updated_at`
- **`parts_inventory`**: `part_id` (PK), `part_name`, `issue_category` (`IssueCategory` enum values), `compatible_model`, `pincode_region`, `stock_qty`, `unit_cost_inr`
- **`technician_slots`**: `slot_id` (PK), `pincode_region`, `queue_name`, `service_mode` (`onsite` \| `carry-in` \| `mail-in`), `slot_window`, `is_booked` (`0` \| `1`)
- **`work_orders`**: `work_order_id` (PK), `serial` (FK), `customer_id` (FK), `issue_category` (`IssueCategory` enum values), `part_name`, `service_mode`, `slot_id` (FK), `slot_window`, `priority` (`P1` \| `P2` \| `P3`), `queue_name`, `status` (`OPEN` \| `ASSIGNED` \| `CLOSED`), `summary`, `created_at`

### 3.3 Seeded Dummy Records (Shared Across Agents & RAG)

| Serial | Customer (`Pincode`) | Model & OS | Warranty | Scenario / Expected Route |
| :--- | :--- | :--- | :--- | :--- |
| `APX-AIR-101` | `CUST-101` (`560034`) | ApexBook Air M2 (`ApexOS 15.1`) | `ApexCare+` (active, accidental covered) | Thermal spike after OS update; fan `ok`, `19` peer tags affected $\rightarrow$ **Software fix (Planner)** |
| `APX-PRO-102` | `CUST-102` (`560034`) | ApexBook Pro 14 (`ApexOS 15.1`) | `ApexCare+` (active, accidental covered) | Liquid spill (`ERR_NO_POST_LIQUID`); logic board & slot `SLT-001` available $\rightarrow$ **Hardware dispatch** |
| `NXB-PRO-103` | `CUST-103` (`751024`) | NexaBook Pro 14 (`NexaOS 24.2`) | `NexaCare Pro` (active) | Wi-Fi driver timeout after update; `14` peer tags affected $\rightarrow$ **Software fix (Planner)** |
| `NXB-PRO-104` | `CUST-104` (`400001`) | NexaBook Pro 14 (`NexaOS 24.2`) | `NexaCare Pro Plus` (active, accidental covered) | Failed CPU fan (`0` RPM, `95°C`), `0` peer tags affected $\rightarrow$ **Hardware dispatch** |
| `NXB-ULT-105` | `CUST-105` (`560034`) | NexaBook Ultra 13 (`NexaOS 23.1`) | `NexaCare Standard` (**expired**) | Degraded NVMe SSD (`14%` health) + out-of-stock SSD edge case |