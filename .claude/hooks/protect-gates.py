#!/usr/bin/env python3
"""PreToolUse, on the edit tools (Edit, Write, MultiEdit, NotebookEdit):
no Claude session loosens the gates (docs/design/sdlc-agents.md 9). The
captain's decision 4: this runs in every Claude Code session opened in the
repo or a worktree, his own included; he edits these files in an editor or
with git.

It matches the edit tools only, never Bash: it must never refuse the
deploy's suite, the release build or a person's editor. A gate file written
through the shell is not stopped here; the review and the deploy's are the
backstop (the package's gap too, written down in the note).

Exit 2 with the reason on stderr refuses the edit (Claude reads why). Any
error of its own lets the edit through: a broken hook must not stop every
edit of every session."""
import json, os, sys

# Repo-relative paths: a file, or a folder and everything under it ("/" at
# the end). Matched against the path's tail, so they hold in any checkout
# or worktree, wherever it is.
PROTECTED = [
    ".sdlc/budgets.json",        # the numbers, the captain's
    ".sdlc/features/",           # the record the trend is read from (growth.py record writes it)
    ".claude/hooks/",            # these hooks
    ".claude/settings.json",     # their wiring
    "scripts/growth.py",         # the gate's own measure
    "scripts/test_growth.py",    # and its tests
]
# Not here, by Number One's decision of 2026-11-28: lcars-ui/test/rules.py and
# code_rules.py. They are tests that grow with every UI rule ("every rule
# ships with its check"), and a census that falls has its pin lowered in the
# same commit (code-rules.md); a loosened pin is the review's to catch.

WHY = ("{rel} is gate configuration (docs/design/sdlc-agents.md 9): no Claude session edits it, "
       "the captain's included. Fix the code, not the gate; a change to the gate is the captain's, "
       "made by hand in an editor or git.")


def refused(path):
    """The protected entry a path falls under, or None."""
    if not path:
        return None
    p = os.path.normpath(path).replace(os.sep, "/")
    for rel in PROTECTED:
        if rel.endswith("/"):
            if ("/" + rel) in (p + "/") or p.startswith(rel):
                return rel
        elif p == rel or p.endswith("/" + rel):
            return rel
    return None


def main():
    try:
        h = json.loads(sys.stdin.read() or "{}")
        ti = h.get("tool_input") or {}
        paths = [ti.get("file_path"), ti.get("notebook_path")]
        paths += [e.get("file_path") for e in ti.get("edits") or [] if isinstance(e, dict)]
        for path in paths:
            rel = refused(path if not path or os.path.isabs(path) else os.path.join(h.get("cwd") or "", path))
            if rel:
                print(WHY.format(rel=rel), file=sys.stderr)
                return 2
    except Exception:  # noqa: BLE001 - fail open
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
