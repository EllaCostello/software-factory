# Log

## Findings
- AI step v1 (Ollama, small model): on an issue with no description it invented a different task, wrote criteria that cannot be checked and asked no questions. Fix: prompt v2 with six extra rules and an example.
- AI step v2: criteria are now checkable, but the model still kept an Out of scope item that contradicted the task and an already answered question. I fixed the comment by hand before approving.
- Two overlapping workflow runs (scheduled run plus manual run, slow local model) posted two spec comments for the same issue. Fix: poll every 5 minutes and let only one run at a time.
- Copilot CLI works headless with only `write` allowed. A trivial task cost 0.37 AI credits.
- Read-only shell commands (for example `git status`) run even when only `write` is allowed. Decision: the runner also passes deny flags for `git push` and `git commit`.

## Factory runs
(One entry per task: issue, worked on the first run?, questions asked, where I stepped in, AI credits, minutes.)

- #3 Chessboard: worked on the first run, yes. Agent questions: none. I stepped in by editing the AI spec by hand and approving tool prompts. AI credits: 0.86. About 5 minutes for the agent, about 10 for review and the PR.
