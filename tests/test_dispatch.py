import asyncio

import pytest
from agents.dispatch import (
    can_create_dispatch_order,
    create_order,
    determine_dispatch_action,
    lookup_diagnostics,
    lookup_parts,
    lookup_technician_slots,
    lookup_warranty,
    run_dispatch,
    run_dispatch_async,
    validate_dispatch_input,
)


def test_dispatch_rejects_missing_serial():
    state = {"device": {"model": "MacBook Pro M2"}}

    with pytest.raises(
        ValueError,
        match="Dispatch requires a device serial number",
    ):
        validate_dispatch_input(state)


def test_dispatch_accepts_valid_serial():
    state = {
        "device": {
            "serial": "ABC123",
            "model": "MacBook Pro M2",
        }
    }

    validate_dispatch_input(state)


def test_lookup_warranty():
    def fake_check_warranty(serial):
        return {
            "serial": serial,
            "active": True,
        }

    state = {
        "device": {"serial": "XYZ789"},
    }

    warranty = lookup_warranty(state, fake_check_warranty)

    assert warranty["serial"] == "XYZ789"
    assert warranty["active"] is True


def test_lookup_diagnostics():
    def fake_run_diagnostics(serial):
        return {
            "serial": serial,
            "fault_detected": True,
            "part": "battery",
        }

    state = {
        "device": {"serial": "XYZ789"},
    }

    result = lookup_diagnostics(state, fake_run_diagnostics)

    assert result["serial"] == "XYZ789"
    assert result["fault_detected"] is True
    assert result["part"] == "battery"


def test_lookup_parts():
    def fake_check_parts(part_name, region):
        return {
            "part_name": part_name,
            "region": region,
            "available": True,
            "quantity": 5,
        }

    result = lookup_parts(
        part_name="battery",
        region="Pune",
        check_parts_fn=fake_check_parts,
    )

    assert result["part_name"] == "battery"
    assert result["region"] == "Pune"
    assert result["available"] is True
    assert result["quantity"] == 5


def test_lookup_technician_slots():
    def fake_get_slots(pincode_region, service_mode):
        return {
            "slots": [
                {
                    "slot_id": "SLOT-001",
                    "window": "Monday 10–12",
                }
            ]
        }

    result = lookup_technician_slots(
        region="Pune",
        service_mode="onsite",
        get_slots_fn=fake_get_slots,
    )

    assert result["slots"][0]["slot_id"] == "SLOT-001"
    assert result["slots"][0]["window"] == "Monday 10–12"


@pytest.mark.parametrize(
    "approved, available, slots, expected",
    [
        (True, True, [{"slot_id": "SLOT-001"}], True),
        (False, True, [{"slot_id": "SLOT-001"}], False),
        (True, False, [{"slot_id": "SLOT-001"}], False),
        (True, True, [], False),
    ],
)
def test_can_create_dispatch_order(approved, available, slots, expected):
    result = can_create_dispatch_order(
        warranty_approved=approved,
        parts_available=available,
        slots=slots,
    )

    assert result is expected


@pytest.mark.parametrize(
    "approved, available, slots, expected",
    [
        (False, True, [{"slot_id": "S1"}], "review"),
        (True, False, [{"slot_id": "S1"}], "await_parts"),
        (True, True, [], "await_slot"),
        (True, True, [{"slot_id": "S1"}], "create_order"),
    ],
)
def test_determine_dispatch_action(approved, available, slots, expected):
    action = determine_dispatch_action(
        warranty_approved=approved,
        parts_available=available,
        slots=slots,
    )

    assert action == expected


def test_create_order():
    def fake_create_order(**kwargs):
        return {
            "order_id": "WO-001",
            "serial": kwargs["serial"],
        }

    details = {
        "serial": "XYZ789",
        "customer_id": "CUST-001",
    }

    result = create_order(details, fake_create_order)

    assert result["order_id"] == "WO-001"
    assert result["serial"] == "XYZ789"


def test_run_dispatch_creates_order():
    def fake_device(serial):
        return {"serial": serial, "model": "MacBook Pro M2"}

    def fake_warranty(serial):
        return {"active": True}

    def fake_diagnostics(serial):
        return {"fault_detected": True, "part": "battery"}

    def fake_parts(part_name, region):
        return {"available": True}

    def fake_slots(pincode_region, service_mode):
        return {"slots": [{"slot_id": "S1"}]}

    def fake_create_order(**kwargs):
        return {"order_id": "WO-001"}

    state = {
        "device": {"serial": "XYZ789"},
    }

    result = run_dispatch(
        state,
        fake_device,
        fake_warranty,
        fake_diagnostics,
        fake_parts,
        fake_slots,
        fake_create_order,
        region="Pune",
        service_mode="onsite",
        order_details={
            "serial": "XYZ789",
            "customer_id": "CUST-001",
        },
    )

    assert result["action"] == "create_order"
    assert result["order"]["order_id"] == "WO-001"


def test_run_dispatch_waits_for_slot():
    def fake_device(serial):
        return {"serial": serial}

    def fake_warranty(serial):
        return {"active": True}

    def fake_diagnostics(serial):
        return {"fault_detected": True, "part": "battery"}

    def fake_parts(part_name, region):
        return {"available": True}

    def fake_slots(pincode_region, service_mode):
        return {"slots": []}

    def fake_create_order(**kwargs):
        raise AssertionError("Order must not be created")

    state = {
        "device": {"serial": "XYZ789"},
    }

    result = run_dispatch(
        state,
        fake_device,
        fake_warranty,
        fake_diagnostics,
        fake_parts,
        fake_slots,
        fake_create_order,
        region="Pune",
        service_mode="onsite",
        order_details={},
    )

    assert result["action"] == "await_slot"
    assert result["order"] is None


def test_run_dispatch_requires_review():
    def fake_device(serial):
        return {"serial": serial}

    def fake_warranty(serial):
        return {"active": False}

    def fake_diagnostics(serial):
        return {"fault_detected": True, "part": "battery"}

    def fake_parts(part_name, region):
        return {"available": True}

    def fake_slots(pincode_region, service_mode):
        return {"slots": [{"slot_id": "S1"}]}

    def fake_create_order(**kwargs):
        raise AssertionError("Order must not be created")

    state = {
        "device": {"serial": "XYZ789"},
    }

    result = run_dispatch(
        state,
        fake_device,
        fake_warranty,
        fake_diagnostics,
        fake_parts,
        fake_slots,
        fake_create_order,
        region="Pune",
        service_mode="onsite",
        order_details={},
    )

    assert result["action"] == "review"
    assert result["order"] is None


def test_run_dispatch_reviews_missing_fault():
    def fake_device(serial):
        return {"serial": serial}

    def fake_warranty(serial):
        return {"active": True}

    def fake_diagnostics(serial):
        return {
            "fault_detected": False,
            "part": None,
        }

    def must_not_run(**kwargs):
        raise AssertionError("Tool must not be called")

    state = {
        "device": {"serial": "XYZ789"},
    }

    result = run_dispatch(
        state,
        fake_device,
        fake_warranty,
        fake_diagnostics,
        must_not_run,  # parts
        must_not_run,  # slots
        must_not_run,  # order
        region="Pune",
        service_mode="onsite",
        order_details={},
    )

    assert result["action"] == "review"
    assert result["order"] is None


def test_run_dispatch_reviews_missing_part():
    def fake_device(serial):
        return {"serial": serial}

    def fake_warranty(serial):
        return {"active": True}

    def fake_diagnostics(serial):
        return {"fault_detected": True, "part": None}

    def must_not_run(**kwargs):
        raise AssertionError("Tool must not be called")

    result = run_dispatch(
        {"device": {"serial": "XYZ789"}},
        fake_device,
        fake_warranty,
        fake_diagnostics,
        must_not_run,
        must_not_run,
        must_not_run,
        region="Pune",
        service_mode="onsite",
        order_details={},
    )

    assert result["action"] == "review"
    assert result["order"] is None


class FakeDispatchClient:
    def __init__(self, overrides=None):
        self.calls = []
        self.responses = {
            "get_device_info": {
                "found": True,
                "serial": "NXB-PRO-104",
                "customer_id": "CUST-104",
                "model": "NexaBook Pro 14",
                "pincode": "400001",
            },
            "check_warranty": {
                "found": True,
                "status": "active",
            },
            "run_diagnostics": {
                "found": True,
                "hardware_fault_detected": True,
                "fleet_software_issue": False,
                "diagnosis": "CONFIRMED_HARDWARE_FAULT",
            },
            "check_parts_inventory": {
                "available": True,
                "parts": [{"part_name": "cooling fan", "stock_qty": 5}],
            },
            "get_technician_slots": {
                "slots": [
                    {
                        "slot_id": "SLT-003",
                        "slot_window": "Wed 10:00–12:00",
                        "queue_name": "Mumbai Fort",
                    }
                ],
            },
            "create_dispatch_order": {
                "created": True,
                "work_order": {"work_order_id": "WO-001"},
            },
        }

        if overrides:
            self.responses.update(overrides)

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))

        if name not in self.responses:
            raise AssertionError(f"Unexpected tool: {name}")

        class Result:
            isError = False
            content = []

        result = Result()
        result.structuredContent = self.responses[name]
        return result


def execute_dispatch(client, *, approved=True):
    return asyncio.run(
        run_dispatch_async(
            {
                "category": "thermal",
                "device": {"serial": "NXB-PRO-104"},
            },
            client,
            part_name="cooling fan",
            service_approved=approved,
            service_mode="onsite",
        )
    )


def test_async_dispatch_creates_order():
    client = FakeDispatchClient()

    result = execute_dispatch(client)

    assert result["action"] == "created"
    assert result["order"]["work_order_id"] == "WO-001"
    assert [name for name, _ in client.calls] == [
        "get_device_info",
        "check_warranty",
        "run_diagnostics",
        "check_parts_inventory",
        "get_technician_slots",
        "create_dispatch_order",
    ]

    order_args = client.calls[-1][1]

    assert order_args["serial"] == "NXB-PRO-104"
    assert order_args["customer_id"] == "CUST-104"
    assert order_args["part_name"] == "cooling fan"
    assert order_args["slot_id"] == "SLT-003"
    assert order_args["queue_name"] == "Mumbai Fort"


@pytest.mark.parametrize(
    "overrides, expected_action, last_tool",
    [
        ({"get_device_info": {"found": False}}, "review", "get_device_info"),
        ({"check_warranty": {"found": False}}, "review", "check_warranty"),
        (
            {
                "run_diagnostics": {
                    "found": True,
                    "hardware_fault_detected": False,
                }
            },
            "review",
            "run_diagnostics",
        ),
        (
            {"check_parts_inventory": {"available": False}},
            "await_parts",
            "check_parts_inventory",
        ),
        (
            {"get_technician_slots": {"slots": []}},
            "await_slot",
            "get_technician_slots",
        ),
        (
            {"get_technician_slots": {"slots": [{"slot_id": "S1"}]}},
            "review",
            "get_technician_slots",
        ),
    ],
)
def test_async_dispatch_stops_before_order(overrides, expected_action, last_tool):
    client = FakeDispatchClient(overrides)

    result = execute_dispatch(client)

    assert result["action"] == expected_action
    assert result["order"] is None
    assert client.calls[-1][0] == last_tool
    assert all(name != "create_dispatch_order" for name, _ in client.calls)


def test_async_dispatch_requires_approval():
    client = FakeDispatchClient()

    result = execute_dispatch(client, approved=False)

    assert result["action"] == "review"
    assert result["order"] is None
    assert client.calls[-1][0] == "check_warranty"


def test_async_dispatch_order_not_created():
    client = FakeDispatchClient({"create_dispatch_order": {"created": False}})

    result = execute_dispatch(client)

    assert result["action"] == "review"
    assert result["order"] is None


