"""Synthetic ground-truth examples for issue classification evaluation."""

from typing import TypedDict

from ontology import IssueCategory


class ExpectedClassification(TypedDict):
    category: IssueCategory
    intent: str
    symptoms: list[str]
    entities: dict[str, str]
    hardware_suspected: bool


class GoldenExample(TypedDict):
    id: str
    message: str
    expected: ExpectedClassification


GOLDEN_DATASET: list[GoldenExample] = [
    {
        "id": "GD-001",
        "message": (
            "My MacBook Air M2 gets very hot when I export videos, but cools down "
            "afterward."
        ),
        "expected": {
            "category": IssueCategory.THERMAL,
            "intent": "thermal.overheating",
            "symptoms": [
                "overheating_during_video_export",
                "cools_after_workload",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "activity": "video export",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-002",
        "message": (
            "My MacBook Pro 14 gets extremely hot even when idle, and the fan makes "
            "a grinding noise."
        ),
        "expected": {
            "category": IssueCategory.THERMAL,
            "intent": "thermal.cooling_failure",
            "symptoms": [
                "overheating_at_idle",
                "fan_grinding_noise",
            ],
            "entities": {
                "model": "MacBook Pro 14",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "GD-003",
        "message": (
            "My MacBook Air M2 keeps disconnecting from my home Wi-Fi, but works "
            "fine on my office network."
        ),
        "expected": {
            "category": IssueCategory.WIFI_NETWORK,
            "intent": "wifi_network.intermittent_connection",
            "symptoms": [
                "intermittent_wifi_disconnects",
                "office_wifi_works",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "network": "home Wi-Fi",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-004",
        "message": (
            "Since I dropped my MacBook Pro 14, Wi-Fi says no hardware installed, "
            "even after restarting."
        ),
        "expected": {
            "category": IssueCategory.WIFI_NETWORK,
            "intent": "wifi_network.adapter_failure",
            "symptoms": [
                "wifi_hardware_not_detected",
                "issue_persists_after_restart",
            ],
            "entities": {
                "model": "MacBook Pro 14",
                "event": "drop",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "GD-005",
        "message": (
            "My MacBook Air M2 battery drains quickly only when I run Zoom video calls."
        ),
        "expected": {
            "category": IssueCategory.POWER_BATTERY,
            "intent": "power_battery.rapid_drain",
            "symptoms": [
                "rapid_battery_drain_during_calls",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "application": "Zoom",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-006",
        "message": (
            "The bottom case of my MacBook Air M1 is bulging near the battery and "
            "the laptop no longer sits flat."
        ),
        "expected": {
            "category": IssueCategory.POWER_BATTERY,
            "intent": "power_battery.battery_swelling",
            "symptoms": [
                "bottom_case_bulging",
                "laptop_not_sitting_flat",
            ],
            "entities": {
                "model": "MacBook Air M1",
                "component": "battery",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "GD-007",
        "message": (
            "After changing the display resolution on my MacBook Pro 14, text looks "
            "too small."
        ),
        "expected": {
            "category": IssueCategory.DISPLAY,
            "intent": "display.resolution_issue",
            "symptoms": [
                "text_too_small_after_resolution_change",
            ],
            "entities": {
                "model": "MacBook Pro 14",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-008",
        "message": (
            "My MacBook Air M2 screen cracked after a fall and now shows vertical "
            "colored lines."
        ),
        "expected": {
            "category": IssueCategory.DISPLAY,
            "intent": "display.physical_damage",
            "symptoms": [
                "cracked_screen",
                "vertical_colored_lines",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "event": "fall",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "GD-009",
        "message": (
            "My MacBook Air M2 becomes slow whenever I open 30 Chrome tabs, but "
            "speeds up when I close them."
        ),
        "expected": {
            "category": IssueCategory.PERFORMANCE_SOFTWARE,
            "intent": "performance_software.slow_performance",
            "symptoms": [
                "slow_performance_with_many_tabs",
                "performance_recovers_after_closing_tabs",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "application": "Chrome",
                "tab_count": "30",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-010",
        "message": (
            "My MacBook Pro 14 keeps freezing and Apple Diagnostics reports a "
            "storage hardware fault."
        ),
        "expected": {
            "category": IssueCategory.PERFORMANCE_SOFTWARE,
            "intent": "performance_software.storage_failure",
            "symptoms": [
                "system_freezing",
                "storage_hardware_fault_reported",
            ],
            "entities": {
                "model": "MacBook Pro 14",
                "diagnostic_tool": "Apple Diagnostics",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "GD-011",
        "message": (
            "My MacBook Air M2 types the wrong symbols after I switched the "
            "keyboard layout to French."
        ),
        "expected": {
            "category": IssueCategory.INPUT_DEVICES,
            "intent": "input_devices.keyboard_layout",
            "symptoms": [
                "incorrect_symbols_after_layout_change",
            ],
            "entities": {
                "model": "MacBook Air M2",
                "keyboard_layout": "French",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "GD-012",
        "message": (
            "After spilling coffee on my MacBook Pro 14, several keyboard keys "
            "stopped responding."
        ),
        "expected": {
            "category": IssueCategory.INPUT_DEVICES,
            "intent": "input_devices.keyboard_failure",
            "symptoms": [
                "unresponsive_keyboard_keys",
            ],
            "entities": {
                "model": "MacBook Pro 14",
                "event": "coffee spill",
            },
            "hardware_suspected": True,
        },
    },
]
