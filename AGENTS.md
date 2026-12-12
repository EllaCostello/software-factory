# Rules for the coding agent
- You build one task from a GitHub issue. Work only inside the folder the task names, normally chess/.
- Never change workflows/, runner/ or .github/ unless the task says so.
- Do not guess. If the task is unclear or a decision is missing, stop and ask.
- Write tests for new behaviour and run them with pytest chess/ before you finish.
- Do not run git commands. The runner commits and pushes your work. Never touch main.
- End your final message with exactly one line: STATUS: DONE, or STATUS: QUESTION: <your question>, or STATUS: STUCK: <reason>.
- Write the STATUS line as plain text, with no bold, quotes or backticks, so the runner can read it.
