# Laptop Support Copilot — progress and repository guide

Reviewed on 2026-12-26 against `main` at `5efbd24` in Smart Logistics Control Tower.

**The terminal demo can classify an issue, ask follow-up questions and choose
where the case should go. It stops at that decision.** A customer cannot yet
receive a troubleshooting plan or book a technician through the conversation.
The database, search engine and booking tools can run independently.

## Follow one customer through the system

Suppose a customer says “My laptop keeps losing Wi-Fi.” In
[demo_dialog.py](../laptop-support/demo_dialog.py), the classifier reads the
first message. The Dialog Manager records details in named fields called
*slots*. If it needs more information, the terminal prints a question and
accepts the next reply. The Python loop ends when the router chooses a destination.

| Stage | What runs today | What remains |
| --- | --- | --- |
| Customer input | The terminal accepts messages. Streamlit displays startup information. | Connect an interactive chat to a persistent conversation thread. |
| Classification | The demo copies the category, intent, confidence, entities and hardware flag into shared state. | Wrap classification in a graph node. Decide how severity enters state. The demo sets it to `None`, so severity-based overrides cannot fire there. |
| Follow-up | The Dialog Manager asks about up to two slots per question, with a four-question cap. | Save the question and answers between graph runs. Resume the same case when the customer replies. |
| Software route | The demo prints `planner`. Search can retrieve articles and resolved cases separately. | Use retrieved evidence to propose steps with citations, then capture whether they worked. |
| Hardware route | The demo prints `dispatch`. A separate tool can create a work order and book a slot. | Check eligibility, parts and availability, create the order and return its details to the customer. |
| Failed fix | There is no customer feedback step after a plan. | Route an unsuccessful fix to Dispatch and retain the diagnostic history. |

### Target workflow in the architecture

```text
First message → Input guard → Classifier
                              ↓
                              Dialog Manager
                              ├─ More details needed → Ask → End turn
                              │   Next reply on same thread → Dialog Manager
                              ├─ Software → Planner → Customer confirms outcome
                              │                        ├─ Fixed → Close
                              │                        └─ Failed → Dispatch
                              └─ Hardware or critical → Dispatch → Work order
```

The diagram shows the allowed input path. Blocked inputs bypass classification.
The target sends blocked replies, plans and dispatch results through an output
guard before returning them. Neither guard is implemented.

**One design decision affects how questions work.** The architecture uses
LangGraph `interrupt()` to pause a running graph. The diagram above shows the
current Dialog Manager convention of ending a turn and starting another with
the reply. Choose one approach and test that a resumed question counts once.

Critical severity
skips questions. High severity uses hardware questions when details are missing.
The [graph module](../laptop-support/graph.py) still contains only a docstring.

## User story tracker

**20 stories reviewed · 6 implemented · 9 partial · 5 open.** These totals describe implementation progress, independent of formal sign-off.

The [architecture](./laptop_support_architecture.html) describes the target.
The [user story workbook](./Laptop_Support_Copilot_Agentic_AI_User_Stories%20%281%29.xlsx)
lists all 20 stories as **Backlog**. The assessment below compares each story's
acceptance criteria with the reviewed code. It leaves the workbook unchanged.

- **Implemented** means the main behavior exists in code with supporting tests or documented checks.
- **Partial** means some acceptance criteria are missing or unverified.
- **Open** means the main deliverable is absent, even if supporting tools exist.


### Iteration 1 — Foundations

| Story | Owner | Code status | Evidence | Remaining work or demo |
| --- | --- | --- | --- | --- |
| LSC-001 · Classification | Kiran Salunkhe | Implemented | Validated output covers six categories and all requested fields. There are 12 golden examples. | Show the live JSON results and explain confidence on all 12. |
| LSC-002 · Shared state | Ankush Patil | Partial | Slots, message merging and serialization are tested. The question counter is named `probe_count`. | Agree how to record the route, currently returned separately. Validate a complete state before and after a reply. |
| LSC-003 · Knowledge ingestion | Chandan | Implemented | Ingestion tests populate both Qdrant collections with metadata in memory. | Verify the persistent index with a query. Scale the 7 articles and 6 cases toward the architecture’s approximate 40 and 200. |
| LSC-004 · Support database | Prakash Panda | Implemented | Repeatable SQLite seed, relationship checks and work-order booking tests exist. | Use the documented SQL walkthrough to demonstrate the relationships. |
| LSC-005 · Hybrid search | Chandan | Implemented | BM25 and dense search use RRF with k=60, model/category filters and default top-three reranking. | Compare keyword, dense and hybrid results. Add an explicit device-model filter test. |
| LSC-006 · MCP tools | Prakash Panda | Partial | All seven tools are registered. Tests cover diagnostics and booking. | Verify schemas and failure cases through a client for all seven. Expose the model filter in `search_kb` and distinguish retrieval errors from empty results. |
| LSC-007 · Foundation | Kiran Salunkhe | Implemented | The [foundation log](./LSC_007_Cross_agent_foundation_plan.md) records startup and import checks. Setup and test commands exist. | Repeat setup in a clean environment and address the Ruff findings below. |

### Iteration 2 — Agents and integration

| Story | Owner | Code status | Evidence | Remaining work or demo |
| --- | --- | --- | --- | --- |
| LSC-008 · Conversational agent | Kiran Salunkhe | Partial | The classifier validates structured output and rejects blank messages. | Include a conversation summary and define fallbacks for malformed or low-confidence results. Test ambiguous input. |
| LSC-009 · Dialog Manager | Ankush Patil | Implemented | Tests cover missing slots, grouped questions, preserved answers and the four-question cap. | Show a multi-turn state trace. Decide whether high confidence may bypass missing required slots. |
| LSC-010 · Planner | Chandan | Open | Search works independently. The agent file contains only a docstring. | Use slots and evidence to produce ordered, cited steps. Reject unsupported steps and ask whether the fix worked. |
| LSC-011 · Dispatch | Pratik Khetan | Open | Dispatch slots and booking tools exist. Merge `6e56d43` added MCP tools. The agent file is empty apart from its docstring. | Require complete details and successful warranty, stock and technician checks before booking. Return order details and test failed checks. |
| LSC-012 · Orchestration | Ankush Patil | Partial | The dialog node, router and question cap exist. No application graph runs. | Connect software, hardware and failed-fix paths. Enforce the 10-call budget and trace state changes. |
| LSC-013 · Memory and context | Ankush Patil | Partial | Message merging and slot serialization work in tests. | Persist threads across restarts, retrieve customer history, summarize older turns, scope each prompt and redact traces. Write confirmed fixes back to case memory. |
| LSC-014 · Guardrails | Prakash Panda | Open | The guardrails module is a placeholder. Slot cleanup alone covers only individual values. | Mask personal data, block injection and unrelated requests, enforce citations and hardware safety responses, and test safe and unsafe inputs. |
| LSC-015 · Terminal integration | Kiran Salunkhe | Partial | The demo prints classification, slots and routing, then exits. | Complete both journeys and failed-fix fallback. Log tool calls safely, handle errors and record both runs. |

### Iteration 3 — UI, evaluation and release

| Story | Owner | Code status | Evidence | Remaining work or demo |
| --- | --- | --- | --- | --- |
| LSC-016 · Streamlit chat | Pratik Khetan | Partial | The startup page displays state and module information. | Connect chat to graph sessions and display replies, errors and agent/tool traces. |
| LSC-017 · Dispatch queue | Pratik Khetan | Open | The page is a placeholder. SQLite stores orders. | Show status, priority, issue, customer/device and service details. Find an order created through chat. |
| LSC-018 · Evaluation | Pratik Khetan | Partial | The CLI measures classifier accuracy, extraction and latency on single messages. | Build about 50 scripted chats, report workflow metrics below and demonstrate three fixes. |
| LSC-019 · Tuning | Chandan | Partial | Versioned prompts and evaluation scripts exist. | Compare versions, review weak intents and retrieval misses, rerun fixes and label synthetic data in reports. |
| LSC-020 · Release demo | Kiran Salunkhe | Open | Component demos exist. The three complete scenarios are unverified. | Rehearse overheating, Wi-Fi and coffee-spill dispatch. Freeze code, record a backup and disclose limitations and synthetic data in the 15-minute demo. |

**LSC-018 metrics still needed** include hardware-routing precision and recall,
slot-fill F1, probe-limit compliance, retrieval Recall@3 and MRR, faithfulness,
helpfulness, guardrail block rate, end-to-end latency and deflection rate.

**Before closing a story**, check the workbook’s Definition of Done for PR and
review evidence, tests including failure paths, setup and interface notes,
an owner walkthrough and reproducible evidence attached to the issue.
This review did not verify external issue attachments or approvals.

## Verification at this revision

| Check | Result |
| --- | --- |
| `.venv/bin/python -m pytest -q` | **136 passed** across nine test modules. No application graph test exists. |
| `.venv/bin/ruff check .` | **6 findings** — one import sorting issue in `app.py` and five import placement issues across `mcp_server.py`, `test_database.py` and `test_mcp_server.py`. |
| `.venv/bin/ruff format --check .` | **12 files** need formatting. |

The live Groq demo and interactive UI were not exercised in this review.

## Recommended next step

For Ankush Patil, the remaining sequence is to settle the LSC-002 route field,
use the tested LSC-009 dialog logic in LSC-012, then add LSC-013 persistence.
LSC-012 depends on LSC-008 through LSC-011. Fake nodes allow routing tests
while Planner and Dispatch are unfinished. LSC-015 needs the real graph,
memory and guardrails before the UI and workflow evaluations can be verified.

Start LSC-012 with one test in `tests/test_graph.py`. Supply a classified
Wi-Fi case and a fake dialog chain to a graph with just
`START → dialog_manager → END`. Verify the returned state keeps the original
customer message and contains the expected slot update and follow-up question.
This proves a node can update part of the shared state before adding routing.
The [learning path](#suggested-continuation-langgraph-learning-path) breaks
the remaining work into small steps.

## Local work outside the review

- Stashes:
  - `stash@{0}` — `WIP before syncing merged LSC-009`; user's pre-merge local
    work in `dialog_manager.py`, `graph.py`, `ontology.py` and untracked
    Dialog Manager/graph tests. It overlaps files from the merged PR.
  - `stash@{1}` — older WIP on `LSC_007_Cross_agent_foundation`.
- Do not pop/apply the stashes indiscriminately. The merged PR supersedes some
  pre-merge work; inspect and recover only what the user requests.

## Repository layout

```text
.
├── README.md
├── pyproject.toml
├── uv.lock
├── docs/
│   ├── laptop_support_architecture.html
│   ├── Laptop_Support_Copilot_Agentic_AI_User_Stories (1).xlsx
│   ├── LSC_007_Cross_agent_foundation_plan.md
│   ├── AI_Handoff_LSC_012_LangGraph_Orchestration.md
│   └── AI_Handoff_Repository_Codebase.md
├── laptop-support/
│   ├── agents/
│   ├── data/
│   ├── docs/
│   ├── laptop_support_architecture.html
│   ├── Laptop_Support_Copilot_Agentic_AI_User_Stories (1).xlsx
│   ├── pages/
│   └── support modules (classification, state, retrieval, MCP, evaluation)
└── tests/
```

## Root-level files

- [README.md](../README.md): Python/uv setup, environment variables, branch and
  commit conventions, app/MCP run commands, and LSC-009 Dialog Manager notes.
- [pyproject.toml](../pyproject.toml): Python 3.12+, runtime dependencies,
  development dependencies, pytest import path, and Ruff configuration.
- [uv.lock](../uv.lock): pinned dependency resolution; use `uv sync --locked`
  after changing dependencies.
- [LSC_007_Cross_agent_foundation_plan.md](./LSC_007_Cross_agent_foundation_plan.md):
  historical story plan/progress. Prefer current source and tests if its older
  progress statements differ from the merged code.

## `laptop-support/` module guide

### Agents

#### `agents/conversational.py` — implemented

- Creates a Groq-compatible chat model using `GROQ_API_KEY`.
- Builds a structured classification chain returning `ClassificationResult`.
- `classify_issue()` rejects blank input and invokes an injected chain.
- Unit tests use fake models/chains and do not need API credentials.

#### `agents/dialog_manager.py` — implemented as a reusable agent step

Merged by PR #29 (LSC-009). It is not yet wired into `graph.py`.

- Builds the structured-output chain with `build_dialog_chain()`.
- `run_dialog_manager()` chooses category or dispatch slot schemas, preserves
  known values, uses classifier entities/device data to prefill slots, reads
  recent messages, processes the latest customer reply, and produces a
  follow-up question when appropriate.
- Deterministic handling exists for blank/masked values, pincode, service mode,
  and "I don't know".
- The LLM may extract slot updates and phrase questions; ordinary code checks
  that the requested slots are valid and enforces limits.
- At most two slots are asked about in one question and at most four probes are
  allowed. Software questioning stops at confidence `>= 0.85`; this is an
  uncalibrated model-produced score, not a measured probability.
- Hardware uses a dispatch-specific schema. Critical severity skips probing;
  high severity routes as hardware and can collect dispatch details.
- `make_dialog_manager_agent()`, `ask_probe()`, and `route_after_dm()` are
  reusable graph seams.
- `ask_probe()` appends an `AIMessage`, increments `probe_count`, clears
  `next_question`, and returns an update. The merged design is **turn-based**:
  the caller later invokes the workflow with the next customer message. It does
  not call LangGraph `interrupt()`.

#### `agents/planner.py` — placeholder

Only a module docstring exists. Retrieval and support tools exist elsewhere, but
there is no Planner agent/node that combines them into a plan.

#### `agents/dispatch.py` — placeholder

Only a module docstring exists. Database/MCP dispatch operations exist, but
there is no Dispatch agent/node that invokes them.

#### `agents/__init__.py`

Package docstring only.

### Shared state, ontology, and prompts

- [state.py](../laptop-support/state.py):
  - `Slot` is a Pydantic model. Blank values normalize to missing; the sentinel
    `"unknown"` counts as filled, preventing repeated questions.
  - `SupportState` is the TypedDict shared by future graph nodes. `messages`
    uses LangGraph's `add_messages` reducer.
  - `CHECKPOINT_ALLOWED_TYPES` configures the JSON-plus serializer to persist
    `Slot` values with a checkpointer.
- [ontology.py](../laptop-support/ontology.py):
  - Six issue categories, supported intents, symptom labels, extracted entity
    fields, and validated `ClassificationResult`.
  - Per-category ordered `SLOT_SCHEMAS`, plus hardware dispatch and generic
    schemas. `slot_schema_for()` selects the correct schema.
  - `SlotSpec`, `SlotUpdate`, and `DialogDecision` define slot/question
    interfaces.
- [prompts.py](../laptop-support/prompts.py): versioned classification prompts
  and the Dialog Manager system prompt.
- [graph.py](../laptop-support/graph.py): module docstring only; no graph builder,
  node registration, edges, conditional routing, or graph trace yet.

### Application and user interface

- [app.py](../laptop-support/app.py): minimal Streamlit foundation page. It
  displays basic state/module information; it is not an interactive support
  chat yet.
- [pages/dispatch.py](../laptop-support/pages/dispatch.py): placeholder.
- [pages/evals.py](../laptop-support/pages/evals.py): placeholder.
- [pages/__init__.py](../laptop-support/pages/__init__.py): package docstring.
- [demo_classification.py](../laptop-support/demo_classification.py): manual
  live classification demo; requires a configured Groq key.
- [demo_dialog.py](../laptop-support/demo_dialog.py): manual live classification
  plus Dialog Manager loop. It uses a Python loop, not LangGraph, and requires a
  configured Groq key.

### Database and MCP tools

- [database.py](../laptop-support/database.py):
  - Creates/reuses a SQLite schema for customers, devices, warranties,
    telemetry, parts inventory, technician slots, and work orders.
  - `seed_db()` creates repeatable synthetic data.
  - `create_work_order()` validates the issue category, inserts a work order,
    and books an optional technician slot.
  - Default DB path is `laptop-support/data/laptop_support.db`; override with
    `LAPTOP_SUPPORT_DB_PATH`.
- [mcp_server.py](../laptop-support/mcp_server.py): FastMCP server with seven
  tools: `get_device_info`, `check_warranty`, `run_diagnostics`,
  `check_parts_inventory`, `get_technician_slots`, `create_dispatch_order`,
  and `search_kb`. DB-backed behavior is covered with temporary SQLite
  databases in tests. `search_kb` delegates to retrieval when available.
- The MCP server and tools are not yet called by the Planner/Dispatch agent
  nodes because those agents and the graph are not implemented.

### Retrieval and synthetic knowledge

- [retrieval.py](../laptop-support/retrieval.py):
  - Ingests Markdown KB articles and JSON resolved cases into local Qdrant
    collections.
  - Supports dense embeddings, BM25 sparse search, reciprocal-rank fusion,
    metadata filtering by category/model, optional cross-encoder reranking, and
    top-k results.
  - `search_knowledge_base()` is the interface used by the MCP `search_kb` tool.
- [seed_knowledge.py](../laptop-support/seed_knowledge.py): generates synthetic
  KB Markdown and resolved-case JSON.
- `data/kb/`: seven checked-in Markdown examples plus a KB README.
- [resolved_cases.json](../laptop-support/data/resolved_cases.json): synthetic
  resolved-case records used by retrieval/evaluation.
- Local Qdrant data is stored under `laptop-support/qdrant_db` by default.

### Classification evaluation

- [golden_dataset.py](../laptop-support/golden_dataset.py): 12 labeled
  classification examples spanning the six categories.
- [unseen_dataset.py](../laptop-support/unseen_dataset.py): a separate set of
  held-out examples for evaluation experiments.
- [evaluate_classifier.py](../laptop-support/evaluate_classifier.py):
  - Evaluates a supplied classification chain against a dataset.
  - Reports execution success, category/intent/hardware accuracy, symptom/entity
    extraction metrics, latency summaries, and a JSON-serializable report.
  - CLI execution uses the live classifier and therefore requires credentials.
- [evals.py](../laptop-support/evals.py) and `pages/evals.py` are placeholders;
  they are not the evaluation implementation.

### Placeholder/future support modules

These currently contain only module docstrings:

- [context_builder.py](../laptop-support/context_builder.py)
- [guardrails.py](../laptop-support/guardrails.py)
- [memory.py](../laptop-support/memory.py)

Their docstrings describe intended context-building, input/output validation,
and memory responsibilities, but no behavior should be assumed.

### Story and component documentation

- `laptop-support/docs/LSC-004-database.md` and
  `laptop-support/docs/lsc_004_story_closure_demo_evidence.md`: SQLite schema,
  setup, seed data, and LSC-004 evidence.
- `laptop-support/docs/LSC-006-mcp-server.md` and
  `laptop-support/docs/LSC-006-story-closure.md`: FastMCP interfaces and
  LSC-006 evidence.
- [AI_Handoff_LSC_012_LangGraph_Orchestration.md](./AI_Handoff_LSC_012_LangGraph_Orchestration.md):
  narrower LSC-012 learning/work handoff. This repository-wide guide is the
  broader entry point.

## Tests

Tests are under `tests/` and use pytest. Most external/model boundaries are
mocked; DB tests use temporary SQLite files.

| Test file | Main area |
| --- | --- |
| `test_conversational.py` | Classification prompt, model configuration, chain, input validation |
| `test_dialog_manager.py` | Slot schemas/filling, extraction, question policy, probe cap and routes |
| `test_ontology.py` | Categories and classification validation |
| `test_state.py` | Slot semantics, reducers, and checkpoint serialization |
| `test_database.py` | SQLite schema, seeding, joins, work orders and slot booking |
| `test_mcp_server.py` | Tool registration, diagnostics, warranty/parts/dispatch |
| `test_retrieval.py` | Ingestion/search, category filtering, BM25 and result ranking |
| `test_golden_dataset.py` | Golden-set completeness and category coverage |
| `test_evaluate_classifier.py` | Evaluation records, error behavior, metrics and reports |

There is currently no tracked `test_graph.py` on `main`. A pre-merge
`test_graph.py` is in `stash@{0}` and expected the older local graph work; do
not assume it matches the merged Dialog Manager.

## Setup and useful commands

Prerequisites: Python 3.12 and `uv`. Dependencies are declared in
`pyproject.toml` and pinned in `uv.lock`.

```bash
uv sync --locked
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

The model factory reads `GROQ_API_KEY` from the process environment. It does not
automatically load `.env`; use `uv run --env-file .env ...` for model-backed
commands. Start the minimal UI with:

```bash
uv run --env-file .env streamlit run laptop-support/app.py
```

Start the MCP server with:

```bash
uv run python laptop-support/mcp_server.py
```

## Suggested continuation: LangGraph learning path

Each step can be reviewed and tested independently.

1. Read `SupportState`, then explain what a node receives and what a partial
   state update means.
2. Confirm the conversation-turn model. PR #29 is turn-based: `ask_probe`
   appends an assistant question and returns; the next user message arrives in a
   later graph invocation. The user earlier expressed interest in
   `interrupt()`/`Command(resume=...)`; choose deliberately before implementing.
3. Build a minimal graph with one Dialog Manager node and
   `START -> dialog_manager -> END`; test that its state updates are returned.
4. Add `route_after_dm` as a conditional edge and test each destination.
5. Add `ask_probe`; test the message reducer and question counter.
6. Add a checkpointer/thread test proving state persists between customer turns.
7. Add the injected classification node and connect it to Dialog Manager.
8. Add a fake Planner, then test software routing and successful completion.
9. Add a fake Dispatch node and test hardware/critical routing.
10. Add the Planner-failure-to-Dispatch conditional route.
11. Add state trace entries and verify traces for software, hardware, and failed
    fix scenarios.
12. Add tool-call limits and real retrieval/MCP integrations only after the
    Planner/Dispatch node contracts are clear.
13. Update demo/UI/docs and run focused tests, full pytest, and Ruff.

Open policy questions to decide with the user when relevant:

- The `0.85` classifier confidence threshold is not calibrated probability.
  Should it stop questioning if required slots remain missing?
- If the four-question limit is reached with required details unanswered,
  should the Planner proceed with partial information or should another route
  be taken?
- Should LSC-012 follow the merged turn-based interaction or implement a
  separate interrupt/resume learning example?
