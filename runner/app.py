from __future__ import annotations

import csv
import hmac
import json
import logging
import os
import signal
import subprocess
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel


LOGGER = logging.getLogger(__name__)
RUNNER_DIR = Path(__file__).resolve().parent
REPOSITORY_DIR = RUNNER_DIR.parent
WORK_DIR = RUNNER_DIR / "work"
RESULTS_DIR = RUNNER_DIR / "results"
METRICS_PATH = RUNNER_DIR / "metrics.csv"
AGENT_CONFIG_PATH = RUNNER_DIR / "agent_config.json"
AGENT_TIMEOUT_SECONDS = 30 * 60

app = FastAPI(
    title="Software Factory Runner",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)
_task_lock = threading.Lock()
_task_running = False


class TaskRequest(BaseModel):
    issue: int
    title: str
    body: str
    comments: list[str]


def parse_status(output: str) -> tuple[str, str] | None:
    """Return the status and message from the final STATUS line, if valid."""
    status_lines = [
        line.strip()
        for line in output.splitlines()
        if line.strip().startswith("STATUS:")
    ]
    if not status_lines:
        return None

    last_line = status_lines[-1]
    if last_line == "STATUS: DONE":
        return "done", ""
    for prefix, status in (
        ("STATUS: QUESTION: ", "question"),
        ("STATUS: STUCK: ", "stuck"),
    ):
        if last_line.startswith(prefix) and last_line[len(prefix) :].strip():
            return status, last_line[len(prefix) :].strip()
    return None


def _require_token(
    x_runner_token: str | None = Header(default=None, alias="X-Runner-Token"),
) -> None:
    expected = os.environ.get("RUNNER_TOKEN")
    if not expected:
        raise HTTPException(status_code=503, detail="RUNNER_TOKEN is not configured")
    if x_runner_token is None or not hmac.compare_digest(x_runner_token, expected):
        raise HTTPException(status_code=401, detail="Invalid runner token")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_agent_config() -> dict[str, Any]:
    with AGENT_CONFIG_PATH.open(encoding="utf-8") as config_file:
        config = json.load(config_file)
    required = {
        "command",
        "args",
        "allow_tools",
        "deny_tools",
        "allow_tool_args",
        "deny_tool_args",
    }
    if not isinstance(config, dict) or not required.issubset(config):
        raise ValueError(f"{AGENT_CONFIG_PATH} is missing required settings")
    if not isinstance(config["command"], str) or not config["command"]:
        raise ValueError("Agent command must be a non-empty string")
    for key in ("args", "allow_tools", "deny_tools", "allow_tool_args", "deny_tool_args"):
        if not isinstance(config[key], list) or not all(
            isinstance(value, str) for value in config[key]
        ):
            raise ValueError(f"Agent setting {key} must be a list of strings")
    return config


def _agent_command(config: dict[str, Any], prompt: str) -> list[str]:
    command = [config["command"]]
    command.extend(arg.replace("{prompt}", prompt) for arg in config["args"])
    for key in ("allow_tools", "deny_tools"):
        templates_key = "allow_tool_args" if key == "allow_tools" else "deny_tool_args"
        for tool in config[key]:
            command.extend(
                template.replace("{tool}", tool)
                for template in config[templates_key]
            )
    return command


def _run_git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", *args],
        cwd=REPOSITORY_DIR,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if check and result.returncode:
        raise RuntimeError(
            f"Git command failed ({' '.join(args)}): {result.stdout[-1000:].strip()}"
        )
    return result


def _repository_url() -> str:
    configured_url = os.environ.get("RUNNER_REPOSITORY")
    if configured_url:
        return configured_url
    result = _run_git("-C", str(REPOSITORY_DIR), "remote", "get-url", "origin")
    return result.stdout.strip()


def _prepare_checkout(issue: int) -> str:
    branch = f"issue-{issue}"
    WORK_DIR.parent.mkdir(parents=True, exist_ok=True)

    if not (WORK_DIR / ".git").exists():
        if WORK_DIR.exists() and any(WORK_DIR.iterdir()):
            raise RuntimeError(f"{WORK_DIR} exists but is not a dedicated clone")
        _run_git("clone", "--origin", "origin", _repository_url(), str(WORK_DIR))

    _run_git("-C", str(WORK_DIR), "fetch", "origin")
    remote_branch = f"refs/remotes/origin/{branch}"
    exists = _run_git(
        "-C", str(WORK_DIR), "show-ref", "--verify", "--quiet", remote_branch, check=False
    )
    base_ref = f"origin/{branch}" if exists.returncode == 0 else "origin/main"
    _run_git("-C", str(WORK_DIR), "checkout", "-B", branch, base_ref)
    _run_git("-C", str(WORK_DIR), "reset", "--hard", base_ref)
    _run_git("-C", str(WORK_DIR), "clean", "-fd")
    return branch


def _build_prompt(request: TaskRequest) -> str:
    instructions_path = WORK_DIR / "AGENTS.md"
    instructions = (
        instructions_path.read_text(encoding="utf-8")
        if instructions_path.is_file()
        else "(No AGENTS.md found.)"
    )
    comments = "\n".join(f"- {comment}" for comment in request.comments)
    return (
        f"## Title\n{request.title}\n\n"
        f"## Original rough idea (context only)\n{request.body}\n\n"
        f"## Comments (provided in order)\n{comments}\n\n"
        "Build what is described by the comment starting with SPECIFICATION. "
        "Later comments starting with HUMAN or AGENT QUESTION contain answers "
        "or corrections and must be followed. The body is context only and must "
        "not override the specification or its later clarifications.\n\n"
        f"## Repository rules from AGENTS.md\n{instructions}\n\n"
        "Complete the requested task in this repository. Do not push or commit changes "
        "yourself. End with exactly one line in one of these forms:\n"
        "STATUS: DONE\n"
        "STATUS: QUESTION: <question>\n"
        "STATUS: STUCK: <reason>"
    )


def _run_agent(config: dict[str, Any], prompt: str) -> tuple[str, bool, int | None]:
    process = subprocess.Popen(
        _agent_command(config, prompt),
        cwd=WORK_DIR,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        output, _ = process.communicate(timeout=AGENT_TIMEOUT_SECONDS)
        return output or "", False, process.returncode
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        output, _ = process.communicate()
        return output or "", True, process.returncode


def _commit_and_push(branch: str, issue: int) -> bool:
    _run_git("-C", str(WORK_DIR), "add", "-A")
    staged = _run_git(
        "-C", str(WORK_DIR), "diff", "--cached", "--quiet", check=False
    )
    if staged.returncode == 1:
        _run_git(
            "-C",
            str(WORK_DIR),
            "commit",
            "-m",
            f"factory: issue {issue}",
        )
    elif staged.returncode != 0:
        raise RuntimeError("Unable to inspect staged changes")
    else:
        return False
    _run_git("-C", str(WORK_DIR), "push", "origin", branch)
    return True


def _save_result(result: dict[str, Any]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    result_path = RESULTS_DIR / f"{result['issue']}.json"
    temporary_path = result_path.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(result, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(result_path)

    new_metrics_file = not METRICS_PATH.exists()
    with METRICS_PATH.open("a", encoding="utf-8", newline="") as metrics_file:
        writer = csv.writer(metrics_file)
        if new_metrics_file:
            writer.writerow(("issue", "status", "started", "finished"))
        writer.writerow(
            (result["issue"], result["status"], result["started"], result["finished"])
        )


def _process_task(request: TaskRequest, started: str) -> None:
    global _task_running
    result: dict[str, Any] = {
        "issue": request.issue,
        "title": request.title,
        "status": "stuck",
        "message": "Task did not complete.",
        "branch": f"issue-{request.issue}",
        "started": started,
        "finished": "",
        "output_tail": "",
    }
    try:
        branch = _prepare_checkout(request.issue)
        result["branch"] = branch
        config = _load_agent_config()
        output, timed_out, return_code = _run_agent(config, _build_prompt(request))
        result["output_tail"] = output[-3000:]

        parsed_status = parse_status(output)
        if timed_out:
            result["message"] = f"Coding agent timed out after {AGENT_TIMEOUT_SECONDS} seconds."
        elif return_code != 0:
            result["message"] = f"Coding agent exited with status {return_code}."
        elif parsed_status is None:
            result["message"] = "Coding agent output did not end with a valid STATUS line."
        else:
            status, message = parsed_status
            result["status"] = status
            result["message"] = message or "Task completed."
            if status == "done":
                try:
                    if not _commit_and_push(branch, request.issue):
                        result["status"] = "stuck"
                        result["message"] = "the agent said DONE but changed nothing"
                except Exception as error:
                    LOGGER.exception("Unable to commit and push issue %s", request.issue)
                    result["status"] = "stuck"
                    result["message"] = f"Unable to commit and push the branch: {error}"
    except Exception as error:
        LOGGER.exception("Unable to process issue %s", request.issue)
        result["message"] = str(error)
    finally:
        result["finished"] = _now()
        try:
            _save_result(result)
        except Exception:
            LOGGER.exception("Unable to save result for issue %s", request.issue)
        with _task_lock:
            _task_running = False


@app.post("/task", status_code=202)
def submit_task(
    request: TaskRequest,
    _: None = Depends(_require_token),
) -> dict[str, Any]:
    global _task_running
    with _task_lock:
        if _task_running:
            raise HTTPException(status_code=409, detail="A task is already running")
        _task_running = True
        started = _now()
        thread = threading.Thread(
            target=_process_task,
            args=(request, started),
            name=f"issue-{request.issue}",
            daemon=True,
        )
        try:
            thread.start()
        except Exception:
            _task_running = False
            raise HTTPException(status_code=500, detail="Unable to start task")
    return {"accepted": True, "issue": request.issue}


@app.get("/results")
def get_results(_: None = Depends(_require_token)) -> list[dict[str, Any]]:
    if not RESULTS_DIR.exists():
        return []
    results = []
    for result_path in RESULTS_DIR.glob("*.json"):
        if result_path.with_suffix(".ack").exists():
            continue
        try:
            results.append(json.loads(result_path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError):
            LOGGER.exception("Unable to read result file %s", result_path)
    return sorted(results, key=lambda item: item["issue"])


@app.post("/ack/{issue}")
def acknowledge_result(
    issue: int,
    _: None = Depends(_require_token),
) -> dict[str, Any]:
    result_path = RESULTS_DIR / f"{issue}.json"
    if not result_path.is_file():
        raise HTTPException(status_code=404, detail="Result not found")
    result_path.with_suffix(".ack").touch()
    return {"acknowledged": True, "issue": issue}


@app.get("/health")
def health(_: None = Depends(_require_token)) -> dict[str, str]:
    return {"status": "ok"}
