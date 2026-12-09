# Log

## Findings
- AI step v1 (Ollama, small model): on an issue with no description it invented a different task, wrote criteria that cannot be checked and asked no questions. Fix: prompt v2 with four extra rules and an example.
- Copilot CLI works headless with only `write` allowed. A trivial task cost 0.37 AI credits.
- Read-only shell commands (for example `git status`) run even when only `write` is allowed. Decision: the runner also passes deny flags for `git push` and `git commit`.

## Factory runs
(One entry per task: issue, worked on the first run?, questions asked, where I stepped in, AI credits, minutes.)