#!/usr/bin/env python3
"""Stop: while a feature is in build (.sdlc/local/state.json `phase:
build`, the /sdlc orchestrator's), a turn does not end with the gates
failing (docs/design/sdlc-agents.md 9). Outside a build it does nothing,
at once: most sessions never have a state.json.

The gates, about 7 s in all: `make check`, lcars-ui/test/code_rules.py,
lcars-ui/test/rules.py and `scripts/growth.py check <feature>` (which
fails only once the captain turns enforcing on: until then it warns, and
its warning is not a block). At most MAX_BLOCKS blocks in a row, then the
turn may end and says why (the package's rule; Claude Code's own cap is 8).

Under an engineer (LCARS_ENG_NAME, set by engineer.py's --settings) it
stands down: engineer.py's turn-ended runs gate() below itself, first, so
the block and the seat agree (a Stop hook that blocked while turn-ended
had already passed the seat on would hand the seat away mid-turn). One
gate run per Stop either way.

Any error of its own lets the turn end: a broken hook must not trap a
session."""
import json, os, subprocess, sys, time

MAX_BLOCKS = 3
BUDGET_S = 60


def root_of(cwd):
    p = subprocess.run(["git", "-C", cwd or ".", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def state(root):
    try:
        with open(os.path.join(root, ".sdlc/local/state.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def checks(root, feature):
    """(label, argv) of the gates, cheapest first."""
    py = sys.executable or "python3"
    return [("make check", ["make", "-s", "check"]),
            ("code_rules.py", [py, "lcars-ui/test/code_rules.py"]),
            ("rules.py", [py, "lcars-ui/test/rules.py"]),
            (f"growth.py check {feature}", [py, "scripts/growth.py", "check", feature])]


def put(path, n):
    with open(path, "w") as fh:
        fh.write(str(n))


def gate(root):
    """(block, reason) for the tree at root: block False when there is no
    build under way or every gate passes (or the blocks ran out, reason
    then saying so). The counter of blocks in a row is the worktree's own,
    in .sdlc/local/stop-blocks."""
    st = state(root)
    if st.get("phase") != "build" or not st.get("feature"):
        return False, ""
    cnt = os.path.join(root, ".sdlc/local/stop-blocks")
    try:
        with open(cnt) as fh:
            n = int(fh.read().strip() or 0)
    except (OSError, ValueError):
        n = 0
    t0, failed = time.time(), []
    for label, argv in checks(root, str(st["feature"])):
        left = BUDGET_S - (time.time() - t0)
        if left <= 1:
            failed.append((label, "not run: the gate's 60 s were spent"))
            break
        try:
            p = subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=left)
        except subprocess.TimeoutExpired:
            failed.append((label, "timed out"))
            break
        if p.returncode != 0:
            failed.append((label, (p.stdout + p.stderr).strip()[-1500:]))
    os.makedirs(os.path.dirname(cnt), exist_ok=True)
    if not failed:
        put(cnt, 0)
        return False, ""
    if n >= MAX_BLOCKS:
        put(cnt, 0)
        return False, (f"the build's gates still fail after {MAX_BLOCKS} blocks ("
                       + ", ".join(l for l, _ in failed) + "): the turn ends; say so in the Report")
    put(cnt, n + 1)
    body = "\n\n".join(f"== {l} ==\n{o}" for l, o in failed)
    return True, (f"The gates fail for '{st['feature']}' (block {n + 1}/{MAX_BLOCKS}); fix them before the "
                  f"turn ends:\n{body}")


def main():
    if os.environ.get("LCARS_ENG_NAME"):
        return 0  # engineer.py's turn-ended runs gate() itself
    try:
        h = json.loads(sys.stdin.read() or "{}")
        root = root_of(h.get("cwd") or os.getcwd())
        if not root:
            return 0
        block, why = gate(root)
    except Exception:  # noqa: BLE001 - fail open
        return 0
    if block:
        print(json.dumps({"decision": "block", "reason": why}))
    elif why:
        print(json.dumps({"systemMessage": why}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
