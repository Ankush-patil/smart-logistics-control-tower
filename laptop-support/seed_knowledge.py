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
        "model": "MacBook Air M2",
        "title": "Overheating and High CPU After macOS Update (Spotlight Indexing)",
        "content": """# Overheating and High CPU After macOS Update
**Category:** thermal | **Model:** MacBook Air M2 | **Source:** Synthetic KB

## Symptoms
Laptop feels warm or hot even when idle, especially within 24–72 hours after a macOS update.

## Safe Self-Service Steps
1. Open **Activity Monitor** (Spotlight -> Activity Monitor -> CPU tab) and check if `mds`, `mds_stores`, or `mdworker` is using high CPU. This indicates Spotlight is re-indexing after the update.
2. Keep the laptop plugged into power on a hard, flat surface (avoid beds or cushions) for 1 to 2 hours so indexing completes.
3. Perform a clean shutdown: click Apple menu -> **Shut Down**, wait 30 seconds, and power back on to reset thermal management.

## Escalation Trigger
If temperature remains high after indexing finishes or fans/chassis emit burning odors, route to Dispatch.""",
    },
    {
        "doc_id": "KB-002",
        "category": IssueCategory.THERMAL.value,
        "model": "All Models",
        "title": "General Thermal Throttling and Loud Fan Noise Diagnostics",
        "content": """# General Thermal Throttling and Loud Fan Noise Diagnostics
**Category:** thermal | **Model:** All Models | **Source:** Synthetic KB

## Symptoms
Loud fan spin, warm palm rest, or sluggish performance under light workloads.

## Safe Self-Service Steps
1. Ensure air vents along the hinge and bottom chassis are unobstructed and on a flat desk.
2. Open **Activity Monitor** and sort by **% CPU** to quit runaway browser tabs or background processes.
3. Update macOS to the latest minor patch to resolve known background daemon loops.

## Safety Warning
Never advise the customer to open the bottom case or use compressed air inside internal components.""",
    },
    {
        "doc_id": "KB-003",
        "category": IssueCategory.WIFI_NETWORK.value,
        "model": "MacBook Pro 14",
        "title": "Wi-Fi Toggle Unresponsive or Frequent Disconnects (Error: No Hardware Installed / DHCP)",
        "content": """# Wi-Fi Toggle Unresponsive or Frequent Disconnects
**Category:** wifi_network | **Model:** MacBook Pro 14 | **Source:** Synthetic KB

## Symptoms
Wi-Fi refuses to turn on, drops every few minutes, or shows self-assigned IP while other devices on the same router work normally.

## Safe Self-Service Steps
1. Toggle Wi-Fi off and on from Control Center; if greyed out, restart the laptop.
2. Go to **System Settings -> Network -> Wi-Fi -> Details -> TCP/IP** and click **Renew DHCP Lease**.
3. Remove and re-add the Wi-Fi network (Forget This Network), then reconnect.
4. Boot into **Safe Mode** to check if third-party VPN or firewall software is blocking the interface.

## Escalation Trigger
If Wi-Fi hardware still shows 'No Hardware Installed' in System Information, suspect wireless card failure and route to Dispatch.""",
    },
    {
        "doc_id": "KB-004",
        "category": IssueCategory.POWER_BATTERY.value,
        "model": "MacBook Pro 16",
        "title": "Laptop Not Charging or Battery Draining Rapidly",
        "content": """# Laptop Not Charging or Battery Draining Rapidly
**Category:** power_battery | **Model:** MacBook Pro 16 | **Source:** Synthetic KB

## Symptoms
MagSafe or USB-C charging indicator does not light up, or battery drains rapidly on sleep.

## Safe Self-Service Steps
1. Inspect the USB-C / MagSafe port for lint and test a different wall outlet and known-good cable.
2. Check **System Settings -> Battery -> Battery Health**. If status says 'Service Recommended', battery replacement is required.
3. Disable 'Wake for network access' under **Battery -> Options** to stop sleep drain.

## Critical Safety Rule
If the customer reports a swollen battery, warped trackpad, or burning smell, instruct them to stop using and unplug the device immediately and route directly to Dispatch.""",
    },
    {
        "doc_id": "KB-005",
        "category": IssueCategory.DISPLAY.value,
        "model": "MacBook Air M2",
        "title": "Screen Flickering or Black Display Troubleshooting",
        "content": """# Screen Flickering or Black Display Troubleshooting
**Category:** display | **Model:** MacBook Air M2 | **Source:** Synthetic KB

## Symptoms
Internal display flickers, dims unexpectedly, or stays black while keyboard backlight turns on.

## Safe Self-Service Steps
1. Press the brightness up key repeatedly and disable **True Tone** and **Automatically adjust brightness** in **System Settings -> Displays**.
2. Connect an external monitor via USB-C/HDMI. If the external display works clearly while the built-in screen shows lines or stays black, internal display hardware is likely faulty.
3. Force restart by holding the power button for 10 seconds.""",
    },
    {
        "doc_id": "KB-006",
        "category": IssueCategory.PERFORMANCE_SOFTWARE.value,
        "model": "All Models",
        "title": "System Lag, App Crashes, and Failed OS Updates",
        "content": """# System Lag, App Crashes, and Failed OS Updates
**Category:** performance_software | **Model:** All Models | **Source:** Synthetic KB

## Symptoms
Spinning beachball, frequent app crashes, or macOS installer failing with storage errors.

## Safe Self-Service Steps
1. Check **System Settings -> General -> Storage** and ensure at least **25 GB of free disk space** is available.
2. Quit memory-heavy applications in **Activity Monitor -> Memory** where Memory Pressure is red.
3. Run **Disk Utility -> First Aid** on the Macintosh HD volume.""",
    },
    {
        "doc_id": "KB-007",
        "category": IssueCategory.INPUT_DEVICES.value,
        "model": "MacBook Pro 14",
        "title": "Unresponsive Trackpad or Repeating Keys",
        "content": """# Unresponsive Trackpad or Repeating Keys
**Category:** input_devices | **Model:** MacBook Pro 14 | **Source:** Synthetic KB

## Symptoms
Specific keys double-type or trackpad click/cursor stops responding without liquid exposure.

## Safe Self-Service Steps
1. Test with an external USB/Bluetooth mouse or keyboard to isolate software vs hardware.
2. Check **System Settings -> Accessibility -> Pointer Control** to ensure 'Ignore built-in trackpad when mouse is present' is unchecked.
3. Restart the laptop to reload HID input drivers.

## Escalation Trigger
Any history of liquid spill on the keyboard/trackpad must be flagged as hardware failure and routed to Dispatch.""",
    },
]

SYNTHETIC_RESOLVED_CASES = [
    {
        "case_id": "CASE-1001",
        "category": IssueCategory.THERMAL.value,
        "model": "MacBook Air M2",
        "symptoms": "MacBook Air M2 running hot at idle 1 day after macOS Sonoma update",
        "root_cause": "Post-update Spotlight mds_stores indexing loop",
        "resolution_steps": [
            "Verified mds_stores at 180% CPU in Activity Monitor.",
            "Kept laptop plugged in on desk for 90 minutes to finish indexing.",
            "Performed 30-second full shutdown and restart; idle temp returned to normal."
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1002",
        "category": IssueCategory.WIFI_NETWORK.value,
        "model": "MacBook Pro 14",
        "symptoms": "Wi-Fi drops every 10 minutes after update; phone and iPad stay connected",
        "root_cause": "Stale DHCP lease and corrupted Wi-Fi network profile",
        "resolution_steps": [
            "Renewed DHCP lease in Network -> Wi-Fi -> TCP/IP.",
            "Forgot network profile and reconnected with fresh WPA3 handshake."
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1003",
        "category": IssueCategory.POWER_BATTERY.value,
        "model": "MacBook Pro 16",
        "symptoms": "Battery draining 30% overnight in sleep mode",
        "root_cause": "Wake for network access enabled with Bluetooth peripherals",
        "resolution_steps": [
            "Set 'Wake for network access' to Never in System Settings -> Battery -> Options.",
            "Verified battery health at 94% Normal."
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1004",
        "category": IssueCategory.DISPLAY.value,
        "model": "MacBook Air M2",
        "symptoms": "Screen flickering when viewing dark backgrounds on battery",
        "root_cause": "Auto-brightness and True Tone sensor oscillation",
        "resolution_steps": [
            "Disabled Automatically adjust brightness and True Tone in Displays settings.",
            "Restarted laptop; flickering stopped."
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1005",
        "category": IssueCategory.PERFORMANCE_SOFTWARE.value,
        "model": "MacBook Air M2",
        "symptoms": "macOS update fails to install and system is slow",
        "root_cause": "Only 6 GB free SSD space causing swap thrashing",
        "resolution_steps": [
            "Cleared 32 GB of old Downloads and Xcode caches.",
            "Ran Disk Utility First Aid and retried update successfully."
        ],
        "outcome": "resolved_self_service",
        "is_synthetic": True,
    },
    {
        "case_id": "CASE-1006",
        "category": IssueCategory.INPUT_DEVICES.value,
        "model": "MacBook Pro 14",
        "symptoms": "Built-in trackpad stopped moving cursor after disconnecting external mouse",
        "root_cause": "Accessibility setting 'Ignore built-in trackpad' stuck active",
        "resolution_steps": [
            "Navigated via keyboard to Accessibility -> Pointer Control.",
            "Unchecked 'Ignore built-in trackpad when mouse or wireless trackpad is present'."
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
        filename.write_text(header + article["content"].strip() + "\n", encoding="utf-8")

    cases_file.write_text(
        json.dumps(SYNTHETIC_RESOLVED_CASES, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Generated {len(SYNTHETIC_KB_ARTICLES)} KB articles in {kb_dir}")
    print(f"Generated {len(SYNTHETIC_RESOLVED_CASES)} resolved cases in {cases_file}")


if __name__ == "__main__":
    generate_files()
