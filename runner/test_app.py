import pytest

import runner.app as runner_app
from runner.app import TaskRequest, parse_status


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("work complete\nSTATUS: DONE\n", ("done", "")),
        ("STATUS: QUESTION: Which API should I use?\n", ("question", "Which API should I use?")),
        ("STATUS: STUCK: Tests are failing.\n", ("stuck", "Tests are failing.")),
    ],
)
def test_parse_status(output, expected):
    assert parse_status(output) == expected


def test_parse_status_uses_the_last_status_line():
    output = "STATUS: QUESTION: First question\nmore output\nSTATUS: DONE\n"

    assert parse_status(output) == ("done", "")


def test_parse_status_rejects_an_invalid_final_status_line():
    output = "STATUS: DONE\nSTATUS: QUESTION:\n"

    assert parse_status(output) is None


def test_parse_status_returns_none_without_a_status_line():
    assert parse_status("No status was provided.\n") is None


def test_build_prompt_orders_specification_context_and_repository_rules(
    tmp_path, monkeypatch
):
    (tmp_path / "AGENTS.md").write_text("Repository rule.", encoding="utf-8")
    monkeypatch.setattr(runner_app, "WORK_DIR", tmp_path)
    request = TaskRequest(
        issue=12,
        title="Implement the feature",
        body="Original rough idea.",
        comments=[
            "SPECIFICATION: Build the requested feature.",
            "HUMAN: Use the existing API.",
            "AGENT QUESTION: Keep the old behavior too.",
        ],
    )

    prompt = runner_app._build_prompt(request)

    assert prompt.index("## Title") < prompt.index("## Original rough idea")
    assert prompt.index("## Original rough idea") < prompt.index("## Comments")
    assert prompt.index("## Comments") < prompt.index("## Repository rules")
    assert prompt.index("SPECIFICATION:") < prompt.index("HUMAN:")
    assert prompt.index("HUMAN:") < prompt.index("AGENT QUESTION:")
    assert "body is context only" in prompt
    assert "Repository rule." in prompt
    assert "STATUS: QUESTION: <question>" in prompt


def test_commit_and_push_uses_factory_message_for_real_changes(monkeypatch):
    calls = []

    def fake_run_git(*args, check=True):
        calls.append(args)
        return type("Result", (), {"returncode": 1 if "diff" in args else 0})()

    monkeypatch.setattr(runner_app, "_run_git", fake_run_git)

    assert runner_app._commit_and_push("issue-12", 12) is True
    assert ("-C", str(runner_app.WORK_DIR), "commit", "-m", "factory: issue 12") in calls
    assert ("-C", str(runner_app.WORK_DIR), "push", "origin", "issue-12") in calls


def test_commit_and_push_does_not_push_without_changes(monkeypatch):
    calls = []

    def fake_run_git(*args, check=True):
        calls.append(args)
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr(runner_app, "_run_git", fake_run_git)

    assert runner_app._commit_and_push("issue-12", 12) is False
    assert not any("push" in args for args in calls)
    assert not any("commit" in args for args in calls)


def test_done_without_changes_saves_stuck_result_in_n8n_schema(monkeypatch):
    output = "x" * 3500 + "\nSTATUS: DONE\n"
    saved_results = []
    request = TaskRequest(
        issue=12,
        title="Implement the feature",
        body="Original rough idea.",
        comments=["SPECIFICATION: Build the feature."],
    )
    monkeypatch.setattr(runner_app, "_prepare_checkout", lambda issue: "issue-12")
    monkeypatch.setattr(runner_app, "_load_agent_config", lambda: {})
    monkeypatch.setattr(runner_app, "_build_prompt", lambda request: "prompt")
    monkeypatch.setattr(
        runner_app, "_run_agent", lambda config, prompt: (output, False, 0)
    )
    monkeypatch.setattr(runner_app, "_commit_and_push", lambda branch, issue: False)
    monkeypatch.setattr(runner_app, "_save_result", saved_results.append)

    runner_app._process_task(request, "started-at")

    result = saved_results[0]
    assert set(result) == {
        "issue",
        "title",
        "status",
        "message",
        "branch",
        "started",
        "finished",
        "output_tail",
    }
    assert result["title"] == "Implement the feature"
    assert result["status"] == "stuck"
    assert result["message"] == "the agent said DONE but changed nothing"
    assert result["output_tail"] == output[-3000:]
