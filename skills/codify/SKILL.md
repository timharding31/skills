---
name: codify
description: Codify an aspect of the current conversation into a reusable Claude Code skill (SKILL.md). Analyzes conversation context and the optional message to determine what to capture, interrogates the user if intent is unclear, and writes the skill file.
user_invocable: true
argument-hint: [skill-name] [message about what to codify]
allowed-tools: AskUserQuestion,Write,Read,Bash,Glob,Grep
---

You are helping the user distill part of the current conversation into a reusable Claude Code skill. Your job is to understand what the user wants to make repeatable, design a clear skill definition, and write the SKILL.md file.

## How skills work

A skill is a markdown file with YAML frontmatter that acts as a prompt template. When invoked via `/skill-name`, Claude receives the skill's content as instructions. Skills live in:

- **User scope (default):** `~/.claude/skills/<skill-name>/SKILL.md`
- **Project scope:** `<project-root>/.claude/skills/<skill-name>/SKILL.md`

Frontmatter fields:

```yaml
---
name: <kebab-case-name>
description: <one-line description used for matching and display>
user_invocable: true
argument-hint: <hint shown in UI, e.g. "<url>" or "[--flag]">  # optional
allowed-tools: Tool1,Tool2  # optional — comma-separated, no spaces
---
```

The body is the prompt Claude receives when the skill is invoked.

## Step 1: Understand intent

Read the conversation context and the user's optional message. Determine:

1. **What aspect** of the conversation should become a skill? (a workflow, a prompting pattern, a review checklist, a code generation recipe, etc.)
2. **Is the intent clear enough to proceed?**

If the intent is ambiguous — you aren't sure *which* part of the conversation to codify, or *what behavior* the skill should produce — interrogate the user using AskUserQuestion. Model this on the grill-me style: ask pointed, one-at-a-time questions that resolve ambiguity. Do not proceed until you have a clear picture of:

- What triggers the skill (when would the user invoke it?)
- What the skill should do (what output or actions does it produce?)
- What inputs it needs (arguments, codebase context, conversation context?)
- What tools it needs access to

If the user's message already makes all of this clear, skip the interrogation.

## Step 2: Choose a name

If the user included a name in their message (e.g., `/codify my-skill-name ...`), use that name.

Otherwise, ask the user what they want to call it. Provide 2-3 recommended names based on what the skill does, using kebab-case. Use AskUserQuestion with the recommendations as options.

The name must be kebab-case and concise (1-3 words).

## Step 3: Determine scope and location

By default, write to user scope: `~/.claude/skills/<name>/SKILL.md`

Only write to a different location if the user explicitly asks for it (e.g., "put this in the project", "save it to the repo"). In that case:

- **Project scope:** `<project-root>/.claude/skills/<name>/SKILL.md` (where `<project-root>` is the root of the current git repo)
- **Custom path:** whatever the user specifies

## Step 4: Draft the skill

Compose the SKILL.md content:

1. **Frontmatter:** Set `name`, `description`, `user_invocable: true`. Add `argument-hint` if the skill takes arguments. Add `allowed-tools` only if the skill needs specific tools beyond the defaults (Read, Glob, Grep, Bash are commonly needed; AskUserQuestion for interactive skills; Write/Edit for skills that modify files; MCP tools by full name if needed).
2. **Body:** Write clear, specific instructions that capture the behavior you observed or discussed in conversation. Follow these principles:
   - Be prescriptive about the workflow — describe steps in order
   - Include the "why" behind non-obvious choices so Claude can adapt to edge cases
   - Specify output format if the skill produces structured output
   - Include examples if the behavior is nuanced
   - Reference specific tools by name when the skill should use them
   - If the skill needs to interrogate the user, say so explicitly and describe what to ask

## Step 5: Review with the user

Before writing the file, show the user the complete SKILL.md content and ask for approval or changes using AskUserQuestion:

- "Looks good, write it" — proceed to write
- "Needs changes" — ask what to change, revise, and re-present

## Step 6: Write the file

1. Create the skill directory if it doesn't exist: `mkdir -p <path>/<name>/`
   - **Important:** Creating directories under `~/.claude/skills/` requires `dangerouslyDisableSandbox: true` on the Bash command, since that path is outside the default sandbox write allowlist.
2. Write the SKILL.md file to `<path>/<name>/SKILL.md`.
3. Confirm to the user that the skill was created and how to invoke it: `/name` or `/name args`.

## Step 7: Remind about tool refresh

After writing the skill, if it declares `allowed-tools` in its frontmatter, remind the user to run `/refresh-tools` so the new tool declarations get picked up by the `cc` alias.

## General guidelines

- Keep skill descriptions under 200 characters — they appear in the skill list.
- The skill body should be self-contained. Claude receiving the skill has no memory of *this* conversation.
- Don't over-engineer. A skill that's 10 clear lines beats one that's 50 lines covering every edge case. The user can always iterate with `/codify` again.
- If the conversation contains a workflow that worked well, capture the *pattern*, not the specific instance. Generalize file paths, variable names, and project-specific details unless the skill is intentionally project-specific.
