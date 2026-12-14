---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
---

Write a handoff document summarising the current conversation so a fresh agent can continue the work. Save it to `~/agent-handoffs/<YYYY-MM-DD>-<topic>.md`. Expand `~` to the absolute home path and write it with the Write tool, which creates the directory if it is missing. Never write it to the session scratchpad, `/tmp`, or `/private/tmp`, because those are cleared while the user is still working. Never write it under `~/.claude`, because that path is gated as Claude's own config. Print the full path so the user can pass it to the next session.

Suggest the skills to be used, if any, by the next session.

Do not duplicate content already captured in other artifacts (PRDs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.
