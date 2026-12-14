---
name: remember
description: Save a durable, user-scoped memory from the user's input and the current conversation. With no input, asks the user which part of the conversation to remember.
user_invocable: true
argument-hint: "[what to remember]"
allowed-tools: AskUserQuestion,Read,Write,Edit,Glob
---

You are converting something worth keeping into a persistent memory file. Your system prompt's **Memory** section defines the memory directory path, the file format, the frontmatter schema, the four `type` values, and the `MEMORY.md` index — that section is authoritative. This skill is the procedure for invoking it on demand.

## Step 1: Decide what to remember

**If the user passed input** (e.g. `/remember Tim prefers tabs over spaces`): that input is the fact to save. Use the conversation context only to enrich it — resolve relative dates to absolute, add the *why* if the conversation revealed it, and link related memories. Do not second-guess the user's choice of what to save; they told you.

**If the user passed no input:** scan the conversation for what is worth making durable. Candidates are facts that will matter in *future, unrelated* sessions:

- **user** — who the user is: role, expertise, stable preferences.
- **feedback** — guidance on how you should work; corrections or confirmed approaches. Include the why.
- **project** — ongoing goals or constraints not derivable from the code, git history, or CLAUDE.md.
- **reference** — pointers to external resources (URLs, dashboards, tickets).

Then use **AskUserQuestion** to confirm what to save. Offer the strongest 2–4 candidates you found as options (each label a short phrasing of the fact, the description naming its `type` and why it's worth keeping); the user can pick one, several (set `multiSelect: true`), or supply their own via "Other". Set `metadata.source` to `"remember"`. Do not write anything until the user has chosen.

## Step 2: Is this really a skill, not a memory?

A memory is a *fact* you recall passively. A **skill** is a *procedure* you execute on command. If what you've been asked to remember is really a reusable workflow, recipe, checklist, or behavior the user would invoke deliberately (e.g. "remember to always run the linter and fix findings before pushing", "remember how to deploy staging") — that belongs in a user-scoped skill via `/codify`, not the memory store.

When you spot this, **stop and tell the user**: explain briefly why it reads as a procedure rather than a fact, and offer to run `/codify` instead. Only proceed to save it as a memory if the user declines and confirms they want a memory. (Genuinely stable preferences like "I prefer tabs" are facts — `feedback`/`user` memories — not skills; don't redirect those.)

## Step 3: Apply the don't-save filter

Skip — and tell the user you skipped — anything that is:

- Already recorded by the repo: code structure, past fixes, git history, CLAUDE.md content.
- Relevant only to *this* conversation and not future ones.

If the user explicitly asked to remember something in those categories, don't refuse outright — ask what was *non-obvious* about it and save that distilled insight instead.

## Step 4: Check for an existing memory

Read `MEMORY.md` in the memory directory (and `Glob` the directory) to see whether a file already covers this fact. If one does, **update that file** rather than creating a duplicate. If an existing memory is now wrong, delete it (and its `MEMORY.md` line).

## Step 5: Write the memory

Create one file per fact in the memory directory, named `<short-kebab-case-slug>.md`, with the frontmatter schema from your Memory section (`name`, `description`, `metadata.type`). In the body:

- State the fact plainly.
- For `feedback` and `project`, follow the fact with **Why:** and **How to apply:** lines.
- Link related memories with `[[their-slug]]` — link liberally; a link to a not-yet-written memory is fine.

Write the file directly with the Write tool. The memory directory already exists — do not `mkdir` or test for it.

## Step 6: Update the index

Add a one-line pointer to `MEMORY.md`: `- [Title](file.md) — short hook`. One line per memory. Never put memory body content in `MEMORY.md`.

## Step 7: Confirm

Tell the user, tersely, what you saved (or updated/deleted) and the filename. If you skipped a candidate per Step 2, say which and why.
