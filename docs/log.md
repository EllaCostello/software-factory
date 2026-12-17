# Log

## Findings
- AI step v1 (Ollama, small model): on an issue with no description it invented a different task, wrote criteria that cannot be checked and asked no questions. Fix: prompt v2 with six extra rules and an example.
- AI step v2: criteria are now checkable, but the model still kept an Out of scope item that contradicted the task and an already answered question. I fixed the comment by hand before approving.
- Two overlapping workflow runs (scheduled run plus manual run, slow local model) posted two spec comments for the same issue. Fix: poll every 5 minutes and let only one run at a time.
- Copilot CLI works headless with only `write` allowed. A trivial task cost 0.37 AI credits.
- Read-only shell commands (for example `git status`) run even when only `write` is allowed. Decision: the runner also passes deny flags for `git push` and `git commit`.
- Chess README: AI left two open questions that the issue already answered, removed by hand
- Save and load: AI invented file name and trigger, criteria vague, open question about format was left in on purpose to test the question path." The agent wanted a specification about what the file format should be, since it had an open question originally. 
- Save and load: the agent seemed stuck after i answered the open question, second time of building. After 20 minutes the label had not changed, turns out a stale ack file was stalling the process.

## Factory runs
(One entry per task: issue, worked on the first run?, questions asked, where I stepped in, AI credits, minutes.)

- #3 Chessboard: worked on the first run, yes. Agent questions: none. I stepped in by editing the AI spec by hand and approving tool prompts. AI credits: 0.86. About 5 minutes for the agent, about 10 for review and the PR.

- #5 Board style: did not work on the first run, one revision needed. Agent questions: none. I stepped in three times:
  1. The AI spec turned the task into a second chessboard, with a criterion that cannot be checked and two irrelevant questions. I rewrote it by hand before approving.
  2. The agent edited one existing test (the CLI output test now strips colour codes before comparing). The assertions are unchanged, so I accepted it.
  3. The first colours had no contrast and looked different depending on the square. I sent it back once, and white pieces are now blue and black pieces red.
  AI credits: 0.77 + 0.61 = 1.38. Agent time: 3 + 2 = 5 minutes.

- Runner test 3.3: tasks 999 and 998 both finished in about 20 s. The runner made the commit "factory: issue N" and the agent made none. Direct deny test in a throwaway folder with git:* allowed: both git commit attempts by the agent were blocked by --deny-tool='shell(git commit)', and the file stayed staged. Credits: 0.35, 0.36 and 0.32.

- #7  Chess README (first run through the full basic B loop)
  - First run OK: yes
  - Questions from the agent: 0
  - Interventions: 1. The AI spec left two open questions that the issue already answered. I replaced them with "None" by hand.
  - Minutes from Approved to pull request: 1-2 mins
  - AI credits: 0.27
  - Outcome: pull request opened by n8n through the runner, reviewed and merged by me. Label went to Done by itself.
  - Notes: none

- #9 Save and load a game: 
  - First run OK: no
  - Questions from the agent: 1, what format game.dat should have
  - Interventions: 2 
    #1 - (planned) answered the open question on formatting of save file
    #2 - (unplanned) deleted the stale ack file by hand(runner bug)
  - Minutes from Approved to pull request: 26 m
  - AI credits: 0.4 (build run only)
  - Outcome: pull request opened by n8n through the runner, reviewed and tested in issue branch by me and merged by me. Issue is done
  - Notes: After answering the open question and n8n set label from waiting for you -> approved -> building, the issue seemed stuck for about 20 minutes. Testing and analyzing the issue showed that there was ack bug in the runner, running rm on the issues ack file made the process unstuck and the PR was made only seconds after.

- #11 Chess help command
  - First run OK: yes
  - Questions from the agent: 0
  - Interventions: 1 (rewrote the AI spec by hand before approving)
  - Minutes from Approved to pull request: 7 m
  - AI credits: 0.41
  - Outcome: merged; typing help in the game prints one line each for a move, save, load, help and quit; pytest passes
  - Notes: The AI spec turned the typed in-game command into a command-line argument (python chess/main.py help), added a third criterion that made no sense, and asked two open questions that were not needed. I replaced it with my own spec.

// template
  - First run OK: 
  - Questions from the agent: 
  - Interventions: 
  - Minutes from Approved to pull request:
  - AI credits:
  - Outcome: 
  - Notes: