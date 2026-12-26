# LSC-012 — LangGraph Orchestration

## Implementation

- Connected the Conversational Agent to the Dialog Manager.
- Added conditional routing for probing, planning and dispatch.
- Integrated fake Planner and Dispatch nodes.
- Added successful-fix and failed-fix routing.
- Added checkpointing and conversation isolation.
- Preserved state across customer turns.
- Enforced the four-question limit.
- Enforced the ten-tool-call limit with a fake tool.
- Added execution tracing.

## Verification

- Full pytest suite: 160 passed
- Ruff lint: All checks passed
- Ruff format: 54 files already formatted

## Verified paths

1. New case → Classify → Dialog Manager
2. Missing information → Ask Probe → End turn
3. Follow-up → Dialog Manager
4. Software case → Planner
5. Hardware case → Dispatch
6. Failed fix → Planner → Dispatch
7. Successful fix → End
8. Tool limit reached → Tool blocked

## Limitations

- Planner and Dispatch are simulated.
- Classification was tested with a fake chain.
- Checkpoints use in-memory storage in tests.
- Tool-budget exhaustion currently raises ValueError.
- Customer fix outcomes are supplied in tests.

## Future integration

Connect the real Planner, Dispatch and MCP tools through
their agreed interfaces when available.