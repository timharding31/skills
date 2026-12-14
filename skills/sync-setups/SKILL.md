---
name: sync-setups
description: Two-way sync of skills, tools, and scripts between ~/.claude and the public timharding31/skills repo. Use when Tim asks to sync setups, sync skills, or check for drift between work and home.
user_invocable: true
---

# Sync setups

Tim keeps two Claude Code setups that share content through the public repo `timharding31/skills`:

- At home, `~/.claude` is a clone of the public repo, so a sync is a pull and a push.
- At work, `~/.claude` is a separate git repo, and the public repo is cloned at `~/personal/skills`. A sync copies files between the two trees.

`SYNC_LOCAL`, `SYNC_PUBLIC`, and `SYNC_PUBLIC_REMOTE` override those paths and the remote. A change made in either setup goes into the public repo, and from there into the other setup.

The script is `scripts/sync.py`. It decides the direction for each file with a three-way compare. The base is the public commit recorded in `~/.claude/.sync-state.json` by the last `mark`:

- The public file matches the base, so the local side changed: `push`.
- The local file matches the base, so the public side changed: `pull`.
- Both changed: `conflict`.
- No base is recorded yet: `unknown`. Decide each one by reading the diff.

`.sync-manifest` in the public repo lists the shared paths, one per line. A line starting with `!` marks a path whose two copies differ on purpose. The script never syncs those paths. Paths that one setup keeps to itself (employer-specific skills at work, for example) go in the `ignore` list in that machine's `.sync-state.json`. That list never reaches the public repo.

When a whole item is missing on one side, the script copies it from the other side. It never infers that a whole item was deleted. To delete a shared item, delete it on both sides and remove its line from the manifest. Deleting a single file inside a shared item syncs normally.

`~/.claude/skills` and `~/personal` are outside the sandbox's write allowlist. Run `apply`, `take`, `mark`, and git commands in either repo with the sandbox disabled.

## Steps

1. Run `python3 scripts/sync.py status`. If it prints `same_tree`, `~/.claude` is itself a clone of the public repo (the home setup), and syncing is plain git on that one repo:
   - If it is `behind`, run `git -C ~/.claude pull --ff-only`. If it has diverged, stop and ask.
   - If it has `dirty` entries, run the privacy check in step 6 on them, commit them, and push with `gp`.
   - Report what came in and what went out, then stop.
2. Check both repo tips in the report.
   - `fetch_ok: false`: say which remote failed, and continue with the local state.
   - The public clone is `behind`: run `git -C ~/personal/skills pull --ff-only` and re-run status. If it has diverged, stop and ask.
   - `dirty` entries in either repo: these are uncommitted changes. They count as that side's change, and the script already includes them. Mention them, and include them in the commit for that side.
3. Show the actions as one short table of path, action, and a one-line summary of the diff. Show the diff for every `conflict` and `unknown`.
4. Resolve each conflict:
   - If one side is a strict superset of the other, `take` that side.
   - Otherwise merge by hand: `git merge-file -p <local> <base> <public>`, where the base is `git -C ~/personal/skills show <base_sha>:<path>`. Write the result to the local copy, then run `take <path> local`.
   - If the two copies have grown apart on purpose, ask Tim whether to mark the path `!` in the manifest.
5. Handle the `candidates`, which are items on either side that are missing from the manifest and the ignore list. Ask Tim once about each one: share it (add it to the manifest), mark it as diverged (`!`), or ignore it on this machine.
6. Before anything goes to the public repo, run a privacy check on every pushed file and every newly shared item. Grep for employer names, internal hostnames, GitLab groups, teammates' usernames, tokens, and private URLs. The machine's `.sync-state.json` can keep extra terms in `private_patterns`. If anything matches, do not push that file. Show the match to Tim.
7. Run `python3 scripts/sync.py apply`. Then apply any `take` resolutions that are still open.
8. Commit each repo that changed. List the synced paths in the message.
   - Public repo: commit to `main` and push with the `gp` alias (a hook blocks `git push` from the Bash tool).
   - Local user scope, if it is a git repo: commit there too. Push only if Tim asks.
9. Run `python3 scripts/sync.py mark` after the public commit, so the next run compares against this sync.
10. Report in a few lines what you pulled, what you pushed, and anything you skipped and why.

## First run on a machine

If no base is recorded, use the last public commit that came from a sync. Find it with `git -C ~/personal/skills log --oneline --grep -i sync`, put it in `.sync-state.json` as `public_sha`, then run status. That way only real differences show up as push or pull, not every file.
