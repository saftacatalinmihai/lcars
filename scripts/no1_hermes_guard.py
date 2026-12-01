#!/usr/bin/env python3
"""Number One's guardrail in the Hermes harness (docs/design/hermes-harness.md):
a pre_tool_call shell hook. Hermes pipes the call as JSON on stdin
({"tool_name": "terminal", "tool_input": {"command": ...}, ...}); a refusal
is a block directive on stdout and exit 2, which Hermes honours even with
no JSON (its Claude Code-compatible code), and the hook is declared
fail_closed, so a crash or a timeout blocks too.

The rules are not written here. The seed (scripts/no1_hermes_seed.py)
copies this file into the profile's hooks/ beside no1-guard.json, which
holds engineer.py's no1_denies() - the deny list of Number One's Claude
Code permissions, the one list - plus the Hermes-only needles (its own
secrets, the journal's files by name), and, while the profile runs in
parallel with the live Number One, the shadow rule: no1.py's reads only.
Claude Code's rule syntax is kept, and read the way Claude Code reads it:
`Bash(x:*)` a prefix, `Bash(pat)` a glob over the whole command (or one
of its parts) where * spans anything, spaces too; `Edit(//abs/**)` and
`Read(//abs)` a path glob, ** any depth, * one name.

A guardrail, not a sandbox: Hermes's terminal has no allow list, so an
interpreter can reach what a needle names under another spelling. The
code_execution and computer_use toolsets are off in the profile for that
reason (the seed); what is left is the same needles the Claude Code
Number One had, over every command it runs.
"""

import json
import os
import re
import shlex
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RULES = os.environ.get("NO1_GUARD_RULES") or os.path.join(HERE, "no1-guard.json")
LOG = os.environ.get("NO1_GUARD_LOG") or os.path.join(HERE, "no1-guard.log")
HOME = os.path.expanduser("~")

# a command's parts: what a shell runs one after another or piped, and what
# it runs inside $(...) or backticks - each is matched on its own as well as
# the whole, as Claude Code checks each subcommand of a compound one
SPLIT = re.compile(r"\|\||&&|[;|&\n`]|\$\(|\)")
# what may stand before the command a prefix rule names
LEAD = re.compile(r"^(?:\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*|sudo|command|exec|nohup|nice|time|"
                  r"timeout\s+\S+|env(?:\s+-\S+)*)\s+)+")

# the file tools: which rules a path is held to
WRITES = {"write_file", "patch", "edit_file", "create_file", "delete_file", "move_file"}
READS = {"read_file", "search_files", "list_files", "view_file"}


def glob_re(pat, path=False):
    """A Claude Code rule's pattern as a regex. In a Bash rule * is
    anything; in a path rule ** is any depth and * one name."""
    out, i = [], 0
    while i < len(pat):
        if pat.startswith("**", i) and path:
            out.append(".*")
            i += 2
        elif pat[i] == "*":
            out.append("[^/]*" if path else ".*")
            i += 1
        else:
            out.append(re.escape(pat[i]))
            i += 1
    return re.compile("".join(out) + r"\Z", re.S)


def compile_rules(rules):
    """{"deny": [rule, ...], ...} into (bash prefixes, bash globs, edit
    globs, read globs)."""
    pre, glob, edit, read = [], [], [], []
    for r in rules.get("deny", []):
        m = re.fullmatch(r"(Bash|Edit|Read)\((.*)\)", r, re.S)
        if not m:
            continue  # NotebookEdit and the like: no such tool here
        kind, pat = m.groups()
        if kind == "Bash":
            if pat.endswith(":*"):
                pre.append((r, pat[:-2]))
            else:
                glob.append((r, glob_re(pat)))
        else:
            # "//abs" is an absolute path in Claude Code's rules, "~/x" the home
            p = pat[1:] if pat.startswith("//") else pat
            p = os.path.join(HOME, p[2:]) if p.startswith("~/") else p
            (edit if kind == "Edit" else read).append((r, glob_re(p, path=True)))
    return pre, glob, edit, read


def parts(cmd):
    return [p.strip() for p in SPLIT.split(cmd) if p.strip()]


def bash_denied(cmd, pre, glob):
    """The first rule the command breaks, or None."""
    whole = cmd.strip()
    for p in [whole, *parts(cmd)]:
        bare = LEAD.sub("", p)
        for rule, prefix in pre:
            for c in (p, bare):
                if c == prefix or c.startswith(prefix + " ") or (prefix.endswith(" ") and c.startswith(prefix)):
                    return rule
        for rule, rx in glob:
            if rx.match(p) or rx.match(bare):
                return rule
    return None


def words(part):
    try:
        return shlex.split(part)
    except ValueError:
        return part.split()


def shadow_denied(cmd, shadow):
    """While the profile shadows the live Number One, no1.py's reads only
    (and engineer.py's): an order, a log line, a deploy or a sync from
    here would act beside the one on watch."""
    if not shadow:
        return None
    for p in parts(cmd):
        w = words(LEAD.sub("", p))
        while w and os.path.basename(w[0]).startswith("python"):
            w = w[1:]
        if not w:
            continue
        prog = os.path.basename(w[0])
        if prog not in ("no1.py", "engineer.py"):
            continue
        args = w[1:]
        verb = " ".join(args[:2])
        allowed = shadow.get(prog, [])
        ok = any(verb == a or verb.startswith(a + " ") or (args[:1] == [a]) for a in allowed)
        if prog == "no1.py" and args[:1] == ["api"] and len(args) > 1 and args[1].upper() in ("GET", "HEAD"):
            ok = True
        if prog == "no1.py" and args[:1] == ["journal"] and len(args) > 1:
            ok = args[1] in shadow.get("journal", [])
        if not ok:
            return f"shadow: {prog} {verb or '(no verb)'} acts for the live Number One; reads only until the switch"
    return None


def path_denied(path, rules):
    if not isinstance(path, str) or not path:
        return None
    full = os.path.realpath(os.path.expanduser(path))
    for rule, rx in rules:
        if rx.match(full) or rx.match(os.path.abspath(os.path.expanduser(path))):
            return rule
    return None


def decide(call, rules):
    """None to let the call run, else the reason it is refused."""
    pre, glob, edit, read = compile_rules(rules)
    tool = call.get("tool_name") or ""
    args = call.get("tool_input") or {}
    if not isinstance(args, dict):
        args = {}
    if tool in ("terminal", "process", "shell"):
        cmd = args.get("command") or args.get("cmd") or ""
        if not isinstance(cmd, str):
            cmd = json.dumps(cmd)
        if (r := bash_denied(cmd, pre, glob)):
            return f"Number One's deny list: {r}"
        return shadow_denied(cmd, rules.get("shadow"))
    paths = [args.get(k) for k in ("path", "file_path", "target", "source", "destination", "dir")]
    if tool in WRITES:
        for p in paths:
            if (r := path_denied(p, edit + read)):
                return f"Number One's deny list: {r}"
    if tool in READS:
        for p in paths:
            if (r := path_denied(p, read)):
                return f"Number One's deny list: {r}"
    return None


def main():
    try:
        call = json.load(sys.stdin)
    except ValueError:
        call = {}
    with open(RULES) as f:  # missing: the hook fails, and fail_closed blocks
        rules = json.load(f)
    why = decide(call, rules)
    if why is None:
        print("{}")
        return 0
    try:
        with open(LOG, "a") as f:
            what = json.dumps(call.get("tool_input"))[:300]
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {call.get('tool_name')} {what} -> {why}\n")
    except OSError:
        pass
    print(json.dumps({"decision": "block", "reason": why}))
    print(why, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
