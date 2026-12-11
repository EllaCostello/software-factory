# Software factory runner

The runner accepts one issue task at a time, works in its own clone under
`runner/work/`, and saves completed results under `runner/results/`. It does
not modify the checkout running the API.

## Run

Install the dependencies and set a secret token plus an installed/authenticated
GitHub Copilot CLI:

```sh
python -m pip install -r runner/requirements.txt
export RUNNER_TOKEN='replace-with-a-secret'
uvicorn runner.app:app
```

Run a single Uvicorn worker because task exclusivity is coordinated in-process.
The runner gets the clone URL from the repository's `origin` remote; set
`RUNNER_REPOSITORY` to override it.

The CLI command, prompt arguments, and tool allow/deny lists are configured in
`runner/agent_config.json`. Its default Copilot permissions allow file writes
and `pytest` only, and explicitly deny `git push` and `git commit`. The runner
itself performs the commit and push after a successful `STATUS: DONE` and
detected changes, using the message `factory: issue N`. A DONE response with no
changes is recorded as stuck. Agent execution is terminated after 30 minutes.

## API

All endpoints require `X-Runner-Token` to match `RUNNER_TOKEN`.

- `POST /task` accepts `{"issue": 123, "title": "...", "body": "...", "comments": ["..."]}`.
  It returns `202` immediately; an already-running task returns `409`.
- `GET /results` lists finished, unacknowledged result records.
- `POST /ack/{issue}` acknowledges a result; an unknown issue returns `404`.
- `GET /health` returns `{"status": "ok"}`.

The prompt gives the title, original body as context, and comments in that
order. It treats the `SPECIFICATION` comment as the task and later `HUMAN` or
`AGENT QUESTION` comments as answers/corrections that must be followed, then
includes `AGENTS.md` and the required final STATUS line.

Each `runner/results/N.json` record has exactly these fields for n8n:
`issue`, `title`, `status` (`done`, `question`, or `stuck`), `message`,
`branch`, `started`, `finished`, and `output_tail` (the final 3000 output
characters). Acknowledgements are persisted as marker files beside the
records. Each finished task also appends its issue, status, and timestamps to
`runner/metrics.csv`.

Run the runner tests with:

```sh
pytest runner/
```
