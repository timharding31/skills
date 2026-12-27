---
name: to-issues
description: Decompose a spec.json into an ordered, dependency-aware list of issues plus one prose body file each. Use when the user wants to break a spec into tickets, plan implementation slices, or says "to-issues". Run after /to-spec.
user_invocable: true
allowed-tools: Read,Write,Edit,Bash,Glob,Grep,AskUserQuestion,Agent
---

# To Issues

Take a `spec.json` written by [`/to-spec`](../to-spec/SKILL.md) and fill in its `issues` array, writing one prose body per issue at `<spec-dir>/issues/<id>.md`.

Schema: [`../to-spec/resources/spec.schema.json`](../to-spec/resources/spec.schema.json). Read it before writing.

## What consumes this

[`~/.claude/scripts/loop.sh`](../../scripts/loop.sh) implements the effort one issue per iteration. Each iteration gets a **fresh context window** containing the spec's summary/invariants/out-of-scope/ledger, the tail of `<spec-dir>/NOTES.md`, a pointer to `<spec-dir>/context.md` (read on demand, when present), plus **exactly one** issue — its title, its `criteria`, its `files`, and its body file. The only thing it sees of any other issue is the `## Comments` section of its **direct blockers**.

Three consequences that shape everything below:

1. **The script picks, not the model.** It takes the first issue in array order whose `blocked_by` are all done. **Array order is priority order** — put them in the order you want them built.
2. **An issue must be implementable from its own body plus the spec's invariants.** No "as discussed in the previous ticket", no cross-references to siblings. What a later issue needs from an earlier one arrives through the `ledger` and through its blockers' `## Comments`, both of which the loop carries automatically — you never author either.
3. **Criteria must be provable from the diff, not from intent.** After verification passes, a clean-context reviewer — a fresh model sharing no context with the implementer — judges the iteration's git diff against that issue's `criteria` and can reject the DONE if the diff doesn't satisfy them. A criterion the diff can't evidence will fail review even when it's true. The stronger move is to not leave a criterion to the reviewer at all: an issue's own `verification` commands are executed by the loop under the same gate as the effort-level ones, so a criterion backed by a named test is checked deterministically.

## Where each thing lives

Metadata is in JSON, prose is in markdown, and they never duplicate each other.

| Goes in `spec.json` | Goes in `issues/<id>.md` |
| --- | --- |
| `id`, `title`, `status`, `blocked_by` | Why this slice exists |
| `criteria` — the definition of done | What the shape of the solution is, and what it must not be |
| `verification` — the commands that prove the criteria | Constraints and gotchas specific to this issue |
| `files` — where to start | |
| | A trailing `## Comments` heading |

The body file carries **no** status line, **no** blocked-by line, and **no** checkbox list. Those were the fragile parts of the old markdown format; they are structured fields now. Duplicating criteria into the body guarantees the two drift.

## Process

### 1. Read the spec whole

Including `context`, and `<spec-dir>/context.md` when present — both exist for this moment. Note the `invariants`: they're injected into every issue's prompt, so never restate them in a body.

Check `after`, the slugs of the specs that must merge before this one starts. A spec written before the field existed has none, so add it: take the order from the spec's prose and the repo's roadmap, compare it with the other open specs, and write `[]` when nothing has to come first. The rules are under `after` in [`/to-spec`](../to-spec/SKILL.md). Correct a value that the code shows is wrong. An unmerged predecessor does not stop you from writing issues, but say in the report that its result may change them.

### 2. Ground the slices in the code

Use the Agent tool with `subagent_type=Explore` to check where each slice would actually land. An issue whose `files` are wrong costs the implementing agent a discovery phase you were supposed to save it.

### 3. Slice

Each issue should be a **tracer bullet**: a thin vertical slice that leaves the repo working, tested, and committable on its own. Not a layer ("add the types"), not a phase ("do the backend").

Sizing: one issue ≈ one focused agent session. If you can't state its done-ness in 2–5 observable criteria, it's too big — split it. If it can't be verified without its neighbour, it's too small — merge it.

Ordering: dependency order first, then risk. Put the issue that proves the risky assumption early, so a wrong assumption surfaces on iteration 1 rather than iteration 6.

### 4. Write the bodies

`<spec-dir>/issues/<id>.md`, where `<id>` is the issue's kebab-case id — the filename and the id must match.

```markdown
# <title>

<Why this slice exists and what it unlocks — a short paragraph.>

## Before you start

<What to read in full before writing code: `<spec-dir>/NOTES.md` and
`<spec-dir>/context.md` (the sections that matter), any blocker's
`## Comments`, the decision records this slice must honour, and the source
files it builds on, with the symbols to look at.>

<The shape the solution should take: the seam it creates or consumes, the
approach to prefer, the approach to avoid and why. Enough that an agent with
no other context makes the same call you would.>

## Comments
```

`## Before you start` is required. The loop injects only the last ~2,000 characters of NOTES.md and ~1,500 of each blocker's Comments, so anything a slice depends on beyond that tail has to be named here or the implementer works without it. `loop.sh --check` warns on a ready body without it.

Keep it to what changes the implementation. Leave `## Comments` empty — the implementing agent writes its own notes there as work completes, and the loop feeds that section to whichever issues list this one in their `blocked_by`. That is the channel for seam-level detail the ledger's one-liner can't carry ("takes a `LeagueSettings`, not a `leagueId`"), so the heading must be present even when there's nothing under it yet.

Use `"body": null` when the criteria genuinely say everything and there's no rationale to give. Don't write a body that only restates the title.

### 5. Write the issues array

- `id` — kebab-case, stable, unique. It appears in `blocked_by`, in the ledger, and in the agent's completion promise.
- `status` — `"ready"` for everything. The loop owns this field from here on.
- `attempts` — **never write this.** Like `status` and `ledger`, it belongs to `loop.sh`, which records each failed iteration there and replays the most recent ones into the next attempt's prompt. The one exception is replanning a stuck issue — see [Replanning a stuck issue](#replanning-a-stuck-issue---replan) below.
- `blocked_by` — ids only, and only *hard* blockers: this issue cannot be correctly built until that one exists. Do not encode mere preference; a false blocker serialises work that could have been done in any order.
- `criteria` — observable conditions, each checkable by running something or reading the resulting code. "Replacement level shifts with superflex" is checkable. "Code is clean" is not. Criteria are also what the post-verification diff review judges against, so write each one to be checkable by reading the diff and running the verification commands — not by trusting the implementer's stated intent.
  - A criterion that depends on a **live external service** (a model gateway, a third-party API, a live eval) must say that a recorded failure satisfies it (what was printed, the attempts, the wall clock), and where it is recorded. "Both X and Y succeed live" stalls the run the night that service is down, because the judge reads only the diff against the criteria and ignores anything said in Comments. `loop.sh --check` warns on a ready criterion that mentions a live service and no recorded failure.
  - A criterion about **remote state** (a branch pushed at HEAD, an open PR, what its body says) never shows in a diff. Back every such fact with its own `verification` command; the judge is told those commands passed (`test "$(gh pr view <branch> --json state --jq .state)" = OPEN`, `gh pr view <branch> --json body --jq .body | grep -q 'React Doctor'`). Keep the criterion to exactly what the commands prove: anything a command doesn't check, the judge has to take on trust.
  - An issue that changes what a user sees needs a **runtime gate** (the repo's smoke or end-to-end check), not only unit tests and a typecheck. When the effort-level `verification` runs the whole suite, that is the gate: don't repeat it here, because the implementer runs every command listed on the issue and the loop then runs them all again. Name at most the one smoke file that covers the change.
- `verification` — shell commands specific to this issue, executed by the loop after the effort-level `verification` under the same gate. Whenever a criterion says tests exist or behavior holds, name the command that proves it (`npm test -- src/vorp.spec.ts`) — a deterministic check beats a model reading a diff. Commands must be real and runnable from the repo root; when the criteria name a test file the issue itself creates, the command must still exit non-zero before that file exists (most runners fail on a missing named file, which is what you want). Omit the field when the effort-level commands already cover the issue.
- `files` — the paths to start from.
- `model` — `"haiku"`, `"sonnet"`, `"opus"`, or `"fable"`; it overrides the model `loop.sh` was launched with, for that iteration only. **Decide it for every issue, unprompted** (the user had to ask "do any of these need opus?" on four efforts in a row): set `"opus"` only where a wrong design decision would be expensive to undo: locking or lock order, concurrency, a schema or data migration, security or an auth / share boundary, money, a cross-module refactor, an algorithm the spec leaves open, and the two reviews from §6. Being early in the order, large, or in a file near one of these is not a reason. Leave it off everywhere else, so the issue runs on the run's default, Sonnet. The closing issues from §6a take `"sonnet"`. Mechanical, well-specified edits may take `haiku`. In your reply, list the issues you pinned to `opus` with one reason each, so the user can veto rather than ask.

### 6. Append the two review issues

After every build issue come two reviews of the whole run: `correctness-review` finds and fixes defects, then `quality-review` restructures. They are separate because their criteria conflict: one exists to change wrong behavior, the other to preserve behavior. Correctness goes first so that its new tests protect the restructuring. Skip them if the user opts out. For an effort with only one build issue, add `correctness-review` and leave out `quality-review`.

Only closing issues follow the reviews: prune-tests, deslop, react-doctor when §6b calls for it, and ship-pr or ship-mr, plus any others the repo's specs convention adds (read `specs/README.md` or its equivalent).

```json
[
  {
    "id": "correctness-review",
    "title": "Find and fix defects across this effort",
    "status": "ready",
    "blocked_by": ["<every build issue id>"],
    "body": "issues/correctness-review.md",
    "model": "opus",
    "criteria": [
      "Every behavior change in the diff fixes a defect or an unmet requirement in this effort's work, and the diff adds or extends a test that covers it or, where no test can reach the defect, a code comment at the fix that states the failure it prevents",
      "No new features and no restructuring beyond what a fix needs",
      "An existing test assertion changes only where it asserted the defect being fixed; none is skipped, loosened or deleted"
    ]
  },
  {
    "id": "quality-review",
    "title": "Post-run code quality review of this effort",
    "status": "ready",
    "blocked_by": ["correctness-review"],
    "body": "issues/quality-review.md",
    "model": "opus",
    "criteria": [
      "Every change in the diff is a restructuring with no new features and no behavior change that an existing test asserts, or fixes a defect this effort introduced and adds a test that covers the fix",
      "No test assertions were weakened, skipped, or deleted"
    ]
  }
]
```

- `correctness-review`'s `blocked_by` lists **every build issue**. This is the one issue where a total edge set is correct, so the reviews run exactly once, after all the build work.
- `model: "opus"` is the default for both: finding defects across issues and ambitious restructuring each earn a stronger model than the run's default. Honor a user's different choice.
- Keep the criteria falsifiable, as above — "code quality improved" is exactly the unfalsifiable criterion this skill bans, and the loop's judge would have nothing to check.
- When you or the user add work to a review or closing issue (a new check, a named fix), widen its `criteria` to allow that work in the same edit. A body that asks for something its criteria forbid can never pass, and this caused most quality-review failures.
- Criteria must also be *visible to the judge*, which sees one flattened diff: commit boundaries, commit messages, and anything under gitignored `specs/` (including `## Comments`) never appear in it. Conventions like one-commit-per-restructuring or recording skipped findings belong in the body's instructions, not in `criteria`.

Body (`issues/correctness-review.md`): under `## Before you start`, tell the implementer to read `~/.claude/skills/to-issues/resources/correctness-review.md` in full and follow it. Don't paraphrase the rubric. Then name what is risky in *this* effort: the seams between its issues, the callers outside the diff, existing production data that it touches, and the invariants that would hurt most if broken. Say that these are starting points, not the whole review. If nothing needs fixing, the implementer commits with `--allow-empty`, as §6a describes. End with an empty `## Comments`.

Body (`issues/quality-review.md`): instruct the implementer to review the effort's *whole* diff — the ledger in its prompt lists each completed issue's short commit SHA; the range is from the parent of the first ledger commit to HEAD. Tell it to **read the file** `~/.claude/skills/thermo-nuclear-code-quality-review/SKILL.md` and apply its standards to that diff. The skill is user-invoke only, so the Skill tool can't load it and the agent will wrongly conclude that it isn't installed. Carry its core stance inline too, in case the file is missing: be ambitious about structural simplification, hunt for "code judo" moves that make whole branches or layers disappear, preserve behavior exactly, and treat any file crossing 1k lines as a smell.

The body must also add these rules, which that file lacks:

- The repo's documented standards (`CLAUDE.md`, `AGENTS.md`, ADRs) override the rubric where they disagree.
- Delete before you restructure: dead code, unused options, an abstraction with one implementation, a helper that the repo, the standard library or an installed dependency already has.
- Split a file or function by job, never only to get under a line count. A file crossing 1k lines is a reason to look, not a finding.
- Fix a defect only if this effort introduced it, with a test that fails without the fix, in its own commit. Record any other defect under `## Comments`.

The body must also instruct three closing duties the criteria can't carry (see the judge-visibility bullet above): keep each change in its own commit whose message references quality-review; record findings judged not worth a code change under this issue's `## Comments`; and read `<spec-dir>/NOTES.md` plus every issue's `## Comments` and `attempts`, and promote each lesson that is true of the repo beyond this effort. NOTES.md lives in a gitignored directory and dies with the spec; anything left unpromoted is relearned at full price by the next effort. Promote each lesson at the highest level that works, the order the `correct` skill uses:
   1. **Architecture**: make the mistake impossible (one owner, the wrong import fails, one source of truth).
   2. **Types**: make the bad state unrepresentable.
   3. **A lint or test whose failure names the fix** (for example a rule in the repo's existing guard test, if it has one). Prove it fails on the mistake this effort actually made.
   4. **A line in the repo's CLAUDE.md, or AGENTS.md if that is the repo's convention**, only for judgment calls and facts nothing can check (build quirks, required env vars). Every line there is read by every future iteration, so keep it to one line, and when an existing line covers the lesson, edit that line rather than adding a second.

   Record under `## Comments` which level each lesson went to, and why a higher one didn't work. End with the standard `## Comments` heading.

### 6a. Append the fixed closing issues

Every effort ends with these, in this order, each blocked by the one before. Add them without asking, even when the repo's specs convention doesn't list them. When the effort has no `quality-review`, block `prune-tests` on `correctness-review`, or on every build issue if there are no reviews.

1. `prune-tests`
2. `deslop`
3. `react-doctor`, only when §6b calls for it
4. `ship-pr` when `origin` is on GitHub, `ship-mr` when it is on GitLab. If the host name doesn't say, `.gitlab-ci.yml` means GitLab. With no remote, leave the ship issue out and say so in the report.

`loop.sh` rejects a DONE that has no commit. Tell each of these bodies: if there is nothing to change, record that under `## Comments` and run `git commit --allow-empty` with a message that names the issue. Never invent a change to have something to commit.

```json
[
  {
    "id": "prune-tests",
    "title": "Prune the effort's tests that guard no behavior",
    "status": "ready",
    "blocked_by": ["quality-review"],
    "body": "issues/prune-tests.md",
    "model": "sonnet",
    "criteria": [
      "The diff touches only test files, plus production code that only a deleted test used",
      "This issue calls for deleting tests: each one removed copies a test that remains, could not fail on any code change, asserts that removed code stays gone, or asserts how the code works inside",
      "No test is skipped or loosened: a test is kept, rewritten against the behavior it guards, or deleted"
    ]
  },
  {
    "id": "deslop",
    "title": "Deslop the effort's diff",
    "status": "ready",
    "blocked_by": ["prune-tests"],
    "body": "issues/deslop.md",
    "model": "sonnet",
    "criteria": [
      "Every change rewords or removes a comment, doc line or redundant UI copy, or simplifies code without changing behavior",
      "No control, column, status or data value is added to or removed from the UI",
      "No test assertions were weakened, skipped, or deleted"
    ]
  },
  {
    "id": "ship-pr",
    "title": "Push the branch and open the PR",
    "status": "ready",
    "blocked_by": ["deslop"],
    "body": "issues/ship-pr.md",
    "model": "sonnet",
    "criteria": [
      "The branch is pushed at HEAD and has a PR whose body has a `Check after merge` section"
    ],
    "verification": [
      "git fetch -q origin <branch> && test \"$(git rev-parse HEAD)\" = \"$(git rev-parse FETCH_HEAD)\"",
      "gh pr view <branch> --json state --jq .state | grep -qxE 'OPEN|MERGED'",
      "gh pr view <branch> --json body --jq .body | grep -q 'Check after merge'"
    ]
  }
]
```

For `ship-mr`, change the id, title, body path and wording to match, and replace the two `gh` commands with:

```bash
glab mr view <branch> --output json | jq -r .state | grep -qxE 'opened|merged'
glab mr view <branch> --output json | jq -r .description | grep -q 'Check after merge'
```

Write the real branch name into the commands.

Bodies, each with `## Before you start` and an empty `## Comments`:

- **`issues/prune-tests.md`**. Read `~/.claude/skills/prune-tests/SKILL.md` and follow it. The scope is the tests this branch added or changed (`git diff <default-branch>...HEAD`); in a file that predates the branch, touch only the branch's tests. When a bad test is the only guard of a behavior that an issue's criteria name, rewrite it against that behavior. List each test deleted or rewritten under `## Comments`, with a one-line reason.
- **`issues/deslop.md`**. Read `~/.claude/skills/deslop/SKILL.md` and follow it. The scope is the lines this branch introduced. Leave test fixtures, model prompts and strings that other code matches on alone. Leave test deletion to `prune-tests`. Record under `## Comments` any UI element that the interface copy rules would delete but the criteria protect.
- **`issues/ship-pr.md`** or **`issues/ship-mr.md`**. Update any roadmap or changelog the repo keeps and commit it, then push without force and open the PR or MR into the default branch. Its body covers what changed by area, migrations and new environment variables, what was left out, and a `Check after merge` section with what no automated run could check. Take those from `<spec-dir>/NOTES.md` and every issue's `## Comments`, including each defect that a review left unproven or unfixed. Report BLOCKED when the current branch is the default branch. Never merge or deploy.

### 6b. Decide whether to append a react-doctor issue

Add a `react-doctor` issue only when both of these hold, and decide it yourself without asking:

1. **CI runs React Doctor.** Search the CI config for it: `grep -rliE 'react-doctor|millionco/react-doctor' .github/workflows .gitlab-ci.yml .circleci 2>/dev/null`. Only a CI job counts. A `react-doctor` script in `package.json` alone does not, because then nothing on the pull request enforces a score.
2. **The effort touches React code.** At least one issue's `files` or body names a `.tsx` or `.jsx` file, or a component, route or hook. If the effort is all server code, migrations, scripts or docs, leave the issue out. React Doctor also flags server files that live inside a React app, but a server-only effort has no React findings to fix.

Place it after `deslop` and before the ship issue: React Doctor runs on the final code, after the restructuring and the wording changes. Set its `blocked_by` to `deslop`, and put `react-doctor` into the ship issue's `blocked_by` in place of `deslop`.

```json
{
  "id": "react-doctor",
  "title": "Bring React Doctor to 100 / 100",
  "status": "ready",
  "blocked_by": ["deslop"],
  "body": "issues/react-doctor.md",
  "criteria": [
    "Every change in the diff fixes a React Doctor finding or suppresses one with a reason, with no behavior change that an existing test asserts",
    "No test assertions were weakened, skipped, or deleted"
  ],
  "verification": ["<the repo's local scan> 2>&1 | grep -q 'Score: 100 / 100'"]
}
```

- For the local scan, use the repo's `react-doctor` package script if there is one (`pnpm react-doctor`). Otherwise use `npx react-doctor@<the version CI pins>` with CI's flags. Run it once while you plan, and check that its output prints the `Score:` line the verification greps for.
- Leave `model` off unless the scan already reports high-complexity or giant-component findings in files the effort will touch. Splitting a component changes its structure, so pin `opus` in that case.

Body (`issues/react-doctor.md`): run the scan, then fix each finding. Split a complex or giant component by what each part does, and run independent awaits together with `Promise.all`. A false positive gets a `react-doctor-disable-next-line <rule> -- <reason>` comment, written the way the repo already writes them (grep for an existing one). Never suppress a finding that the code could fix. After a split, re-run the typecheck and the tests that cover the touched pages. Record each suppression and why under `## Comments`.

If you leave the issue out, say why in the report: CI doesn't run React Doctor, or the effort touches no React code.

### 7. Validate

```bash
~/.claude/scripts/loop.sh <spec-dir> --check
```

This checks ids are unique, blockers resolve, criteria exist, statuses are legal, every `body` file is on disk, and the graph is acyclic — then prints the board with the blocked chain drawn. A cycle fails validation outright and names the issues that can never become workable.

### 8. Report

Show the user the board and name the starting frontier (everything with no blockers). Say which specs must merge before this one starts, or that it can start at any time. Name the review and closing issues you added, and say whether react-doctor is one of them and why. Then tell them to run:

```bash
~/.claude/scripts/loop.sh <spec-dir> --model sonnet
```

## Re-running on a spec that's already in flight

Never touch `status` on issues that are `done` or `claimed`, and never touch `ledger` — that's execution state and rewriting it loses the record of what was built. Add new issues to the array in the position their priority warrants, and only edit the `criteria` or `body` of issues still `ready`. The one sanctioned exception, for an issue that's stuck rather than merely in flight, is the replan flow below.

**Maintain the first review's total edge set.** That is `correctness-review`, or `quality-review` in a spec written before the two were split. Any issue you add — including issues created by splitting one under `--replan` — must also be appended to that review's `blocked_by`, or the review runs before the effort is actually finished. If an added issue brings React code into an effort that had none, and CI runs React Doctor, add the react-doctor issue as §6b describes.

## Replanning a stuck issue (--replan)

Invoked as `/to-issues <spec-dir> --replan <issue-id>` when `loop.sh` has circuit-broken on an issue at its `ISSUE_ATTEMPT_LIMIT` and told the user to run this.

1. Read the issue: its body, its full `attempts` array, and the logs under `<spec-dir>/attempts/` for it.
2. Diagnose why it's stuck: the criteria are wrong, the slice is too big, or a real blocker was missed.
3. Fix it — one of:
   - Rewrite the `criteria` and/or `body` in place.
   - Split it into smaller issues, inserted at its position in the array.
   - Add a `blocked_by` edge for a blocker that was genuinely missing.
4. On any issue you rewrite or replace: reset its `status` to `"ready"`, clear its `attempts` array, and delete its `claim_sha` field (the sha `loop.sh` recorded at first claim; leaving it would make the criteria review diff from before the abandoned attempts). This is the **one** sanctioned exception to "never write `attempts`" and "never touch status on issues that are done or claimed" — it applies only to the issue(s) being replanned, never to `done` issues or to `ledger`.
5. Re-run `loop.sh <spec-dir> --check` to confirm the graph is still valid before handing it back.

## Anti-patterns

- **Layer slices.** "Add types", then "add the service", then "wire the UI" — nothing is shippable until the last one, and the first two can't be verified.
- **Cross-referencing siblings.** "Reuse the helper from `vorp-seam`." The implementer can't see that issue's ticket. If it's a direct blocker, its `## Comments` will arrive — but only what the implementing agent chose to write there, which you can't know in advance. Anything the slice genuinely depends on goes in the criteria.
- **Restating invariants in bodies.** They're already in every prompt. Repetition just crowds the part that's specific to this issue.
- **Blocking on preference.** Every false edge in `blocked_by` narrows the frontier and lengthens the run.
- **Unfalsifiable criteria.** If nothing observable distinguishes done from not-done, the loop can't tell either.
