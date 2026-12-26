"""LSC-003: Generate synthetic KB articles (data/kb/*.md) and resolved cases (data/resolved_cases.json)."""

import json
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from ontology import IssueCategory  # noqa: E402

KB_DIR = APP_DIR / "data" / "kb"
CASES_FILE = APP_DIR / "data" / "resolved_cases.json"

SYNTHETIC_KB_ARTICLES = [
    {
        "doc_id": "KB-001",
        "category": IssueCategory.THERMAL.value,
        "model": "ApexBook Air M2",
        "title": "Overheating and High CPU After ApexOS Update (THERMAL_INDEXING_SPIKE)",
        "content": """# Overheating and High CPU After ApexOS Update
**Category:** thermal | **Model:** ApexBook Air M2 | **Error Code:** THERMAL_INDEXING_SPIKE | **Source:** Synthetic KB

## Symptoms
Laptop feels warm or hot even when idle (CPU ~85°C, fan healthy/ok), especially within 24–72 hours after updating to ApexOS 15.1. Often affects multiple peer devices in the fleet.

## Safe Self-Service Steps
1. Open **System Monitor** (CPU tab) and check if `apex_indexer` or `search_daemon` is using high CPU (`THERMAL_INDEXING_SPIKE`). This indicates post-update background re-indexing.
2. Keep the laptop plugged into power on a hard, flat surface (avoid beds or cushions) for 1 to 2 hours so indexing completes.
3. Perform a clean shutdown: **Power menu -> Shut Down**, wait 30 seconds, and power back on to reset thermal management.

## Escalation Trigger
If fan RPM drops to 0 (`ERR_CPU_FAN_00` / `fan_status: failed`) or chassis emits burning odors, route immediately to Dispatch.""",
    },
    {
        "doc_id": "KB-002",
        "category": IssueCategory.THERMAL.value,
        "model": "NexaBook Pro 14",
        "title": "Cooling Fan Failure and Thermal Throttling Diagnostics (ERR_CPU_FAN_00)",
        "content": """# Cooling Fan Failure and Thermal Throttling Diagnostics
**Category:** thermal | **Model:** NexaBook Pro 14 | **Error Code:** ERR_CPU_FAN_00 | **Source:** Synthetic KB

## Symptoms
CPU temperature exceeds 90°C, fan RPM reads 0 (`fan_status: failed`), and issue is isolated to a single device (`peer_tags_affected_count: 0`).

## Safe Self-Service Steps
1. Verify air vents along the hinge and bottom chassis are unobstructed and on a flat desk.
2. Shut down the laptop, let it cool for 10 minutes, and run remote hardware diagnostics.

## Escalation Trigger
Confirmed `ERR_CPU_FAN_00` requires a **cooling fan** hardware replacement. Route directly to Dispatch.

## Safety Warning
Never advise the customer to open the bottom case or use compressed air inside internal components.""",
    },
    {
        "doc_id": "KB-003",
        "category": IssueCategory.WIFI_NETWORK.value,
        "model": "NexaBook Pro 14",
        "title": "Wi-Fi Frequent Disconnects After NexaOS Update (WLAN_DRIVER_TIMEOUT)",
        "content": """# Wi-Fi Frequent Disconnects After NexaOS Update
**Category:** wifi_network | **Model:** NexaBook Pro 14 | **Error Code:** WLAN_DRIVER_TIMEOUT | **Source:** Synthetic KB

## Symptoms
Wi-Fi drops repeatedly after updating to NexaOS 24.2 while other devices on the same router stay connected. Telemetry shows `WLAN_DRIVER_TIMEOUT` across multiple peer devices.

## Safe Self-Service Steps
1. Toggle Wi-Fi off and on; if unresponsive, restart the laptop.
2. Open **Network Settings -> Wi-Fi -> TCP/IP** and click **Renew DHCP Lease**.
3. Roll back the wireless driver to the previous stable build or apply the latest NexaOS 24.2 hotfix patch.
4. Forget the Wi-Fi network profile and reconnect with fresh credentials.

## Escalation Trigger
If the wireless adapter disappears from Device Manager after driver rollback, suspect a faulty **wifi module** and route to Dispatch.""",
    },
    {
        "doc_id": "KB-004",
        "category": IssueCategory.POWER_BATTERY.value,
        "model": "ApexBook Pro 14",
        "title": "No Power After Liquid Spill or Rapid Battery Drain (ERR_NO_POST_LIQUID)",
        "content": """# No Power After Liquid Spill or Rapid Battery Drain
**Category:** power_battery | **Model:** ApexBook Pro 14 | **Error Code:** ERR_NO_POST_LIQUID | **Source:** Synthetic KB

## Symptoms
Laptop fails to power on after a liquid spill (`ERR_NO_POST_LIQUID`), or battery drains rapidly during sleep.

## Critical Safety Rule
For any liquid spill (`ERR_NO_POST_LIQUID`), swollen battery, warped trackpad, or burning smell: instruct the customer to **stop using and unplug the device immediately**, do not attempt to charge it, and route directly to Dispatch (potential **logic board** or **battery pack** replacement).

## Safe Self-Service Steps (Non-Liquid Drain Only)
1. Test a different wall outlet and known-good charger/cable.
2. Check **Settings -> Battery -> Battery Health**. If status says 'Service Recommended', schedule a **battery pack** replacement.
3. Disable 'Wake for network access' under **Battery -> Options** to stop sleep drain.""",
    },
    {
        "doc_id": "KB-005",
        "category": IssueCategory.DISPLAY.value,
        "model": "NexaBook Pro 14",
        "title": "Screen Flickering or Black Display Troubleshooting",
        "content": """# Screen Flickering or Black Display Troubleshooting
**Category:** display | **Model:** NexaBook Pro 14 | **Source:** Synthetic KB

## Symptoms
Internal display flickers, dims unexpectedly, or stays black while keyboard backlight turns on.

## Safe Self-Service Steps
1. Press the brightness up key repeatedly and disable **Auto-brightness** in **Settings -> Displays**.
2. Connect an external monitor via USB-C/HDMI. If the external display works clearly while the built-in screen shows lines or stays black, the internal **display assembly** is likely faulty.
3. Force restart by holding the power button for 10 seconds.""",
    },
    {
        "doc_id": "KB-006",
        "category": IssueCategory.PERFORMANCE_SOFTWARE.value,
        "model": "NexaBook Ultra 13",
        "title": "System Lag, Failed OS Updates, and Degraded SSD (SMART_BAD_SECTORS)",
        "content": """# System Lag, Failed OS Updates, and Degraded SSD
**Category:** performance_software | **Model:** NexaBook Ultra 13 | **Error Code:** SMART_BAD_SECTORS | **Source:** Synthetic KB

## Symptoms
Severe system lag, app crashes, or NexaOS 23.1 update failures. Telemetry may show low SMART disk health (`SMART_BAD_SECTORS`).

## Safe Self-Service Steps
1. Check **Settings -> Storage** and ensure at least **25 GB of free disk space** is available.
2. Quit memory-heavy applications in **System Monitor**.
3. Run disk check / repair utility on the primary OS volume.

## Escalation Trigger
If SMART disk health drops below 20% with `SMART_BAD_SECTORS`, back up data immediately and route to Dispatch for **nvme ssd** replacement.""",
    },
    {
        "doc_id": "KB-007",
        "category": IssueCategory.INPUT_DEVICES.value,
        "model": "ApexBook Pro 14",
        "title": "Unresponsive Trackpad or Repeating Keys",
        "content": """# Unresponsive Trackpad or Repeating Keys
**Category:** input_devices | **Model:** ApexBook Pro 14 | **Source:** Synthetic KB

## Symptoms
Specific keys double-type or trackpad click/cursor stops responding without liquid exposure.

## Safe Self-Service Steps
1. Test with an external USB/Bluetooth mouse or keyboard to isolate software vs hardware.
2. Check **Settings -> Accessibility -> Pointer Control** to ensure 'Ignore built-in trackpad when mouse is present' is unchecked.
3. Restart the laptop to reload input drivers.

## Escalation Trigger
Any history of liquid spill on the **keyboard deck** must be flagged as hardware failure and routed to Dispatch.""",
    },
]

SYNTHETIC_RESOLVED_CASES = [
    {
        "case_id": "CASE-1001",
        "category": IssueCategory.THERMAL.value,
        "model": "ApexBook Air M2",
        "symptoms": "ApexBook Air M2 running hot at idle (86.5C) after ApexOS 15.1 update with THERMAL_INDEXING_SPIKE",
        "root_cause": "Post-update background indexing loop affecting 19 peer devices (fan healthy)",
        "resolution_steps": [
            "Verified fan_status ok (3400 RPM) and THERMAL_INDEXING_SPIKE in telemetry.",
            "Kept laptop plugged in on a flat desk for 90 minutes to finish indexing.",
            "Performed 30-second full shutdown and restart; idle temp returned to normal.",
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1002",
        "category": IssueCategory.WIFI_NETWORK.value,
        "model": "NexaBook Pro 14",
        "symptoms": "Wi-Fi drops every 10 minutes after NexaOS 24.2 update with WLAN_DRIVER_TIMEOUT",
        "root_cause": "Faulty wireless driver update affecting 14 peer devices",
        "resolution_steps": [
            "Confirmed WLAN_DRIVER_TIMEOUT and 14 peer tags affected.",
            "Renewed DHCP lease and rolled back Wi-Fi driver to prior stable build.",
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1003",
        "category": IssueCategory.POWER_BATTERY.value,
        "model": "ApexBook Air M2",
        "symptoms": "Battery draining 30% overnight in sleep mode",
        "root_cause": "Wake for network access enabled with Bluetooth peripherals",
        "resolution_steps": [
            "Set 'Wake for network access' to Never in Settings -> Battery -> Options.",
            "Verified battery health at 94% Normal.",
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1004",
        "category": IssueCategory.DISPLAY.value,
        "model": "NexaBook Pro 14",
        "symptoms": "Screen flickering when viewing dark backgrounds on battery",
        "root_cause": "Auto-brightness sensor oscillation",
        "resolution_steps": [
            "Disabled Automatically adjust brightness in Display settings.",
            "Restarted laptop; flickering stopped.",
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1005",
        "category": IssueCategory.PERFORMANCE_SOFTWARE.value,
        "model": "NexaBook Ultra 13",
        "symptoms": "NexaOS 23.1 update fails and telemetry shows SMART_BAD_SECTORS (14% disk health)",
        "root_cause": "Degraded NVMe SSD with bad sectors",
        "resolution_steps": [
            "Backed up user data immediately.",
            "Created Dispatch work order for nvme ssd replacement.",
        ],
        "outcome": "dispatched_hardware",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1006",
        "category": IssueCategory.INPUT_DEVICES.value,
        "model": "ApexBook Pro 14",
        "symptoms": "Built-in trackpad stopped moving cursor after disconnecting external mouse",
        "root_cause": "Accessibility setting 'Ignore built-in trackpad' stuck active",
        "resolution_steps": [
            "Navigated via keyboard to Accessibility -> Pointer Control.",
            "Unchecked 'Ignore built-in trackpad when mouse is present'.",
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
]


def generate_files(kb_dir: Path = KB_DIR, cases_file: Path = CASES_FILE) -> None:
    kb_dir.mkdir(parents=True, exist_ok=True)
    cases_file.parent.mkdir(parents=True, exist_ok=True)

    for article in SYNTHETIC_KB_ARTICLES:
        filename = kb_dir / f"{article['doc_id'].lower()}_{article['category']}.md"
        header = (
            f"---\n"
            f"doc_id: {article['doc_id']}\n"
            f"category: {article['category']}\n"
            f"model: {article['model']}\n"
            f"title: {article['title']}\n"
            f"is_synthetic: true\n"
            f"---\n\n"
        )
        filename.write_text(
            header + article["content"].strip() + "\n", encoding="utf-8"
        )

    cases_file.write_text(
        json.dumps(SYNTHETIC_RESOLVED_CASES, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {len(SYNTHETIC_KB_ARTICLES)} KB articles in {kb_dir}")
    print(f"Generated {len(SYNTHETIC_RESOLVED_CASES)} resolved cases in {cases_file}")


if __name__ == "__main__":
    generate_files()
