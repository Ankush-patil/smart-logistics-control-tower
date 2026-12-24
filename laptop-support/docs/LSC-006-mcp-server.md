# Component Notes: FastMCP Tool Server (`LSC-006`)

* **Owner:** Prakash Panda
* **Module:** `laptop-support/mcp_server.py`
* **Tests:** `tests/test_mcp_server.py`
* **Server Name:** `laptop_support_mcp` (`stdio` transport for `langchain-mcp-adapters`)
* **Status:** Complete / Ready for `LSC-010` (Planner Agent) and `LSC-011` (Dispatch Agent)

---

## 1. Setup & Configuration

* **Runtime:** Python 3.12 managed via `uv` (`uv sync --locked`)
* **Dependencies:** `fastmcp`, SQLite backend from `laptop-support/database.py`, `IssueCategory` enum from `laptop-support/ontology.py`
* **Database Path Override:** Defaults to `laptop-support/data/laptop_support.db`; override via `LAPTOP_SUPPORT_DB_PATH` environment variable for isolated testing (kept out of LLM tool schemas)

---

## 2. Run Commands

Start the FastMCP server (`stdio` transport):

```bash
uv run python laptop-support/mcp_server.py
```

Run the MCP unit test suite:

```bash
uv run pytest tests/test_mcp_server.py -v
```

---

## 3. Interface Contract (7 Registered Tools)

| Tool Name | Access | Parameters | Return Contract |
| :--- | :--- | :--- | :--- |
| `get_device_info` | Read-only | `serial: str` | `{found, customer_id, customer_name, email, pincode, serial, model, os_version, purchase_date, cpu_temp_c, fan_rpm, fan_status, smart_disk_health_pct, battery_health_pct, last_error_code, recent_os_update, peer_tags_affected_count}` |
| `check_warranty` | Read-only | `serial: str` | `{found, warranty_id, serial, plan_name, status, accidental_damage_covered, expiry_date}` |
| `run_diagnostics` | Read-only | `serial: str` | `{found, serial, diagnosis, hardware_fault_detected, fleet_software_issue, recommended_action, telemetry}` (`FLEET_SOFTWARE_REGRESSION` \| `CONFIRMED_HARDWARE_FAULT` \| `INCONCLUSIVE_MONITOR`) |
| `search_kb` | Read-only | `query: str, issue_category: str \| None = None` | `{query, issue_category, results}` (delegates to `retrieval.search_knowledge_base` with graceful empty fallback) |
| `check_parts_inventory` | Read-only | `compatible_model: str, pincode_region: str, issue_category: str \| None = None, part_name: str \| None = None` | `{compatible_model, pincode_region, issue_category, part_name, available, parts}` |
| `get_technician_slots` | Read-only | `pincode_region: str, service_mode: str = "onsite"` | `{pincode_region, service_mode, available_count, slots}` |
| `create_dispatch_order` | Write | `serial, customer_id, issue_category, part_name, service_mode, slot_id, slot_window, priority, queue_name, summary` | `{created: True, work_order: {...}}` (generates `WO-XXXXX` and marks `slot_id` as `is_booked = 1`) |