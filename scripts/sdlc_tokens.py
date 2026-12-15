#!/usr/bin/env python3
"""Tokens per /sdlc phase from one session's transcripts
(docs/design/hermes-reuse.md, "7. Slice 7 measure").

Usage:
    scripts/sdlc_tokens.py PROJECT_DIR SESSION_ID

PROJECT_DIR is Claude Code's folder for the worktree
(~/.claude/projects/<worktree, slashes as dashes>), SESSION_ID the session's
id: its transcript is PROJECT_DIR/SESSION_ID.jsonl and its subagents'
PROJECT_DIR/SESSION_ID/subagents/agent-*.jsonl, each with a .meta.json
beside it naming its agentType. Out comes a Markdown table of tokens and W
per phase: cache read, cache write, output, W and its share.

A reply with several content blocks is written as several lines repeating
one `usage`, so replies are counted once by message.id. Phase = the
subagent's agentType; the session's own replies are the orchestrator.
W = input + 0.1 cache read + 2 cache write + 5 output: input-equivalent
tokens at the API's list ratios (the 1-hour cache's write), one figure to
compare runs by. Read-only: it opens the transcripts and nothing else.
"""
import glob
import json
import os
import sys
from collections import defaultdict

FIELDS = (
    ("in", "input_tokens"),
    ("cr", "cache_read_input_tokens"),
    ("cw", "cache_creation_input_tokens"),
    ("out", "output_tokens"),
)


def tally(path, acc):
    seen = set()
    with open(path) as f:
        for ln in f:
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            m = d.get("message") or {}
            u, mid = m.get("usage"), m.get("id")
            if not u or not mid or mid in seen:
                continue
            seen.add(mid)
            for k, field in FIELDS:
                acc[k] += u.get(field) or 0


def weight(a):
    return a["in"] + 0.1 * a["cr"] + 2 * a["cw"] + 5 * a["out"]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    proj, sess = sys.argv[1], sys.argv[2]
    acc = defaultdict(lambda: defaultdict(int))
    runs = defaultdict(int)
    tally(os.path.join(proj, sess + ".jsonl"), acc["orchestrator"])
    runs["orchestrator"] = 1
    sub = os.path.join(proj, sess, "subagents", "agent-*.jsonl")
    for p in sorted(glob.glob(sub)):
        meta = p[: -len(".jsonl")] + ".meta.json"
        kind = "?"
        if os.path.exists(meta):
            with open(meta) as f:
                kind = json.load(f).get("agentType", "?")
        tally(p, acc[kind])
        runs[kind] += 1
    tot = sum(weight(a) for a in acc.values()) or 1
    print("| phase | runs | cache read | cache write | output | W | share |")
    print("|---|---|---|---|---|---|---|")
    for k, a in acc.items():
        print(
            f"| {k} | {runs[k]} | {a['cr'] / 1e6:.1f}M | {a['cw'] / 1e6:.2f}M"
            f" | {a['out'] / 1e3:.0f}k | {weight(a) / 1e6:.2f}M"
            f" | {weight(a) / tot:.0%} |"
        )
    cr = sum(a["cr"] for a in acc.values())
    cw = sum(a["cw"] for a in acc.values())
    out = sum(a["out"] for a in acc.values())
    print(
        f"| **all** | | {cr / 1e6:.1f}M | {cw / 1e6:.2f}M | {out / 1e3:.0f}k"
        f" | {tot / 1e6:.2f}M | |"
    )


if __name__ == "__main__":
    main()
