# Story Closure & Verification Report: `LSC-004`

* **Story ID:** `LSC-004` — *Dispatch Agent Data: SQLite Schema & Repeatable Seed Data*
* **Owner:** Prakash Panda (Supporting: Kiran Salunkhe)
* **Iteration:** Iteration 1 (Days 1–2)
* **Branch:** `feature/LSC-004-sqlite-database-seed`
* **Pull Request:** `https://github.com/Ankush-patil/smart-logistics-control-tower/pull/8`
* **Status:** **Done**

---

## 1. Summary of Deliverables

| Artifact | Path | Purpose |
| :--- | :--- | :--- |
| **Database & Seed Module** | `laptop-support/database.py` | Defines the 7-table SQLite schema with foreign-key enforcement, `IssueCategory` enum validation, telemetry Gold table, repeatable `seed_db()`, and transactional `create_work_order()`. |
| **Unit Test Suite** | `tests/test_database.py` | Verifies idempotent seeding, 6-category ontology alignment, multi-table relational joins, and work-order creation + slot booking. |
| **Component Documentation** | `laptop-support/docs/LSC-004-database.md` | Documents setup, configuration, Python & SQL interface contracts, seeded dummy records, and run commands. |
| **Story Closure Evidence** | `laptop-support/docs/lsc_004_story_closure_demo_evidence.md` | Captures Acceptance Criteria verification, SQL query outputs, and pytest execution logs. |
| **Git Ignore Update** | `.gitignore` | Excludes generated local binary `*.db` files so repositories remain clean and reproducible. |

---

## 2. Acceptance Criteria & Definition of Done Checklist

* [x] **SQLite Schema Coverage:** Covers `customers`, `devices`, `warranty`, `parts_inventory`, `technician_slots`, `work_orders`, and `device_telemetry` (hardware health + cross-tag anomaly signals).
* [x] **Repeatable Seed Script:** `seed_db()` uses `INSERT OR IGNORE` with deterministic dummy laptop models (`ApexBook Air M2`, `ApexBook Pro 14`, `NexaBook Pro 14`, `NexaBook Ultra 13`) and fixed serials (`APX-AIR-101`, `APX-PRO-102`, `NXB-PRO-103`, `NXB-PRO-104`, `NXB-ULT-105`), producing identical row counts across repeated runs.
* [x] **Ontology Alignment:** `parts_inventory` and `work_orders` enforce the six `IssueCategory` values (`thermal`, `wifi_network`, `power_battery`, `display`, `performance_software`, `input_devices`) from `laptop-support/ontology.py`.
* [x] **Automated Unit Tests Passing:** All tests in `tests/test_database.py` pass via `uv run pytest`.
* [x] **Component Documentation:** Setup, configuration, interface contract, and run commands are documented in `docs/LSC-004-database.md`.
* [x] **Code Hygiene & PR Ready:** Formatted and verified with `git diff --check` using commit convention `[LSC-004]:Dispatch Agent Data- ...`.

---

## 3. Demo & Verification Evidence (Terminal Logs)

### 3.1 Repeatable Seed Script Output
Command:
```bash
uv run python laptop-support/database.py
```
Log Output:
```text
customers: 5 rows
devices: 5 rows
warranty: 5 rows
device_telemetry: 5 rows
parts_inventory: 7 rows
technician_slots: 5 rows
work_orders: 0 rows
```

### 3.2 Unit Test Execution Output
Command:
```bash
uv run pytest tests/test_database.py -v
```
Log Output:
```text
tests/test_database.py::test_seed_db_is_repeatable PASSED                                                                           [ 25%]
tests/test_database.py::test_parts_cover_all_six_ontology_categories PASSED                                                         [ 50%]
tests/test_database.py::test_customer_device_warranty_telemetry_join PASSED                                                         [ 75%]
tests/test_database.py::test_create_work_order_enforces_ontology_and_books_slot PASSED                                              [100%]

=========================================================== 4 passed in 0.60s ============================================================
```

### 3.3 Relational Join Query Proof (All Entities & Relationships)
SQL Query Executed:
```sql
SELECT
    c.customer_id,
    c.name,
    c.pincode,
    d.serial,
    d.model,
    w.plan_name,
    w.status AS warranty_status,
    t.fan_status,
    t.peer_tags_affected_count,
    p.part_name,
    p.stock_qty,
    s.slot_window
FROM customers c
JOIN devices d ON c.customer_id = d.customer_id
JOIN warranty w ON d.serial = w.serial
JOIN device_telemetry t ON d.serial = t.serial
LEFT JOIN parts_inventory p ON d.model = p.compatible_model
LEFT JOIN technician_slots s ON c.pincode = s.pincode_region;
```
Log Output:
```text
{'customer_id': 'CUST-101', 'name': 'Aarav Sharma', 'serial': 'APX-AIR-101', 'model': 'ApexBook Air M2', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 19, 'part_name': 'battery pack', 'stock_qty': 7, 'slot_window': 'Thu 09:00–18:00'}
{'customer_id': 'CUST-101', 'name': 'Aarav Sharma', 'serial': 'APX-AIR-101', 'model': 'ApexBook Air M2', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 19, 'part_name': 'battery pack', 'stock_qty': 7, 'slot_window': 'Tue 10:00–12:00'}
{'customer_id': 'CUST-101', 'name': 'Aarav Sharma', 'serial': 'APX-AIR-101', 'model': 'ApexBook Air M2', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 19, 'part_name': 'battery pack', 'stock_qty': 7, 'slot_window': 'Tue 14:00–16:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'keyboard deck', 'stock_qty': 6, 'slot_window': 'Thu 09:00–18:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'keyboard deck', 'stock_qty': 6, 'slot_window': 'Tue 10:00–12:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'keyboard deck', 'stock_qty': 6, 'slot_window': 'Tue 14:00–16:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'logic board', 'stock_qty': 4, 'slot_window': 'Thu 09:00–18:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'logic board', 'stock_qty': 4, 'slot_window': 'Tue 10:00–12:00'}
{'customer_id': 'CUST-102', 'name': 'Neha Verma', 'serial': 'APX-PRO-102', 'model': 'ApexBook Pro 14', 'plan_name': 'ApexCare+', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'logic board', 'stock_qty': 4, 'slot_window': 'Tue 14:00–16:00'}
{'customer_id': 'CUST-103', 'name': 'Rohan Das', 'serial': 'NXB-PRO-103', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 14, 'part_name': 'cooling fan', 'stock_qty': 5, 'slot_window': 'Wed 15:00–17:00'}
{'customer_id': 'CUST-103', 'name': 'Rohan Das', 'serial': 'NXB-PRO-103', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 14, 'part_name': 'display assembly', 'stock_qty': 2, 'slot_window': 'Wed 15:00–17:00'}
{'customer_id': 'CUST-103', 'name': 'Rohan Das', 'serial': 'NXB-PRO-103', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro', 'warranty': 'active', 'fan_status': 'ok', 'peer_tags_affected_count': 14, 'part_name': 'wifi module', 'stock_qty': 3, 'slot_window': 'Wed 15:00–17:00'}
{'customer_id': 'CUST-104', 'name': 'Priya Nair', 'serial': 'NXB-PRO-104', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro Plus', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'cooling fan', 'stock_qty': 5, 'slot_window': 'Wed 10:00–12:00'}{'customer_id': 'CUST-104', 'name': 'Priya Nair', 'serial': 'NXB-PRO-104', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro Plus', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'display assembly', 'stock_qty': 2, 'slot_window': 'Wed 10:00–12:00'}
{'customer_id': 'CUST-104', 'name': 'Priya Nair', 'serial': 'NXB-PRO-104', 'model': 'NexaBook Pro 14', 'plan_name': 'NexaCare Pro Plus', 'warranty': 'active', 'fan_status': 'failed', 'peer_tags_affected_count': 0, 'part_name': 'wifi module', 'stock_qty': 3, 'slot_window': 'Wed 10:00–12:00'}{'customer_id': 'CUST-105', 'name': 'Vikram Menon', 'serial': 'NXB-ULT-105', 'model': 'NexaBook Ultra 13', 'plan_name': 'NexaCare Standard', 'warranty': 'expired', 'fan_status': 'ok', 'peer_tags_affected_count': 0, 'part_name': 'nvme ssd', 'stock_qty': 0, 'slot_window': 'Thu 09:00–18:00'}
{'customer_id': 'CUST-105', 'name': 'Vikram Menon', 'serial': 'NXB-ULT-105', 'model': 'NexaBook Ultra 13', 'plan_name': 'NexaCare Standard', 'warranty': 'expired', 'fan_status': 'ok', 'peer_tags_affected_count': 0, 'part_name': 'nvme ssd', 'stock_qty': 0, 'slot_window': 'Tue 10:00–12:00'}
{'customer_id': 'CUST-105', 'name': 'Vikram Menon', 'serial': 'NXB-ULT-105', 'model': 'NexaBook Ultra 13', 'plan_name': 'NexaCare Standard', 'warranty': 'expired', 'fan_status': 'ok', 'peer_tags_affected_count': 0, 'part_name': 'nvme ssd', 'stock_qty': 0, 'slot_window': 'Tue 14:00–16:00'}
```

---

## 4. Verified Demo Scenarios Seeded

1. **`APX-AIR-101` (Thermal Software Fix):** Active `ApexCare+`, fan `ok`, `19` peer tags affected after OS update $\rightarrow$ Routes to **Planner** (no dispatch).
2. **`APX-PRO-102` (Coffee Spill Hardware Dispatch):** Active `ApexCare+` (accidental damage covered), `logic board` in stock at `560034`, slot `SLT-001` (`Tue 10:00–12:00`) open $\rightarrow$ Routes to **Dispatch**.
3. **`NXB-PRO-103` (Wi-Fi Software Fix):** Active `NexaCare Pro`, `14` peer tags affected after driver update $\rightarrow$ Routes to **Planner**.
4. **`NXB-PRO-104` (Telemetry-Confirmed Fan Failure):** Active `NexaCare Pro Plus`, `fan_rpm = 0`, `0` peer tags affected $\rightarrow$ Routes to **Dispatch**.
5. **`NXB-ULT-105` (Edge Case):** Expired warranty + degraded SSD (`14%`) + out-of-stock SSD (`stock_qty = 0`) for negative-path testing in `LSC-006`.

---

## 5. Key Architecture Takeaway (Learning Goal)

> Storing deterministic operational facts—warranty eligibility, hardware telemetry thresholds, regional spare-part stock, and technician slot availability—in a relational SQLite layer prevents LLM hallucination during tool execution and guarantees repeatable, isolated test state across all five squad members.

---

## 6. Downstream Handoff Notes

* **For `LSC-006` (FastMCP Tools — Prakash):** All 7 MCP tools (`get_device_info`, `check_warranty`, `run_diagnostics`, `check_parts_inventory`, `get_technician_slots`, `create_dispatch_order`) directly wrap `get_connection()` and `create_work_order()` in `laptop-support/database.py`.
* **For `LSC-003` / `LSC-005` (RAG & Planner — Chandan) & `LSC-001` / `LSC-002` (Conversational & State — Kiran / Ankush):** Use the seeded dummy models (`ApexBook Air M2`, `ApexBook Pro 14`, `NexaBook Pro 14`, `NexaBook Ultra 13`) and serials (`APX-*`, `NXB-*`) so Qdrant metadata filters and golden-dataset evaluations align 1-to-1 with SQLite records.