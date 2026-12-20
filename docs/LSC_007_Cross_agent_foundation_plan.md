# LSC-007: Cross-agent Foundation

## Story assignment

- **Epic / Agent:** Cross-agent foundation
- **Primary owner:** Kiran Salunkhe
- **Supporting member:** Ankush Patil
- **Iteration:** 1
- **Day:** 5
- **Estimate:** 5 hours
- **Priority:** Must
- **Status:** Backlog

## Agentic AI learning goal

Understand modular agent projects, configuration, environment setup, and
integration techniques. Use that understanding to establish a shared foundation
that independent agents can safely join.

## Acceptance criteria

- The application starts locally.
- The repository structure exposes each support module clearly.
- At least one end-to-end smoke command documents the development setup.
- The shared configuration and environment setup are externalized.
- The modules can be imported independently without changing the contract
  between agents.
- Integration risks from module boundaries are identified and addressed with
  explicit interfaces or tests.

## Demo / evidence

Run the setup instructions in a clean environment and demonstrate:

1. The application starts.
2. One modular agent or support module is imported independently.
3. The shared graph/state contract is visible in the code.
4. Existing tests pass from a clean configured environment.

## Learning plan

### Step 1: Verify and document the baseline

- Confirm the current branch and a clean, focused worktree.
- Read the project setup instructions and dependency manifest.
- Inventory the existing modules under `laptop-support/`.
- Run the smallest existing tests to establish a baseline.

**Learning output:** Explain which module owns configuration, state, orchestration,
and UI behavior.

### Step 2: Establish the shared module contract

- Inspect `state.py`, `graph.py`, and the files under `agents/`.
- Decide which fields belong in shared LangGraph state.
- Document import boundaries and avoid circular dependencies.
- Keep routing in plain Python code until the graph behavior requires LangGraph.

**Learning output:** Draw or write the data flow from a chat message to an agent
and back.

### Step 3: Add one integration-safe configuration layer

- Externalize environment-dependent values.
- Keep secrets out of source control and documentation.
- Provide safe defaults only where the application does not require a secret.
- Add startup validation with clear, actionable errors.

**Learning output:** Describe which values are configuration and which values
are application state.

### Step 4: Add the first foundation test

- Add a focused test for module imports or shared state construction.
- Add a graph-routing test only after the expected route is explicit.
- Mock external services rather than calling a real model in unit tests.

**Learning output:** Explain why this test protects integration between modules.

### Step 5: Verify end-to-end

- Start the application locally.
- Exercise one non-external-LLM path if available.
- Run the focused test, then the complete test suite.
- Record commands and observed behavior in this plan or the PR description.

**Learning output:** Demonstrate that the foundation is usable by more than one
module, not merely compilable.

## Dependencies

- Repository setup
- Python 3.12 environment
- `uv` dependency management
- Local environment configuration
- Existing modular agent and support package structure

## Definition of done

- The foundation branch contains only scoped documentation and implementation
  changes.
- Setup and verification commands are repeatable.
- Shared contracts and environment configuration are clear.
- Focused foundation tests and the existing suite pass.
- A reviewer can follow this document one step at a time.

## Progress log

### Step 1: Verify and document the baseline — complete

- Working branch: `LSC_007_Cross_agent_foundation`.
- Baseline command: `uv run pytest`.
- Result: **15 tests passed**.
- The project uses Python 3.12 and declares LangGraph, Pydantic, Streamlit,
  python-dotenv, and other support dependencies in `pyproject.toml`.
- Initial boundary finding: `state.py`, `graph.py`, and the four agent modules
  currently contain only module docstrings. `ontology.py` already defines the
  six issue categories and keeps hardware suspicion as a separate flag.
- The architecture reference proposes a shared state covering messages,
  customer/device, intent, hardware/severity, slots, probe count, retrieval,
  plan, guard flags, resolution, and dispatch order.

### Step 2: Establish the shared module contract — complete

- The first slice uses `TypedDict(total=False)` so graph inputs and node updates
  can provide only the fields they currently know.
- `messages` uses LangGraph's `add_messages` reducer to append messages.
- `Slot` uses Pydantic validation and represents a missing value as
  `str | None`.
- Kept only conversation and dialog-routing fields in this first state version;
  customer profiles, retrieval, planning, and dispatch data can be added when
  those modules need them.
- `tests/test_state.py` exercises a graph invocation that starts with only
  `messages`.
- Verification: `uv run pytest` — **17 passed**.

### Step 3: Inspect configuration and environment usage — complete

- `GROQ_API_KEY` is required to create the conversational model; missing or
  blank values produce a clear error.
- `LAPTOP_SUPPORT_DB_PATH` is optional and defaults to
  `laptop-support/data/laptop_support.db`.
- Updated `README.md` to document the database override and its default. Secret
  values remain local and are not documented.
- Added focused tests for the database path default and environment override.
- Verification: `uv run pytest tests/test_mcp_server.py` — **5 passed**.

### Step 4: Verify the complete foundation — complete

- Full-suite verification after the state and configuration tests were added:
  `uv run pytest` — **65 passed**.
- State, environment-path configuration, and existing support-module tests pass
  together.

### Step 5: Verify local startup — complete

- Ran `uv run --env-file .env streamlit run laptop-support/app.py`.
- The Streamlit process starts and the minimal foundation page runs as expected.
- The page imports shared state and ontology modules without invoking an
  external model.

### Final verification — complete

- The updated Streamlit command started successfully. WSL could not launch the
  browser automatically (`gio` limitation); the server printed its local URL
  and stopped cleanly with Ctrl+C.
- `uv run pytest` — **65 passed**.
- `git diff --cached --name-only` returned no staged files.
- The worktree still contains unstaged edits; review their scope before staging
  or committing.
