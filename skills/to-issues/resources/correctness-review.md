# Correctness review

Find what is wrong with an effort's whole diff, prove it, and fix it. Structure, naming and style belong to `quality-review`. Skip anything that a linter, the type checker or CI already enforces.

## 1. Set the scope

- The diff runs from the parent of the first ledger commit to HEAD. Confirm that it isn't empty.
- Read `spec.json` (never edit it), `NOTES.md`, and every issue's `## Comments`.
- Report only defects in code that this effort added or changed, or that its changes caused elsewhere. List older bugs under `## Comments` without fixing them.
- If the repo keeps notes from earlier reviews, read them. The same kinds of defect come back in new modules.
- Work out the expected load from the repo (one person running a script, or many users and processes) and judge scale against that.

## 2. Review

Each issue was already judged alone against its own criteria. Passing that is no evidence that the code is correct, so read every changed line as if nobody had reviewed it. Then look at how the issues work together.

Above about 1,000 changed source lines (leave out tests, docs and generated files), split the diff by area and give each area to a read-only subagent, all in parallel, with one more for the spec check. Give each one this section and section 3, the diff command and its area. Tell each one not to spawn agents or invoke a review skill. Without subagents, do the same passes yourself, one at a time.

**Spec check.** Compare the whole diff with the spec's summary, invariants, out-of-scope list and every issue's criteria. Look for requirements that are missing or partial, behavior nobody asked for, and requirements that look done but work wrongly. Where the spec is silent, judge by what a reasonable user would expect.

**Code check.** Read the code around the diff, not only the diff: callers of each changed function, the functions it calls, and its tests.

- **Bugs.** Wrong results, crashes, and edge cases: empty, zero, last item, rounding, time zones, and the values on each side of every limit. A fix made in one caller while the shared function stays broken.
- **Breakage elsewhere.** What a symbol search won't show: stored rows and queues that already exist in production, JSON that another service reads, cache keys, library behavior at the pinned version, and the order that things run in.
- **Security and data loss.** Missing permission checks, injection, secrets, fields leaking to the wrong audience, swallowed errors, writes in the wrong order or without a transaction.
- **Scale.** Check-then-write races, retries that repeat a side effect, a query per item, lists or memory that only grow.
- **Release safety.** Migrations against existing data, old and new code running at the same time, features that escape their flag, new environment variables or setup steps that nobody documented.
- **Missing tests.** Risky new logic with no test that would fail if it broke.

**Absence check.** Most defects that past reviews missed were visible in the diff, and many were something that wasn't there. Reading the code that exists won't show them, so make a second pass. List each item below that the diff adds or changes, and answer its questions with a `file:line` or "missing":

- **Each call to another service or model:** What is its timeout? What caps its retries and concurrency? Does an empty or partial response count as success?
- **Each write:** Is the permission checked for this exact record and its parent, not only for reads? What stops an older or concurrent write from overwriting a newer one? Do all paths take locks in the same order? If the process dies right after it, what finishes the work?
- **Each query, list, job and log:** What limits its size, and what deletes old rows?
- **Each value from a user, an email, a model or another service:** What bounds it? Could someone forge it to look trusted?
- **Each key, timestamp and format that two places share:** Do both sides agree on precision, separator, time zone and version?

**Use it.** If the effort changes a screen and the repo has a way to run the app, use each changed control once the way a person would: type into it, submit it, go back, reload.

## 3. Prove each finding

A finding is a guess until you prove it. For each one:

1. Name the input or situation and the wrong result it causes. If you can't, drop it.
2. Try to disprove it. Look for a guard upstream, a type that rules it out, or a decision recorded in the spec, an ADR or a `shortcut:` comment. "This looks fine" needs evidence too: before you clear a doubt about ordering, keys, time or concurrency, try a concrete counterexample.
3. Reproduce it with a failing test, or with a script or command. When a run can't reach it (a race, a lock order, a missing timeout), trace the failure step by step with a `file:line` for each step. Verify a subagent's finding yourself.

A finding is proven when you reproduced it or traced every step. If a step rests on a guess, don't fix it. Record it as unproven, with the check that would settle it. Finding nothing is a valid result. Never invent a finding or raise its severity.

## 4. Fix

- For each proven defect, commit the smallest fix at the root cause together with a test that fails without it. When no test can reach the defect (section 3), put a code comment at the fix that states the failure it prevents, and record the trace under `## Comments`. Name `correctness-review` in the message. For a missing test, commit the test and check that it fails when you break the code it covers.
- Never leave a proven defect because fixing it changes behavior. Changing wrong behavior is this issue's job.
- Don't restructure code or add features. If a fix needs a redesign or a product decision, record it instead. Report BLOCKED only when shipping without it would lose data, expose data or break something users have today.
- When all the fixes are in, review the combined fix diff once with this same rubric. Fix what that finds, then stop. Don't loop until the review comes back clean.

## 5. Record

Under this issue's `## Comments`, list:

- **Fixed:** the defect, how it was proven, and the test, or why no test can reach it.
- **Unproven or left:** the risk, the check that would settle it, and why it wasn't fixed. The ship issue copies these into the PR or MR.
- **Dropped:** how many findings you dropped, and the main reasons.
