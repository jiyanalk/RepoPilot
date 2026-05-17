# RepoPilot

RepoPilot is a repository maintenance agent scaffold built around the future integration of the OpenHands Software Agent SDK.

## Project Positioning

RepoPilot focuses on repository-level automation:

- Accept a user task
- Reproduce issues by running tests
- Call an agent backend to modify code
- Re-run tests for verification
- Generate Git diff, trace logs, and Markdown repair reports

This initial version only creates the engineering scaffold. It does not integrate OpenHands SDK yet and does not implement complex agent logic.

## Core Goals

1. Build a clean Python project structure for repository maintenance workflows.
2. Reserve clear module boundaries for CLI, orchestration, prompt building, workspace execution, reporting, tracing, and evaluation.
3. Isolate future OpenHands integration behind a backend abstraction layer.
4. Prepare the project for a staged implementation path from local scaffold to full agent workflow.

## Current Status

- MVP workflow with mock backend is implemented.
- Initial/final test execution is implemented.
- Git diff/status collection is implemented.
- Markdown repair report generation is implemented.
- JSONL trace logging is implemented.
- OpenHands SDK integration is implemented for the local workspace path.

## OpenHands Backend

### Installation

Install the base project dependencies first:

```bash
pip install -r requirements.txt
```

The OpenHands backend in this repo expects the Python packages `openhands-sdk` and `openhands-tools`, which are included in `requirements.txt`.

### Environment Configuration

Create a `.env` file from `.env.example` and configure at least:

```text
LLM_PROVIDER=openai
LLM_MODEL=gpt-4.1
LLM_API_KEY=your_api_key
OPENHANDS_WORKSPACE_TYPE=local
```

Optional:

```text
LLM_BASE_URL=
```

`LLM_MODEL` follows the LiteLLM naming convention used by OpenHands. If you set `LLM_MODEL` to just `gpt-4.1`, RepoPilot prefixes it with `LLM_PROVIDER`, producing `openai/gpt-4.1`.

### Running the OpenHands Backend

Run RepoPilot against the demo repository with:

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend openhands \
  --trace \
  --verbose
```

### Current Scope

- Current implementation only supports `OPENHANDS_WORKSPACE_TYPE=local`.
- Docker and remote workspaces are roadmap items.
- OpenHands SDK integration is isolated inside `repopilot/backends/openhands_backend.py`.

## Development Stages

1. Project scaffold and Python package layout
2. CLI entrypoint and argument parsing
3. Workspace command execution helpers
4. Example bug repository for demo tasks
5. Git diff collection and reporting
6. Trace logging and execution records
7. RepoPilotAgent orchestration flow
8. Backend abstraction with mock and OpenHands backends
9. OpenHands SDK integration
10. Evaluation runner, metrics, and documentation polish
