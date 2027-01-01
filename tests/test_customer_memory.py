from memory import (
    init_customer_memory,
    save_customer_memory,
    get_customer_memory,
)


def test_save_and_retrieve_customer_memory(tmp_path):
    db_path = tmp_path / "customer_memory.db"

    init_customer_memory(db_path)

    save_customer_memory(
        db_path,
        customer_id="CUST-104",
        device_model="NexaBook Pro 14",
        previous_issue="thermal",
        resolution="Cooling fan replaced",
    )

    memory = get_customer_memory(db_path, "CUST-104")

    assert memory["device_model"] == "NexaBook Pro 14"
    assert memory["previous_issue"] == "thermal"
    assert memory["resolution"] == "Cooling fan replaced"

def test_customer_memory_isolation(tmp_path):
    db_path = tmp_path / "customer_memory.db"

    init_customer_memory(db_path)

    save_customer_memory(
        db_path,
        customer_id="CUST-104",
        device_model="NexaBook Pro 14",
        previous_issue="thermal",
        resolution="Cooling fan replaced",
    )

    save_customer_memory(
        db_path,
        customer_id="CUST-105",
        device_model="NexaBook Ultra 13",
        previous_issue="power_battery",
        resolution="Battery replaced",
    )

    memory_a = get_customer_memory(db_path, "CUST-104")
    memory_b = get_customer_memory(db_path, "CUST-105")

    assert memory_a["previous_issue"] == "thermal"
    assert memory_b["previous_issue"] == "power_battery"

    assert memory_a["customer_id"] == "CUST-104"
    assert memory_b["customer_id"] == "CUST-105"

from memory import make_customer_memory_node


def test_customer_memory_node(tmp_path):
    db_path = tmp_path / "customer_memory.db"

    init_customer_memory(db_path)

    save_customer_memory(
        db_path,
        customer_id="CUST-104",
        device_model="NexaBook Pro 14",
        previous_issue="thermal",
        resolution="Cooling fan replaced",
    )

    node = make_customer_memory_node(db_path)

    result = node({"customer_id": "CUST-104"})

    assert result["customer_context"]["previous_issue"] == "thermal"
    assert result["customer_context"]["customer_id"] == "CUST-104"


def test_customer_memory_node_without_id(tmp_path):
    db_path = tmp_path / "customer_memory.db"

    node = make_customer_memory_node(db_path)

    result = node({})

    assert result["customer_context"] == {}