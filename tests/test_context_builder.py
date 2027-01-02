from context_builder import build_customer_context


def test_build_customer_context():
    state = {
        "customer_context": {
            "device_model": "NexaBook Pro 14",
            "previous_issue": "thermal",
            "resolution": "Cooling fan replaced",
        }
    }

    context = build_customer_context(state)

    assert "NexaBook Pro 14" in context
    assert "thermal" in context
    assert "Cooling fan replaced" in context


def test_build_customer_context_without_history():
    context = build_customer_context({})

    assert context == "No previous support history available."

from context_builder import get_recent_messages


def test_get_recent_messages():
    state = {
        "messages": ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"]
    }

    recent = get_recent_messages(state, limit=3)

    assert recent == ["M6", "M7", "M8"]
    assert len(state["messages"]) == 8

from context_builder import split_conversation_history


def test_split_conversation_history():
    state = {
        "messages": ["M1", "M2", "M3", "M4", "M5", "M6"]
    }

    older, recent = split_conversation_history(state, limit=3)

    assert older == ["M1", "M2", "M3"]
    assert recent == ["M4", "M5", "M6"]

from context_builder import summarize_older_messages


def test_summarize_older_messages():
    def fake_summarizer(previous_summary, messages):
        return "Customer reported overheating."

    state = {
        "messages": ["M1", "M2", "M3", "M4", "M5"],
    }

    result = summarize_older_messages(
        state,
        fake_summarizer,
        limit=2,
    )

    assert result["summary"] == "Customer reported overheating."
    assert result["recent_messages"] == ["M4", "M5"]

def test_skip_summarization():
    def must_not_run(previous_summary,messages):
        raise AssertionError("Summarizer must not run")

    state = {
        "messages": ["M1", "M2"],
        "summary": "Previous summary",
    }

    result = summarize_older_messages(
        state,
        must_not_run,
        limit=6,
    )

    assert result["summary"] == "Previous summary"
    assert result["recent_messages"] == ["M1", "M2"]

from context_builder import summarize_older_messages


def test_summarize_only_new_messages():
    captured = {}

    def fake_summarizer(previous_summary, messages):
        captured["previous"] = previous_summary
        captured["messages"] = messages

        return "Customer reported overheating and fan noise."

    state = {
        "messages": ["M1", "M2", "M3", "M4", "M5", "M6"],
        "summary": "Customer reported overheating.",
        "summary_message_count": 2,
    }

    result = summarize_older_messages(
        state,
        fake_summarizer,
        limit=2,
    )

    assert captured["previous"] == "Customer reported overheating."
    assert captured["messages"] == ["M3", "M4"]
    assert result["summary_message_count"] == 4
    assert result["recent_messages"] == ["M5", "M6"]

def test_skip_already_summarized_messages():
    def must_not_run(previous_summary, messages):
        raise AssertionError("Messages already summarized")

    state = {
        "messages": ["M1", "M2", "M3", "M4", "M5", "M6"],
        "summary": "Customer reported overheating and fan noise.",
        "summary_message_count": 4,
    }

    result = summarize_older_messages(
        state,
        must_not_run,
        limit=2,
    )

    assert result["summary"] == state["summary"]
    assert result["summary_message_count"] == 4
    assert result["recent_messages"] == ["M5", "M6"]


from context_builder import make_summarization_node


def test_summarization_node():
    def fake_summarizer(previous_summary, messages):
        return "Customer reported overheating."

    node = make_summarization_node(
        fake_summarizer,
        limit=2,
    )

    state = {
        "messages": ["M1", "M2", "M3", "M4"],
    }

    result = node(state)

    assert result["summary"] == "Customer reported overheating."
    assert result["summary_message_count"] == 2
    assert "messages" not in result

from context_builder import build_conversation_summary


def test_build_conversation_summary():
    state = {
        "summary": "Customer reported overheating."
    }

    assert build_conversation_summary(state) == (
        "Customer reported overheating."
    )


def test_build_conversation_summary_without_history():
    assert build_conversation_summary({}) == (
        "No earlier conversation summary."
    )