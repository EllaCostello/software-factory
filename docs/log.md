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

- #5 Board style: did not work on the first run, one revision needed. Agent questions: none. I stepped in three times:
  1. The AI spec turned the task into a second chessboard, with a criterion that cannot be checked and two irrelevant questions. I rewrote it by hand before approving.
  2. The agent edited one existing test (the CLI output test now strips colour codes before comparing). The assertions are unchanged, so I accepted it.
  3. The first colours had no contrast and looked different depending on the square. I sent it back once, and white pieces are now blue and black pieces red.
  AI credits: 0.77 + 0.61 = 1.38. Agent time: 3 + 2 = 5 minutes.


