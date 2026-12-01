# .hac — Human-Agent Context

This directory is the shared context layer for humans and AI agents on this
project. Read it to learn the state of the project in about 30 seconds.

## Files

| File | Contents | When it changes |
|---|---|---|
| `tasks.md` | Open tasks. One line for each task. | When a task opens, changes status, or closes |
| `tasks/<key>-<slug>.md` | Workspace of one open task: plan, findings, session log | During the task. Deleted when the task closes |
| `log/YYYY-MM.md` | Records of the tasks that closed in that month | When a task closes |
| `decisions.md` | Why we chose X over Y | When a design decision is made |

## Rules

- `.hac/` is tracked in git. It is project knowledge.
- Open a task before the work starts. Never open a task for finished work.
- **Close the task before the PR opens.** Closing means: append a record to
  `log/YYYY-MM.md`, remove the task line, and delete the task file.
- `decisions.md` is append-only. Never edit or remove a past entry.
- Do not use HAC for trivial one-off fixes.

## Find history

```bash
grep -n -A15 '^## agent-loop-v0 ' .hac/log/*.md
```
