# Correctness review

Find what is wrong with an effort's whole diff, prove it, and fix it. Structure, naming and style belong to `quality-review`. Skip anything that a linter, the type checker or CI already enforces.

## 1. Set the scope

- The diff runs from the parent of the first ledger commit to HEAD. Confirm that it isn't empty.
- Read `spec.json` (never edit it), `NOTES.md`, and every issue's `## Comments`.
- Report only defects in code that this effort added or changed, or that its changes caused elsewhere. List older bugs under `## Comments` without fixing them.
- Work out the expected load from the repo (one person running a script, or many users and processes) and judge scale against that.

## 2. Review

Each issue was already judged alone against its own criteria. Look hardest at what that misses: how the issues work together, and code that the diff doesn't show.

If the diff is too large to read closely in one pass, split it by area and give each area to a read-only subagent, all in parallel, with one more for the spec check. Give each one this section and section 3, the diff command and its area. Tell each one not to spawn agents or invoke a review skill. Without subagents, do the same passes yourself, one at a time.

**Spec check.** Compare the whole diff with the spec's summary, invariants, out-of-scope list and every issue's criteria. Look for requirements that are missing or partial, behavior nobody asked for, and requirements that look done but work wrongly. Where the spec is silent, judge by what a reasonable user would expect.

**Code check.** Read the code around the diff, not only the diff: callers of each changed function, the functions it calls, and its tests.

- **Bugs.** Wrong results, crashes, and edge cases: empty, zero, last item, rounding, time zones, and the values on each side of every limit. A fix made in one caller while the shared function stays broken.
- **Breakage elsewhere.** What a symbol search won't show: stored rows and queues that already exist in production, JSON that another service reads, cache keys, library behavior at the pinned version, and the order that things run in.
- **Security and data loss.** Missing permission checks, injection, secrets, fields leaking to the wrong audience, swallowed errors, writes in the wrong order or without a transaction.
- **Scale.** Check-then-write races, retries that repeat a side effect, a query per item, lists or memory that only grow.
- **Release safety.** Migrations against existing data, old and new code running at the same time, features that escape their flag, new environment variables or setup steps that nobody documented.
- **Missing tests.** Risky new logic with no test that would fail if it broke.

## 3. Prove each finding

A finding is a guess until something runs. For each one:

1. Name the input or situation and the wrong result it causes. If you can't, drop it.
2. Try to disprove it. Look for a guard upstream, a type that rules it out, or a decision recorded in the spec, an ADR or a `shortcut:` comment.
3. Reproduce it with a failing test, or with a script or command when a test can't reach it yet. Verify a subagent's finding yourself.

If a finding survives step 2 but you can't reproduce it, don't fix it. Record it as unproven, with the check that would settle it. Finding nothing is a valid result. Never invent a finding or raise its severity.

## 4. Fix

- For each proven defect, commit the smallest fix at the root cause together with a test that fails without it. Name `correctness-review` in the message. For a missing test, commit the test and check that it fails when you break the code it covers.
- Don't restructure code or add features. If a fix needs a redesign or a product decision, record it instead. Report BLOCKED only when shipping without it would lose data, expose data or break something users have today.
- When all the fixes are in, review the combined fix diff once with this same rubric. Fix what that finds, then stop. Don't loop until the review comes back clean.

## 5. Record

Under this issue's `## Comments`, list:

- **Fixed:** the defect, how it was proven, and the test.
- **Unproven or left:** the risk, the check that would settle it, and why it wasn't fixed. The ship issue copies these into the PR or MR.
- **Dropped:** how many findings you dropped, and the main reasons.
