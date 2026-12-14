#!/usr/bin/env python3
"""Two-way sync between the user scope (~/.claude) and the public skills repo.

  sync.py status          report repo tips, local changes, and per-file actions
  sync.py apply           copy every clean pull and push, leave conflicts alone
  sync.py take PATH SIDE  resolve one file: copy from SIDE (local|public) to the other
  sync.py mark            record the public repo's HEAD as the new sync base

The base for the three-way compare is the public commit stored in
~/.claude/.sync-state.json by the last `mark`. The manifest of shared paths is
.sync-manifest in the public repo.
"""
import filecmp
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

LOCAL = Path(os.environ.get("SYNC_LOCAL", "~/.claude")).expanduser()
PUBLIC = Path(os.environ.get("SYNC_PUBLIC", "~/personal/skills")).expanduser()
STATE = LOCAL / ".sync-state.json"
MANIFEST = PUBLIC / ".sync-manifest"
PUBLIC_REMOTE = os.environ.get("SYNC_PUBLIC_REMOTE", "timharding31/skills")
ROOTS = ("skills", "tools", "scripts")
JUNK = {".claude", "node_modules", ".DS_Store", "__pycache__", ".trash", "synced"}


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)} in {repo}: {r.stderr.strip()}")
    return r


def load_state():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def load_manifest():
    shared, diverged = [], []
    if MANIFEST.exists():
        for line in MANIFEST.read_text().splitlines():
            line = line.split("#")[0].strip()
            if line:
                (diverged if line.startswith("!") else shared).append(line.lstrip("!"))
    return shared, diverged


def files_under(root, item):
    base = root / item
    if base.is_symlink() or not base.exists():
        return set()
    if base.is_file():
        return {item}
    out = set()
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in JUNK and not (Path(dirpath) / d).is_symlink()]
        for f in filenames:
            if f not in JUNK:
                out.add(str((Path(dirpath) / f).relative_to(root)))
    return out


def base_bytes(sha, path):
    if not sha:
        return None
    r = subprocess.run(["git", "-C", str(PUBLIC), "show", f"{sha}:{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def read(root, path):
    p = root / path
    return p.read_bytes() if p.is_file() else None


def classify(sha):
    shared, _ = load_manifest()
    actions = []
    for item in shared:
        lo_files, pu_files = files_under(LOCAL, item), files_under(PUBLIC, item)
        # An item missing on one side is new on the other. Delete a whole item by editing the manifest.
        has_base = bool(lo_files) and bool(pu_files)
        for path in sorted(lo_files | pu_files):
            lo, pu = read(LOCAL, path), read(PUBLIC, path)
            if lo == pu:
                continue
            if not sha:
                kind = "unknown"
            else:
                b = base_bytes(sha, path) if has_base else None
                kind = "push" if pu == b else "pull" if lo == b else "conflict"
            actions.append({"path": path, "action": kind,
                            "local": lo is not None, "public": pu is not None})
    return actions


def candidates(state):
    shared, diverged = load_manifest()
    known = set(shared) | set(diverged) | set(state.get("ignore", []))
    out = []
    for side, root in (("local", LOCAL), ("public", PUBLIC)):
        for r in ROOTS:
            d = root / r
            if not d.is_dir():
                continue
            for e in sorted(d.iterdir()):
                rel = f"{r}/{e.name}"
                if e.name in JUNK or e.name.startswith(".") or e.is_symlink() or rel in known:
                    continue
                out.append({"path": rel, "only_on": side if not (
                    (PUBLIC if side == "local" else LOCAL) / rel).exists() else "both"})
    seen, uniq = set(), []
    for c in out:
        if c["path"] not in seen:
            seen.add(c["path"])
            uniq.append(c)
    return uniq


def repo_report(repo):
    if not (repo / ".git").exists():
        return {"repo": str(repo), "git": False}
    fetch = git(repo, "fetch", "-q", check=False)
    head = git(repo, "rev-parse", "--short", "HEAD").stdout.strip()
    ab = git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}", check=False)
    ahead, behind = (ab.stdout.split() + ["?", "?"])[:2] if ab.returncode == 0 else ("?", "?")
    dirty = [l for l in git(repo, "status", "--porcelain").stdout.splitlines()
             if l[3:].split("/")[0] in ROOTS or l[3:] == ".sync-manifest"]
    return {"repo": str(repo), "head": head, "ahead": ahead, "behind": behind,
            "fetch_ok": fetch.returncode == 0, "fetch_error": fetch.stderr.strip()[:200] or None,
            "dirty": dirty}


def copy(src_root, dst_root, path):
    src, dst = src_root / path, dst_root / path
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    elif dst.exists():
        dst.unlink()


def is_public_clone(repo):
    r = git(repo, "remote", "get-url", "origin", check=False)
    return r.returncode == 0 and PUBLIC_REMOTE in r.stdout


def cmd_status():
    if LOCAL.resolve() == PUBLIC.resolve() or is_public_clone(LOCAL):
        print(json.dumps({"same_tree": True, "local": repo_report(LOCAL)}, indent=2))
        return
    state = load_state()
    sha = state.get("public_sha")
    print(json.dumps({
        "local": repo_report(LOCAL),
        "public": repo_report(PUBLIC),
        "base": sha,
        "manifest": MANIFEST.exists(),
        "actions": classify(sha),
        "candidates": candidates(state),
    }, indent=2))


def cmd_apply():
    done = []
    for a in classify(load_state().get("public_sha")):
        if a["action"] == "pull":
            copy(PUBLIC, LOCAL, a["path"])
        elif a["action"] == "push":
            copy(LOCAL, PUBLIC, a["path"])
        else:
            continue
        done.append(f'{a["action"]} {a["path"]}')
    print("\n".join(done) or "nothing to apply")


def cmd_take(path, side):
    src, dst = (LOCAL, PUBLIC) if side == "local" else (PUBLIC, LOCAL)
    copy(src, dst, path)
    print(f"{path}: {side} -> other side")


def cmd_mark():
    if git(PUBLIC, "status", "--porcelain").stdout.strip():
        raise SystemExit("public repo has uncommitted changes; commit before mark")
    state = load_state()
    state["public_sha"] = git(PUBLIC, "rev-parse", "HEAD").stdout.strip()
    STATE.write_text(json.dumps(state, indent=2) + "\n")
    print(f"base -> {state['public_sha'][:7]}")


if __name__ == "__main__":
    args = sys.argv[1:]
    match args:
        case ["status"]: cmd_status()
        case ["apply"]: cmd_apply()
        case ["take", path, ("local" | "public") as side]: cmd_take(path, side)
        case ["mark"]: cmd_mark()
        case _: raise SystemExit(__doc__)
