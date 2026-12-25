# Smart Logistics Control Tower

## 1. Prerequisites

Install the following before setting up the project:

- Git
- Python 3.12
- [uv](https://docs.astral.sh/uv/)

Verify the tools:

```bash
git --version
python --version
uv --version
```

To let uv manage the project Python version, uv can download Python automatically:

```bash
uv python install 3.12
```

## 2. Initial setup

Clone the repository and move into the project directory:

```bash
git clone <repository-url>
cd smart-logistics-control-tower
```

Create or confirm the working branch:

```bash
git switch feature/laptop-support-scaffold
git pull --ff-only
```

Use uv to create the local virtual environment and install the locked dependencies:

```bash
uv sync --locked
```

The `.python-version` file selects Python 3.12. The `.venv` directory is local to each developer and should not be committed. The `uv.lock` file is committed so everyone gets the same dependency versions.

### 2.1 Environment variables

The conversational agent uses Groq. Create a local `.env` file in the repository root:

```dotenv
GROQ_API_KEY=your-groq-api-key
```

The model factory reads `GROQ_API_KEY` from the process environment; it does not load `.env` automatically. When running a command that needs the model, pass the file to uv with `--env-file .env`, or export `GROQ_API_KEY` in your shell.

The SQLite database path can optionally be overridden with `LAPTOP_SUPPORT_DB_PATH`. If it is unset, the application uses `laptop-support/data/laptop_support.db`. For example, to use a separate local database while running commands from the repository root, add this to `.env`:

```dotenv
LAPTOP_SUPPORT_DB_PATH=./laptop-support/data/laptop_support-dev.db
```

Relative database paths are resolved from the process's current working directory.

Never commit real API keys or credentials. Keep secret values in `.env`, `.env.local`, or the environment/secret manager used by the team.

### 2.2 Verify the setup

Check that uv is using the project environment and that core imports work:

```bash
uv run python --version
uv run pytest -q tests/test_ontology.py
```

## 3. Branching strategy

Use short-lived branches based on the main development branch:

```text
main
└── feature/<user-story-or-short-description>
    └── optionally, task/<task-description>
```

Recommended workflow:

1. Start from the latest base branch:

   ```bash
   git switch main
   git pull --ff-only
   ```

2. Create a feature branch using the user-story number:

   ```bash
   git switch -c feature/LSC-001-conversational-agent
   ```

3. Keep the branch focused on one user story or task.
4. Pull or rebase updates from `main` regularly.
5. Run tests before pushing.
6. Push the branch and open a pull request for peer review.
7. Delete the feature branch after it has been merged.

Example branch names:

- `feature/LSC-001-conversational-agent`
- `fix/LSC-014-timeout-handling`
- `docs/LSC-020-onboarding-guide`

## 4. Commit format

Use this format for commit messages:

```text
[userstory number]:userstory description- task performed
```

Examples:

```text
[LSC-000]:Create project structure- add uv-compatible framework
[LSC-001]:Conversational Agent- define the six-category taxonomy
[LSC-002]:Retrieval Agent- add resolved-case search tests
```

Guidelines:

- Use the Jira/user-story number, such as `LSC-000`, inside brackets.
- Keep the user-story description concise.
- Describe the actual implementation or task after the hyphen.
- Use an imperative, positive description.
- Do not commit secrets, generated virtual environments, cache files, or local configuration.

Example commit:

```bash
git add pyproject.toml uv.lock README.md
git commit -m "[LSC-000]:Create project structure- add uv-compatible framework"
```

## 5. Test case strategy

Tests should live in `tests/` and follow the `test_*.py` or `*_test.py` naming conventions.

Use the following test levels:

- **Unit tests:** validate individual functions, classes, taxonomy values, parsing, and guardrail behavior.
- **Integration tests:** validate interactions between agents, graph routing, the MCP server, database access, retrieval, and external services.
- **Streamlit tests:** validate UI state and page behavior where possible without a live external API.
- **Evaluation tests:** compare agent responses against curated examples in `laptop-support/data/resolved_cases.json`.
- **Regression tests:** add a test whenever fixing a bug, including the previously failing input and expected result.

Write tests that are:

- Deterministic and independent of developer machines.
- Fast by default.
- Mocked at external boundaries such as OpenAI and network services.
- Clear about the setup, action, and expected result.
- Small enough to isolate failures.

## 6. Test execution with uv

Install the project's runtime and development dependencies from the lockfile:

```bash
uv sync --locked
```

Run the complete test suite:

```bash
uv run pytest
```

Run a specific test file:

```bash
uv run pytest tests/test_ontology.py
```

Run a specific test:

```bash
uv run pytest tests/test_ontology.py::test_issue_categories
```

Run tests with useful debugging output:

```bash
uv run pytest -v
uv run pytest -x
uv run pytest --maxfail=1
```

### 6.1 Linting and formatting with Ruff

Ruff is a development dependency declared in `pyproject.toml` and pinned in
`uv.lock`. Use it to check lint rules and keep Python formatting consistent:

```bash
uv run ruff check .
uv run ruff format --check .
```

To automatically fix supported lint issues and format Python files:

```bash
uv run ruff check --fix .
uv run ruff format .
```

Add future development dependencies through uv:

```bash
uv add --dev <package-name>
```

For pull requests, run at least the complete test suite and confirm it passes before requesting review.

## 7. Running the application

Start the Streamlit support application:

```bash
uv run --env-file .env streamlit run laptop-support/app.py
```

Streamlit normally prints a local URL such as `http://localhost:8501`. Open that URL in a browser.

Start the FastMCP server entry point:

```bash
uv run python laptop-support/mcp_server.py
```

Run an ad-hoc Python module or script inside the uv environment:

```bash
uv run python <path-to-script.py>
```

If dependencies change, refresh the lockfile and environment before rerunning:

```bash
uv lock
uv sync --locked
```

## 8. Before opening a pull request

Run these checks from the repository root:

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pytest
git --no-pager diff --check
git --no-pager status
```

Review the diff, confirm no secrets or generated files are included, and then push the feature branch.

## 10. Dialog Manager (LSC-009)

`laptop-support/agents/dialog_manager.py` fills the slot schema for the detected issue and asks only for missing details, with **at most four questions**. It follows the Conversational agent pattern: a versioned prompt in `prompts.py`, a Pydantic output (`DialogDecision` in `ontology.py`) and `build_dialog_chain(model)`. Plain code enforces the rules, so they still hold when the LLM misbehaves.

- **Slot schemas** (`ontology.py`): `SLOT_SCHEMAS` has required and optional slots per category, in priority order.
  - `DISPATCH_SLOT_SCHEMA` (serial, damage type, pincode, service mode, preferred slot) replaces the category schema when `hardware_suspected` is true.
  - `GENERIC_SLOT_SCHEMA` is used when the category is unknown.
- **State** (`state.py`): `SupportState` and `Slot` (LSC-002). A slot counts as filled once it has a value, including `"unknown"`, so it is never asked again.
- **One step** (`run_dialog_manager(state, chain)`):
  1. Builds slots, keeping earlier answers and pre-filling from classifier `entities` and `device`. `device["serial"]` is set by the input guard.
  2. The LLM extracts values from the latest reply. Unknown slot names, masked placeholders like `[SERIAL]` and invalid values are rejected. Pincode, service mode and "I don't know" also have deterministic rules.
  3. It decides whether to ask:
     - only about missing **required** slots;
     - at most 2 per question;
     - only while `probe_count < 4`;
     - on the software route, only while `intent_confidence < 0.85`. The hardware route always collects the dispatch slots.
  4. It uses the LLM's question only if it targets valid missing slots; otherwise it falls back to the schema wording. An LLM error also falls back.
- **Graph pieces for LSC-012:** the `make_dialog_manager_agent(chain)` node, the `ask_probe` node (sends the question and increments `probe_count`), and the `route_after_dm` router. Critical severity routes to Dispatch with no probing; high severity (a liquid spill) uses the dispatch slots, so serial and pincode are asked first. For checkpointers, pass `JsonPlusSerializer(allowed_msgpack_modules=CHECKPOINT_ALLOWED_TYPES)` from `state.py` so `Slot` is restored without warnings.

```text
conversational -> dialog_manager -> route_after_dm --ask_probe--> ask_probe -> output_guard -> END (wait for reply)
                                                  \--planner---> planner
                                                  \--dispatch--> dispatch
```

Run:

```bash
uv run pytest -q tests/test_dialog_manager.py tests/test_state.py
uv run python laptop-support/demo_dialog.py   # live, needs GROQ_API_KEY
```
