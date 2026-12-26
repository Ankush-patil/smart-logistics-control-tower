# AI Handoff: LSC-012 LangGraph Orchestration

This document is a context handoff for a future AI assistant or contributor.
It records the merged implementation, the current orchestration gap, relevant
contracts, and how to continue the work with the user.

## Working agreement with the user

- The user is learning LangGraph and prefers small, sequential tasks.
- Explain the concept and ask the user to make one small change at a time.
- Review the user's change and test output before suggesting the next step.
- Do not implement the learning task autonomously unless the user explicitly
  asks for implementation.
- Keep planning and code changes separate. The user wants to understand and
  track progress rather than receive a large one-shot implementation.

## Repository status at handoff

- Repository: `Ankush-patil/smart-logistics-control-tower`.
- Local branch: `main`, synced with `origin/main`.
- Current commit: `5efbd24` — merge of PR #29, LSC-009 Dialog Manager.
- Worktree was clean after pulling the merge.
- Two stashes exist:
  - `stash@{0}`: `WIP before syncing merged LSC-009`. This contains the user's
    local pre-merge learning work, including edits to `dialog_manager.py`,
    `graph.py`, `ontology.py` and untracked `test_dialog_manager.py` and
    `test_graph.py`.
  - `stash@{1}`: older WIP on `LSC_007_Cross_agent_foundation`.
- Do not pop or apply either stash wholesale. The first stash overlaps files
  introduced or changed by PR #29. Inspect and recover individual work only if
  the user asks.
- Verified after pulling:
  `uv run pytest -q tests/test_dialog_manager.py tests/test_state.py`
  returned **73 passed**. The full test suite has not yet been run against this
  merge in this session.

## LSC-012 target

The user's story describes a LangGraph workflow that connects classification,
questioning, planning, and dispatch using shared state. The target behaviors are:

- Software issues go through the Dialog Manager and Planner.
- Hardware issues go through the Dialog Manager and Dispatch.
- A failed fix can fall back from Planner to Dispatch.
- Question and tool-call limits are enforced in code.
- State transitions can be inspected for a demo.
- The work should teach graph state, nodes, edges, conditional routing,
  checkpoints, and interrupts, and explain orchestration versus a simple chain.

## Current orchestration status

`laptop-support/graph.py` contains only its module docstring. There is no
compiled application graph yet.

PR #29 added reusable graph-facing pieces to the Dialog Manager, but they are
not wired into `graph.py`:

- `make_dialog_manager_agent(chain)` returns a node callable.
- `ask_probe(state)` appends an `AIMessage`, increments `probe_count`, and
  clears `next_question`.
- `route_after_dm(state)` selects `ask_probe`, `planner`, or `dispatch`.

The merged design is **turn-based**, not LangGraph-interrupt based: the node
returns the question and the graph run ends while waiting for the customer;
the caller later invokes the graph again with the customer's next message.
The state/checkpointer can preserve conversation state by thread. Earlier in
the learning discussion the user chose to explore `interrupt()` and
`Command(resume=...)`, but then chose to stash local work and pull the merged
PR. This interaction-model choice should be explicitly revisited before graph
implementation. To align with the merged Dialog Manager contract, prefer its
turn-based `ask_probe` pattern unless the user specifically wants to learn
interrupt/resume as a separate experiment.

## Existing agents and modules

### Conversational agent

File: [conversational.py](../laptop-support/agents/conversational.py)

- `create_chat_model()` constructs a Groq-compatible `ChatOpenAI` client and
  requires `GROQ_API_KEY`.
- `build_classification_chain(model)` asks for structured
  `ClassificationResult` output.
- `classify_issue(message, chain)` validates nonblank input and invokes the
  supplied chain.
- This agent can be tested with injected/fake chains; tests do not need a real
  API key.

### Dialog Manager agent (LSC-009, merged)

File: [dialog_manager.py](../laptop-support/agents/dialog_manager.py)

- Builds structured output via `build_dialog_chain(model)` and the versioned
  `DIALOG_MANAGER_SYSTEM_PROMPT`.
- `run_dialog_manager(state, chain)` is one step. It builds slots for the
  category/route, preserves prior answers, pre-fills from classifier entities
  and device data, extracts values from the latest reply, and chooses whether
  to ask a follow-up.
- Slot parsing includes deterministic handling for pincode, service mode,
  placeholders, and "I don't know". Without a chain, schema wording and
  rule-based extraction are available.
- It asks only missing required slots, asks at most two slots per question,
  and enforces a maximum of four probes.
- Software questioning stops when `intent_confidence >= 0.85`. This confidence
  is model-produced, not calibrated probability.
- Hardware routes use the dispatch slot schema. Critical severity skips
  probing; high severity routes as hardware and collects dispatch details.
- Invalid/missing LLM question output falls back to schema wording. LLM
  exceptions also fall back to deterministic behavior.
- `make_dialog_manager_agent`, `ask_probe`, and `route_after_dm` are intended
  graph integration seams, not a complete graph.

### Planner agent

File: [planner.py](../laptop-support/agents/planner.py)

- Currently a module docstring only. No planner node/agent implementation.
- Hybrid knowledge retrieval and SQLite-backed support tools exist separately;
  the Planner does not yet orchestrate them.

### Dispatch agent

File: [dispatch.py](../laptop-support/agents/dispatch.py)

- Currently a module docstring only. No dispatch node/agent implementation.
- Dispatch-related tools exist in `mcp_server.py`; the Dispatch agent does not
  yet call them.

### Other support modules

- [state.py](../laptop-support/state.py): `Slot`, `SupportState`,
  `UNKNOWN_SLOT_VALUE`, and checkpoint serializer allowlist. Blank values
  normalize to missing; `"unknown"` counts as filled so the same detail is not
  repeatedly asked.
- [ontology.py](../laptop-support/ontology.py): six issue categories, intents,
  symptoms, extracted entities, `ClassificationResult`, per-category
  `SLOT_SCHEMAS`, hardware `DISPATCH_SLOT_SCHEMA`, generic schema, and
  `DialogDecision`/`SlotUpdate` structured output models.
- [prompts.py](../laptop-support/prompts.py): versioned classification prompts
  and the Dialog Manager system prompt.
- [mcp_server.py](../laptop-support/mcp_server.py): SQLite-backed tools for
  device information, warranty, diagnostics, parts inventory, technician slots,
  dispatch-order creation, and KB search.
- [retrieval.py](../laptop-support/retrieval.py): hybrid KB/resolved-case
  ingestion and search APIs, including `search_knowledge_base`.
- `context_builder.py`, `guardrails.py`, and `memory.py` are currently
  docstring-only placeholders.
- [app.py](../laptop-support/app.py) is a minimal Streamlit foundation page; it
  does not yet provide the customer workflow.
- [demo_dialog.py](../laptop-support/demo_dialog.py) is a manual terminal demo
  of classification plus Dialog Manager turns. It uses a Python loop and a
  live Groq model; it is not LangGraph execution.
- `pages/dispatch.py` is currently a docstring-only placeholder.

## State and routing contracts to preserve

`SupportState` currently contains:

- Conversation: `messages`, `customer_id`, `device`.
- Classification: `category`, `intent`, `intent_confidence`, `entities`,
  `hardware_suspected`, `severity`.
- Dialog Manager: `slots`, `probe_count`, `next_question`, `pending_slots`.
- Future Planner/Dispatch/guardrails: `retrieved`, `plan`, `dispatch_order`,
  `guard_flags`, `resolved`.

The intended graph-level flow from the merged Dialog Manager README is:

```text
conversational -> dialog_manager -> route_after_dm
                                      | ask_probe -> ask_probe -> wait for next customer turn
                                      | planner
                                      | dispatch
```

The complete LSC-012 graph still needs to add the edges/nodes, Planner-failure
fallback, and traceable transitions. Do not claim these paths already work
until the graph and its tests exist.

## Recommended incremental learning plan

Proceed one step at a time and review each step with the user.

### Stage A: Understand and wire the merged turn-based Dialog Manager

1. Read `SupportState` and `run_dialog_manager`; have the user explain which
   fields the node reads and which it updates.
2. Confirm the turn-based interaction model versus `interrupt()` with the user.
   Align with the merged `ask_probe` contract unless they explicitly choose an
   interrupt experiment.
3. Build a tiny `StateGraph(SupportState)` with one Dialog Manager node and
   `START -> dialog_manager -> END`. Use a fake/no LLM chain in the first test.
4. Test that the node's partial updates (`slots`, `next_question`,
   `pending_slots`) are visible in the resulting state.
5. Add `route_after_dm` as a conditional edge. Test the `ask_probe`, `planner`,
   and `dispatch` choices separately.
6. Add the `ask_probe` node; verify it appends an assistant message, increments
   the count once, and respects the four-probe cap.
7. Add a checkpoint to the test graph using `InMemorySaver` and the serializer
   configuration from `state.py`; verify two successive customer turns on the
   same `thread_id` preserve messages and slots.

### Stage B: Build the end-to-end support graph

8. Add an injected classification chain and a `classify` node. Test it with a
   fake chain and verify it updates category, intent, entities, confidence, and
   hardware suspicion.
9. Wire `classify -> dialog_manager`; verify current user message and
   classification fields reach the Dialog Manager.
10. Add a Planner placeholder node and route software cases to it after
    questioning. Keep Planner behavior deterministic/faked initially.
11. Add a Dispatch placeholder node and route hardware/critical cases to it.
    Verify these cases bypass the Planner as intended.
12. Add Planner result state and conditional fallback: failed/unresolved fixes
    route to Dispatch; successful fixes end normally.
13. Add trace entries for each node and selected destination. Test the final
    state/checkpoint trace for the software, hardware, and failed-fix paths.
14. Add tool-call budgeting around Planner/Dispatch tool use only after their
    contracts are clear; test the limit with fake tools.
15. Integrate actual retrieval/MCP calls behind those agent contracts, in
    separate focused steps.
16. Run focused tests, then full pytest/Ruff checks; update the graph explanation
    and demo only after graph behavior is testable.

### Design questions to resolve when reached

- Is `intent_confidence >= 0.85` sufficient to stop software questions when
  required slots remain missing? It is currently a heuristic model output.
- What should happen when the fourth question is used but required slots remain
  unanswered: proceed to Planner with partial information, or take another
  explicit path?
- Which state changes require LangGraph reducers (`add_messages`, trace
  accumulation) versus replacement of the latest value?
- Should the graph use the merged turn-based `ask_probe` interaction or a
  separate interrupt/resume demonstration?

## Useful verification commands

```bash
uv run pytest -q tests/test_dialog_manager.py tests/test_state.py
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

The last observed focused verification was 73 passing tests for
`tests/test_dialog_manager.py` and `tests/test_state.py`. The full suite and Ruff
should be run when graph changes are introduced.
