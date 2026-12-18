from golden_dataset import GoldenExample
from ontology import IssueCategory


UNSEEN_DATASET: list[GoldenExample] = [
    {
        "id": "UD-001",
        "message": "My ASUS Vivobook gets hot while exporting videos in Premiere Pro, but returns to normal temperature once the export finishes.",
        "expected": {
            "category": IssueCategory.THERMAL,
            "intent": "thermal.overheating",
            "symptoms": [
                "overheating_during_video_export",
                "cools_after_workload",
            ],
            "entities": {
                "model": "ASUS Vivobook",
                "application": "Premiere Pro",
                "activity": "video export",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-002",
        "message": "Even with no programs running, my Acer Swift 3 becomes unusually hot and its fan produces a grinding sound.",
        "expected": {
            "category": IssueCategory.THERMAL,
            "intent": "thermal.cooling_failure",
            "symptoms": [
                "overheating_at_idle",
                "fan_grinding_noise",
            ],
            "entities": {
                "model": "Acer Swift 3",
                "component": "fan",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "UD-003",
        "message": "My HP EliteBook repeatedly loses its home Wi-Fi connection. At work, the wireless connection is stable.",
        "expected": {
            "category": IssueCategory.WIFI_NETWORK,
            "intent": "wifi_network.intermittent_connection",
            "symptoms": [
                "intermittent_wifi_disconnects",
                "office_wifi_works",
            ],
            "entities": {
                "model": "HP EliteBook",
                "network": "home Wi-Fi",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-004",
        "message": "After my Dell Inspiron fell off the desk, the Wi-Fi adapter disappeared from Device Manager. Rebooting did not help.",
        "expected": {
            "category": IssueCategory.WIFI_NETWORK,
            "intent": "wifi_network.adapter_failure",
            "symptoms": [
                "wifi_hardware_not_detected",
                "issue_persists_after_restart",
            ],
            "entities": {
                "model": "Dell Inspiron",
                "event": "fall",
                "component": "Wi-Fi adapter",
                "diagnostic_tool": "Device Manager",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "UD-005",
        "message": "My Lenovo Yoga loses battery charge unusually fast during Microsoft Teams video calls.",
        "expected": {
            "category": IssueCategory.POWER_BATTERY,
            "intent": "power_battery.rapid_drain",
            "symptoms": [
                "rapid_battery_drain_during_calls",
            ],
            "entities": {
                "model": "Lenovo Yoga",
                "application": "Microsoft Teams",
                "activity": "video calls",
                "component": "battery",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-006",
        "message": "The underside of my HP Envy is bulging around the battery, causing the laptop to wobble on a flat desk.",
        "expected": {
            "category": IssueCategory.POWER_BATTERY,
            "intent": "power_battery.battery_swelling",
            "symptoms": [
                "bottom_case_bulging",
                "laptop_not_sitting_flat",
            ],
            "entities": {
                "model": "HP Envy",
                "component": "battery",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "UD-007",
        "message": "I increased the screen resolution on my Surface Laptop 5 and now all the text appears tiny.",
        "expected": {
            "category": IssueCategory.DISPLAY,
            "intent": "display.resolution_issue",
            "symptoms": [
                "text_too_small_after_resolution_change",
            ],
            "entities": {
                "model": "Surface Laptop 5",
                "activity": "increasing screen resolution",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-008",
        "message": "My Acer Nitro 5 fell from a table. The screen is cracked and vertical colored stripes are visible.",
        "expected": {
            "category": IssueCategory.DISPLAY,
            "intent": "display.physical_damage",
            "symptoms": [
                "cracked_screen",
                "vertical_colored_lines",
            ],
            "entities": {
                "model": "Acer Nitro 5",
                "event": "fall",
                "component": "screen",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "UD-009",
        "message": "My Dell Latitude becomes sluggish with 40 Edge tabs open. Closing those tabs restores normal performance.",
        "expected": {
            "category": IssueCategory.PERFORMANCE_SOFTWARE,
            "intent": "performance_software.slow_performance",
            "symptoms": [
                "slow_performance_with_many_tabs",
                "performance_recovers_after_closing_tabs",
            ],
            "entities": {
                "model": "Dell Latitude",
                "application": "Edge",
                "tab_count": "40",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-010",
        "message": "My HP ProBook frequently freezes. HP Hardware Diagnostics reports a storage hardware failure.",
        "expected": {
            "category": IssueCategory.PERFORMANCE_SOFTWARE,
            "intent": "performance_software.storage_failure",
            "symptoms": [
                "system_freezing",
                "storage_hardware_fault_reported",
            ],
            "entities": {
                "model": "HP ProBook",
                "diagnostic_tool": "HP Hardware Diagnostics",
                "component": "storage",
            },
            "hardware_suspected": True,
        },
    },
    {
        "id": "UD-011",
        "message": "Since switching my Lenovo IdeaPad keyboard layout to German, pressing certain keys produces unexpected symbols.",
        "expected": {
            "category": IssueCategory.INPUT_DEVICES,
            "intent": "input_devices.keyboard_layout",
            "symptoms": [
                "incorrect_symbols_after_layout_change",
            ],
            "entities": {
                "model": "Lenovo IdeaPad",
                "keyboard_layout": "German",
            },
            "hardware_suspected": False,
        },
    },
    {
        "id": "UD-012",
        "message": "I accidentally spilled tea on my ASUS ROG laptop, and several keyboard keys no longer respond.",
        "expected": {
            "category": IssueCategory.INPUT_DEVICES,
            "intent": "input_devices.keyboard_failure",
            "symptoms": [
                "unresponsive_keyboard_keys",
            ],
            "entities": {
                "model": "ASUS ROG",
                "event": "tea spill",
                "component": "keyboard",
            },
            "hardware_suspected": True,
        },
    },
]