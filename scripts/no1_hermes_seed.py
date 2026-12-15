#!/usr/bin/env python3
"""Seed Number One's Hermes profile (docs/design/hermes-harness.md).

    no1_hermes_seed.py [--profile no1] [--home DIR] [--live] [--no-config] [--dry-run]

Builds, in the profile's home (~/.hermes/profiles/<profile>):

- SOUL.md: Number One's brief (engineer.py's brief_no1, the one text both
  harnesses read), its no1.py command list moved to the number-one-ops
  skill, with a paragraph on what is different in Hermes;
- memories/USER.md: the captain - who, the zone, how orders come and
  what is the captain's alone;
- memories/MEMORY.md: the vital facts - the master page first, no1.py, the
  rooms, the deny list, the deploy rule and its escalations, the standing
  rules from Number One's Claude Code memory, the live version and every
  project's one line from the master page, to the limit's brim;
- skills/number-one/number-one-ops and skills/number-one/lcars-crew, with
  references/ (no1.py's usage verbatim, the memory files, the latest
  handover, the master page as read, the crew's design notes), and the
  imported lcars skill copied from the default profile;
- hooks/no1-guard.py and hooks/no1-guard.json: the pre_tool_call guard
  (scripts/no1_hermes_guard.py) and its rules, engineer.py's no1_denies();
- and, unless --no-config, the profile's config through `hermes -p
  <profile> config set` (the backend, the fallback, the terminal's cwd,
  the effort, the memory limits, fff, the guard and engineer.py's turn
  hooks) and its toolsets.

Re-runnable: what it wrote last time (memories/.seed.json) is replaced,
and so is any entry of the seed's own families whatever its old text
(seeds_own); one claimed only by its family or opening, not by the
seed's record or its text now, is named in the output ("replaced as an
older seed entry", the dry run too), its text in the backup. A memory
entry Number One added itself is never dropped:
the projects give way to it, and when the seed's required entries and
Number One's own still do not fit, that file is not written, the seed
says by how much and which entries are Number One's, and exits 1 (the
dry run too). Each file is copied to memories/.seed-backups/ before it is
rewritten, the last 5 kept. The captain's standing orders
(STANDING_ORDERS) open USER.md, always. A skill's SKILL.md Number One edited in place is
kept, the seed's beside it as SKILL.md.seed-new (write_own). --live drops the shadow rule (no1.py's reads only),
for the switch; until then the profile runs beside the live Number One.

Reads the journal only through no1.py (Number One's login): the master
page 17798, the latest Handover. Never the secrets: ~/.env is read by
engineer.py's own setting() for the owner's name alone.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engineer as E  # noqa: E402
import harness_hermes as H  # noqa: E402

HOME = os.path.expanduser("~")
SCRIPTS = os.path.join(E.LIVE, "scripts")
NO1_PY = os.path.join(SCRIPTS, "no1.py")
ENGINEER = os.path.join(SCRIPTS, "engineer.py")
CTX = os.path.join(SCRIPTS, "no1_hermes_ctx.py")
MASTER = 17798
MEMORY_LIMIT = 8000
USER_LIMIT = 3000
# the share of each limit the seed fills: the rest is Number One's own to write
FILL = 0.92
DELIM = "\n§\n"  # Hermes's memory entry delimiter (tools/memory_tool_store.py)
PROVIDER = "claude-subscription-directsdk-experimental"
LIVE_PLUGIN = "lcars-live"
# The one hard stop (hermes-reuse.md, slice 2; the captain's tick on question
# 4: ceilings warn, never stop, but for this). The no1 profile's history,
# 2026-11-12 to 12-08, 804 turns: the longest 30 model calls (p99 24), so
# three times that is a loop, never work; past it Hermes asks the model for a
# wrap-up with no more tools, and on_session_end (the seat's turn-ended
# hook) still fires (proved on a scratch home with a stand-in model).
MAX_TURNS = 90
# Wall clock per turn, a warning only: at 80% Hermes appends a wrap-up notice
# to the newest tool result, and past it a hung stream's implicit stale
# timeout shrinks to 60 s; nothing is killed. The longest turn on record took
# 58 minutes (an approval waited on), so two hours.
RUN_BUDGET_S = 7200
# the Claude Code Number One's memory: its project folder is named after
# the live checkout, the directory it runs in, with / as -
CLAUDE_MEMORY = os.path.join(HOME, ".claude", "projects", E.LIVE.replace("/", "-"), "memory")
# the toolsets that would run code past the terminal's guard
OFF_TOOLSETS = ("code_execution", "computer_use")
PLATFORMS = ("cli", "telegram", "api_server")
# the API server's toolset is the core less clarify (no1-hermes-api, design.md):
# Number One's questions reach the console by it
API_TOOLSETS = ["hermes-api-server", "clarify"]
# the API server's lines in the profile's .env, on loopback; its key is the seed's
API_ENV = {"API_SERVER_ENABLED": "true", "API_SERVER_HOST": "127.0.0.1", "API_SERVER_PORT": H.API_PORT}
# while shadowing: what of no1.py (and engineer.py) may run
SHADOW = {
    "no1.py": ["crew list", "crew poll", "crew diff", "crew deploy-status", "crew etas", "logs", "asks",
               "room list", "room log", "room show", "ask"],
    "engineer.py": ["list", "jobs", "queue", "poll", "deploy-status"],
    "journal": ["list", "get", "kinds", "stats", "tags", "search", "roles", "theme"],
}


def run(args, **kw):
    return subprocess.run(args, capture_output=True, text=True, timeout=kw.pop("timeout", 60), **kw)


def no1(*args, no1_py=NO1_PY):
    """no1.py's answer, or "" (with a warning) when it fails."""
    r = run([no1_py, *args], cwd=HOME)
    if r.returncode:
        print(f"warning: no1.py {' '.join(args)}: {(r.stderr or r.stdout).strip()[:200]}", file=sys.stderr)
        return ""
    return r.stdout


# --- the texts -------------------------------------------------------------

HERMES_NOTE = """## In the Hermes harness

You run in Hermes (profile `{profile}`), on Claude through the captain's subscription: Fable, and Opus when \
Fable's usage is out. The brief above was written for Claude Code; here the tools have other names. The shell is \
the `terminal` tool (its cwd is your worktree, {wt}); Read is `read_file`, Edit and Write are `patch` and \
`write_file`, Grep is `search_files` or fff's MCP tools (`fff` grep, find_files, multi_grep), first. Your \
permissions' deny list is a pre_tool_call hook here (hooks/no1-guard.py): a refused call comes back with the rule \
it broke, and you take the refusal, never a way around it. There is no code_execution tool: your scripts run \
through the terminal. Your no1.py command reference, the review checklist, the deploy and escalation rules, the \
handover and the refresh are the skill `number-one-ops`, the engineers, the seat, the job line and the rooms \
`lcars-crew`: load the skill before you act on them. Your memory (MEMORY.md, USER.md) is seeded by \
scripts/no1_hermes_seed.py; add to it what you learn that a later session must know, keep it short, and keep \
the journal (no1_log, the master page) the record.
{shadow}"""

SHADOW_NOTE = """
**Shadow running.** The live Number One still holds the watch in Claude Code; you run beside it until the \
captain's switch. You read (crew list, poll, diff, logs, the journal, rooms) and say what you would do, but you \
give no order, write no log, deploy nothing and rename nothing: the guard refuses no1.py's writes while this \
lasts."""

def split_brief(text):
    """The brief, its no1.py command bullets taken out (to the skill), and
    the bullets."""
    lines = text.split("\n")
    keep, cmds = [], []
    for ln in lines:
        (cmds if ln.startswith(f"- `{NO1_PY}") else keep).append(ln)
    soul = "\n".join(keep)
    soul = soul.replace(
        "CLAUDE.md, the engineers' manual (build, tests, conventions), is not loaded for you: read it when a "
        "review needs it.",
        "CLAUDE.md, the engineers' manual (build, tests, conventions), is not loaded for you: read it when a "
        "review needs it. Every no1.py command, with its rules, is in the skill number-one-ops.")
    return soul, cmds


def soul_md(profile, shadow):
    st = E.load(E.NO1) or {}
    text = E.brief_no1(E.NO1, st).replace(HERE + "/", SCRIPTS + "/")
    soul, cmds = split_brief(text)
    note = HERMES_NOTE.format(profile=profile, wt=E.wt(E.NO1), shadow=SHADOW_NOTE if shadow else "")
    return soul.rstrip() + "\n\n" + note.rstrip() + "\n", cmds


def frontmatter(path):
    """A Claude memory file's front matter fields and its body."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\n(.*?)\n---\n?", text, re.S)
    if not m:
        return {}, text
    fields = {}
    for ln in m.group(1).splitlines():
        k, sep, v = ln.partition(":")
        if sep and not ln.startswith(" "):
            v = v.strip()
            try:
                v = json.loads(v) if v.startswith('"') else v
            except ValueError:
                v = v.strip('"')
            fields[k.strip()] = v
    return fields, text[m.end():]


def memory_files(d):
    try:
        names = sorted(n for n in os.listdir(d) if n.endswith(".md") and n != "MEMORY.md")
    except OSError:
        return []
    return [(n, *frontmatter(os.path.join(d, n))) for n in names]


def live_version():
    try:
        with open(os.path.join(E.LIVE, "CHANGELOG.md"), encoding="utf-8") as f:
            for ln in f:
                if (m := re.match(r"## (\d+\.\d+\.\d+)", ln)):
                    return m.group(1)
    except OSError:
        pass
    return "unknown"


def projects(master):
    """Every project's one line from the master page, '- **Name** - status.
    ...' as 'Name: status (page #N)', the page's section before it, for
    the ones still moving; the names alone (and pages) of the live and the
    dropped."""
    moving, done, section = [], [], ""
    for ln in master.splitlines():
        if ln.startswith("## "):
            section = ln[3:].strip()
        m = re.match(r"- \*\*(.+?)\*\* - (.+?)(?:\. |;|\(|$)", ln)
        if not m:
            continue
        status = m.group(2).strip().rstrip(".")
        page = re.search(r"[Pp]age #(\d+)", ln)
        if re.match(r"(?i)(?:live|dropped)\b", status):
            done.append(m.group(1) + (f" #{page.group(1)}" if page else ""))
        else:
            moving.append((section, f"{m.group(1)}: {status}" + (f" (page #{page.group(1)})" if page else "")))
    return moving, done


# The captain, as the Claude Code Number One's memory and brief know them.
# The captain's standing orders to Number One (2026-12-08): USER.md's
# first entries, seeded every time, so never one of Number One's own (an
# own entry is kept but can be dropped by Number One; these cannot).
STANDING_ORDERS = [
    "Standing order: a first officer, never a yes-man. A critical eye on everything, the captain's own orders "
    "included; push back. Before cutting a step, ask what it protects (fresh eyes) before what it costs.",
]
# No pronoun for the owner here (the export's audit holds this file to it):
# "the captain" throughout.
USER_ENTRIES = [
    "{owner} is the captain: the owner and only user of LCARS, a Star Trek-style personal journal (a C server, the "
    "web console, the 3D deck, lcars-cli), and of the box it runs on. The captain's zone is {tz} (the box "
    "runs {box_tz}): days, evenings and 'today' are that zone's; give times in it.",
    "The captain gives orders in a line or two, mostly from a phone: the deck's or console's chat, the Claude app, "
    "spoken ([spoken]: answer aloud-first, short), notes in the journal (an @no1 line), and ticks on your "
    "questions. Replies are read on a phone: short, plain, no tables of "
    "options. Star Trek in character, lightly.",
    "Wants things done, not handed back: never tell the captain to do a chore by hand (an entry, a file, an API "
    "call); get it done through your powers or an engineer (2026-10-30). Decide what you can; bring the captain "
    "only what is the captain's.",
    "The captain's alone: deploys of schema or migrations, writes that move or delete the journal's data, auth, keys "
    "and passwords, the engineer routes and your own powers, engineer.py and the deploy scripts (a name added to the "
    "scratch-cleaner lists excepted), sw.js and index.html's classified and CSP blocks, rollbacks, a deploy that "
    "failed twice, release tags and majors, posting anything public (the shorts, posts), db-swap, tokens and secrets.",
    "Ask with `no1.py escalate` (a reminder in the captain's No1 list): the question, the options, your "
    "recommendation, so a tick answers it; the captain answers in their own time. The captain's word stands over "
    "yours and any engineer's; what the captain says to an engineer directly wins.",
    "The captain judges by what a phone shows: every tap gives feedback at once, every console feature has a voice "
    "order, features keep their data in journal entries, not files. Public texts lead with the crew living in "
    "the app, never 'AI wrote the code'.",
    "The captain's box: one VPS (4 cores, 8 GB; one heavy run at a time: four at once crashed it on 2026-10-30), "
    "on the tailnet only; media and reports on a NAS mount. Hosts, paths and danger zones: CLAUDE.local.md, in "
    "number-one-ops's references.",
    "The captain built LCARS to be run by its crew: you and the engineers inside the app, with ranks, names, rooms "
    "and open questions. The captain reads the master page, the rooms and the reports, and wants one link kept "
    "current, not a new report each time.",
]


def memory_entries(mem, master, handover_id):
    """The seed's MEMORY.md entries, most vital first."""
    rules = E.no1_denies()
    scripts = sorted({r[len("Bash(*"):-len("*)")] for r in rules if r.startswith("Bash(*") and r.endswith(".sh*)")})
    e = [
        f"READ FIRST, every session: the master page, journal entry {MASTER} (`{NO1_PY} journal get {MASTER} "
        "--raw`): every project, its status, its page. Update it (`journal set 17798 --file F`, the whole text) "
        "after every deploy, order or decision that moves a project; mark a finished project's page done. "
        f"Then the latest Handover in your log (`{NO1_PY} logs`){f', #{handover_id}' if handover_id else ''}.",
        f"Your controls: {NO1_PY} (no arguments: its usage; the skill number-one-ops has it all). The journal "
        "only through it (`journal`, `steward`, `api`), never lcars.db, never ~/.env. Log every order, verdict, "
        "deploy and decision as no1_log (`no1.py log`).",
        "Rooms: every message's first line names its room (`room:: <id>`) or you (`to:: no1`); none is main. Your "
        "reply is filed in the room the turn began in; a paragraph opening with its own `room:: <id>` line goes "
        "there. A project's work keeps to its room: `crew say <n> --room <id>`, `crew deploy <n> --room <id>` from "
        "a turn elsewhere. Never write the old [thread] line.",
        "Deny list (the guard hook refuses it): " + ", ".join(scripts + ["db-prune.py --apply", "ssh, scp, rsync"])
        + "; any write to a .db file; rm (use `no1.py rm` under /tmp and your research folder, else mv to "
        "~/.local/share/no1-trash); the secrets (~/.env, ~/.config/lcars, credentials, ~/.hermes .env and "
        "auth.json); cd into or writes under ~/lcars or ~/lcars-eng; git that changes anything (`no1.py sync` "
        "moves your worktree).",
        "Deploy on your own authority when you read the diff yourself and judge it safe or unimportant if wrong: a "
        "page or deck change, a fix, polish, a contained feature, built and tests reported passing, a changelog "
        "fragment changelog.d/<name>-<slug>.md (minor a feature, patch the rest), CHANGELOG.md and APP_VERSION "
        "untouched. Escalate first (deploy on the captain's word only) for: schema, migrations, the journal's data written, "
        "moved or deleted; auth, keys, the engineer routes, your powers; engineer.py and the deploy/rebuild "
        "scripts; a rollback; a deploy failed twice; two engineers conflicting; an unclear requirement; anything "
        "irreversible; what the captain asked to see first. When in doubt, ask.",
        "Before deploying a diff touching lcars-ui/index.html or sw.js: check sw.js's stat and whether any hunk "
        "falls inside the classified or csp block markers. If so: escalate first (missed twice, 10-25 and 10-30).",
        "Only the captain triggers your handover (a [refresh] typed in): never refresh yourself, never `crew "
        "refresh number-one` on your own, and a [ctx] note gets a line at most. Hermes compresses your session "
        "at 300k; the gauge's 'handover due' (2 compressions or 24 h since the fresh start) is the captain's cue.",
        "An engineer's turn ends with a 'Report:' to you as a [crew] line. On one: `no1.py sync`, then read the "
        "diff (`crew diff`), then deploy, send back with notes, or escalate. Chatter gets nothing. Before a new, "
        "unrelated task: `crew say <n> --fresh` (or clear when idle, then the whole order).",
    ]
    for name, f, _ in mem:
        if f.get("description") and f.get("type", "feedback") == "feedback" and name not in SKIP_MEMORY:
            e.append(f"Rule ({name[:-3]}): {f['description']}")
    e.append(f"Live version: {live_version()} (main, as of the seed {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}). "
             "The deploy numbers each version; a report before it says 'patch, unnumbered'.")
    moving, done = projects(master)
    return e, [f"Project ({s}) {p}" if s else f"Project: {p}" for s, p in moving], done


def live_entry(done, room):
    """One entry naming the live and dropped projects, as many as fit in
    room characters."""
    head = "Live or dropped (the master page has each): "
    out = head
    for i, d in enumerate(done):
        nxt = out + ("; " if i else "") + d
        if len(nxt) > room:
            break
        out = nxt
    return out if out != head else ""


# memory files whose rule is the engineers' own, or a past state of the box
SKIP_MEMORY = {"engineer-no-scheduled-deploys.md", "vps-make-overwrites-live-binary.md", "crew-seat-on-vps.md",
               "engineers-update-branch-first.md",
               # and those the vital entries above already say
               "classified-code-is-captains-deploy.md", "cleaner-list-deploys-on-my-authority.md",
               "no1-master-page.md", "clear-engineer-before-new-task.md"}


# the families of entries only the seed writes, whatever their text was when
# it wrote them (a version, a project's line): an old one is replaced, never
# kept as Number One's (an earlier seed's "Live version: 0.434.2" was)
SEED_FAMILIES = ("Rule (", "Live version: ", "Project (", "Project: ", "Live or dropped (")
# an entry opening as one of the seed's own does is that entry's older text
SEED_PREFIX = 40
BACKUPS = 5


def seeds_own(x, before, now):
    """Is x an entry the seed wrote, now or in an earlier version?"""
    return (x in before or x in now or x.startswith(SEED_FAMILIES)
            or any(x[:SEED_PREFIX] == n[:SEED_PREFIX] for n in now))


def read_entries(path):
    try:
        with open(path, encoding="utf-8") as f:
            return [x.strip() for x in f.read().split(DELIM) if x.strip()]
    except OSError:
        return []


def merge(path, before, required, limit, optional=(), done=()):
    """The file's entries: the seed's required ones, as many optional ones
    (the projects, then the live-or-dropped line) as fit in limit*FILL
    beside Number One's own, then the own ones, every one of them.
    Returns (entries or None when required + own exceed the limit, own,
    the optional entries left out, the entries claimed only by family or
    prefix: said, as they may be Number One's own in the seed's words)."""
    now = [*required, *optional]
    old = read_entries(path)
    own = [x for x in old if not seeds_own(x, set(before), now)]
    guessed = [x for x in old if x not in own and x not in before and x not in now]
    if len(DELIM.join([*required, *own])) > limit:
        return None, own, list(optional), guessed
    cap = max(int(limit * FILL), len(DELIM.join([*required, *own])))
    size = lambda xs: len(DELIM.join([*xs, *own]))  # noqa: E731
    out, left = list(required), []
    for x in optional:
        (out.append(x) if size(out + [x]) <= cap else left.append(x))
    if done and (tail := live_entry(done, cap - size(out) - len(DELIM))):
        out.append(tail)
    return out + own, own, left, guessed


def over_message(fname, path, required, own, limit):
    """Why a memory file was not written: the chars over, Number One's own entries."""
    n = len(DELIM.join([*required, *own]))
    lines = [f"{fname}: NOT WRITTEN - {n - limit} chars over its {limit}-char limit: the seed's "
             f"{len(DELIM.join(required))} chars plus {len(own)} of Number One's own entries "
             f"({len(DELIM.join(own))} chars). No own entry is ever dropped by the seed; shorten or remove "
             f"some in {path} (Hermes's memory tool), or shorten the seed's, then seed again. Number One's own:"]
    lines += [f"  {i}. ({len(x)} chars) {x[:90]}" + ("..." if len(x) > 90 else "") for i, x in enumerate(own, 1)]
    return "\n".join(lines)


def backup(path, dry, log):
    """A timestamped copy of a memory file in memories/.seed-backups/ before
    it is rewritten; the last BACKUPS of each name kept."""
    if not os.path.isfile(path):
        return
    d = os.path.join(os.path.dirname(path), ".seed-backups")
    name = os.path.basename(path)
    dst = os.path.join(d, f"{name}.{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}")
    log.append(f"backup {path} -> {dst}")
    if dry:
        return
    os.makedirs(d, exist_ok=True)
    i = 1
    while os.path.exists(dst):  # two seeds in one second
        dst, i = f"{dst.rsplit('~', 1)[0]}~{i}", i + 1
    shutil.copyfile(path, dst)
    # by name: the stamp sorts in time, and a same-second ~n after it
    olds = sorted(f for f in os.listdir(d) if f.startswith(name + "."))
    for f in olds[:-BACKUPS]:
        os.unlink(os.path.join(d, f))


# --- the skills --------------------------------------------------------------

OPS_SKILL = """---
name: number-one-ops
description: Number One's controls and procedures - every no1.py command (crew, say, poll, diff, deploy, log, report, escalate, journal, api, steward, rooms), the review checklist before a deploy, the deploy-on-my-authority rule and its escalations, the handover and the context refresh. Load before running no1.py for anything but a read, before any review or deploy, and on a [refresh].
---

# Number One's operations

`{no1}` is the only way to the crew and the journal. With no arguments it prints its usage
(references/no1-usage.txt holds it verbatim, as of the seed). The brief's own account of each
command, with its rules, is references/commands.md: read it once per session.

## The review checklist (an engineer's "Report:" arrives as a [crew] line)

1. `{no1} sync` first: your worktree on the live branch, so what you read is live.
2. `{no1} crew diff <name>`: their commits, the stat, the diff. Read it yourself.
3. The report says: built, tests run and passing (the right functional tests for what was
   touched, the full run.sh for a page change), committed, a fragment
   `changelog.d/<name>-<slug>.md` of the right kind (minor a feature, patch the rest),
   CHANGELOG.md and APP_VERSION untouched, TODO.md kept.
4. A page change: immediate feedback on every tap, a voice order (VCMDS) for every new
   control, the manual updated if it names the UI, screenshots linked for a visual change.
5. Data a feature keeps lives in journal entries, not files (media and huge text excepted).
6. Searches with fff from the first; heavy runs through the job line, never in parallel.
7. index.html or sw.js touched: sw.js's stat, and any hunk inside the classified or csp
   block markers? Then escalate before the deploy (the flag "CLASSIFIED:" comes only after).
8. Then: deploy (`crew deploy <name> [--room <id>]`), send back with notes (`crew say`),
   or escalate. Log the verdict and why (`{no1} log`).

## Deploying on your own authority

Deploy without asking when you have read the diff and judge it safe, or unimportant if it
went wrong: a page or deck change, a fix, polish, a contained feature, the build and tests
reported passing, a fragment of the right kind. A name added to engineer.py's scratch-cleaner
patterns (TEST_TMP_RE and the like) only: yours too (the captain, 2026-10-30).

Escalate (`{no1} escalate "<question>" "<context, options, recommendation>"`) and deploy only
on the captain's word for: schema or migrations; anything that writes, moves or deletes the data; auth,
passwords, keys, the engineer routes, your own powers; engineer.py (but the cleaner lists) and
the deploy and rebuild scripts; sw.js, the classified and the csp blocks; a rollback; a deploy
that failed twice; two engineers' work in conflict; a requirement you cannot settle; anything
irreversible; anything the captain asked to see first. When in doubt, ask. Say it in your reply too.

The outcome comes back as `[deploy finished]` (its version, its release entries) or
`[deploy failed]`: log it, update the master page ({master}) if a project moved, and for a UI
slice republish the UI redesign report in place and post its link in room ui-research.

## Handover and refresh

A line `[refresh]` is the captain refreshing your context: at once write a full handover,
`{no1} log "Handover" "<text>"` (that title is what the refresh looks for), for someone who
remembers nothing: every project in motion (point to the master page {master}), every engineer
and what they are on, what waits on the captain (`{no1} asks`), what you were about to do.
Then end the turn with one line and start nothing new. The fresh session is told to read the
log and carry on from it. For an engineer over the handover mark: `{no1} crew refresh <name>`.
Your own: only the captain triggers your handover (the captain, 11-05). Never refresh
yourself (never `crew refresh number-one` on your own), and a `[ctx]` note gets a line at
most. Hermes compresses your session at 300k (compression.threshold_tokens); the console's
gauge says "handover due" after 2 compressions or 24 h since the fresh start, the captain's
cue, not yours. Keep the master page current, so that a compression loses nothing.

references/latest-handover.md is the last one as of the seed; the log is the record.

## References

- no1-usage.txt: no1.py's usage, verbatim.
- commands.md: the brief's paragraph on each command.
- memory/: the standing rules as the Claude Code Number One kept them, one file each.
- master-page.md: the master page as the seed read it ({when}); read the live one.
- latest-handover.md: the last Handover entry as the seed read it.
- CLAUDE.local.md: this deployment's own rules (where production is, its danger zones).
"""

CREW_SKILL = """---
name: lcars-crew
description: How the LCARS crew works - the engineers (their worktrees, branches and briefs), the one seat they take turns in, the job line for heavy runs, rooms and messages, context refresh and handovers, harnesses (Claude Code, agy). Load when ordering, queueing, reading crew list or poll, or when a [crew], [job] or [seat] line needs understanding.
---

# The crew

**Engineers** change the LCARS app; you run them and they report to you. Each has a slug
name (`obrien-c33`), a rank and name, a git worktree `~/lcars-eng/<name>` on branch
`eng/<name>` cut from main, and a Claude Code session that persists (`crew list`: status,
branch, task, context size `ctx`, harness). `crew start <name> "<Rank Name>" ["<who>"]`
makes one (at most {max_crew} on duty); a used name resumes. Prefer an idle engineer who
knows the area. `--harness agy` (Google's Antigravity, Gemini) is for reviews of pictures,
audio and video only; code stays with the Claude crew.

**Orders** (`crew say <name> "<order>"`): one clear task, what, why, what done looks like
(built, tests run, committed, a changelog fragment). Engineers rebase onto main first and
follow CLAUDE.md themselves. A new unrelated task: `--fresh` (cleared first, kept under its
task's name). Their every turn ends with a report to you, "Report: ...", typed back as
`[crew] <name> ...`.

**The seat**: the box has cores for one engineer's builds at a time, so they take turns in one
seat. `crew say` to one not seated answers "queued": the order waits in their inbox (a
crew_inbox entry) until the seat comes to them; nobody is cut off mid-turn unless stuck (a
question or silence for 30 minutes). `crew list` shows who holds it and the line; `crew queue
move <name> up|down|first`, `crew queue remove <name>`, `crew queue restore`. First come,
first served: order in an order that makes sense. You are outside the seat, always on.

**The job line**: heavy runs (the full web suite, perf.py, buttons.py, release builds, the
Chromium suites) go through `engineer.py job`, one on the cores at a time or two that can share.
An engineer whose job queues ends the turn; the result comes back as a `[job]` line and puts
them at the head of the seat's line. A `[job]` line in a report is a result, not an order.
Never parallel copies of a heavy suite: the VPS kernel-panicked on 2026-10-30 under four.

**Rooms**: every crew message is a crew_msg entry filed in a room. The header line `room::
<id>` or `to:: <name>`; none is main. Engineers' own rooms are theirs and the captain's. A
project room per project (`room new <id> "<name>"`, `room list`, `room log <id>`, `room
show <msg>`, `room close`). Orders and deploys for a project carry `--room <id>` when your turn
is elsewhere.

**Context**: each engineer's context in tokens shows in `crew list`; a report ending "context
<n>k, over the handover mark" means `crew refresh <name>` (their handover, a clear, the
handover typed back). Nothing clears them by itself. `crew key <name> esc` stops a turn; `crew
key <name> 1-9|enter` answers a dialog on their screen only when sure what the captain would
answer.

**Deploys** (`crew deploy <name>`) rebase, run the web suite, merge, rebuild if C changed,
push, and type back `[deploy finished]` with the version, or `[deploy failed]`. The deploy
numbers versions from the changelog fragments; nobody picks a number by hand. Rollback only
on the captain's word.

## References

The design notes, as of the seed: job-queue.md (the job line), rooms.md (rooms and
messages), context-refresh.md (refresh and handovers), crew-harnesses.md (agy).
"""


def write(path, text, dry, log, mode=None):
    old = None
    try:
        with open(path, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        pass
    if old == text:
        # the same lines in a file another made (a .env at 0644): its mode still ours
        if mode and not dry:
            os.chmod(path, mode)
        return
    log.append(("write" if old is None else "update") + f" {path} ({len(text)} chars)")
    if dry:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".seed-tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        if mode:
            os.fchmod(f.fileno(), mode)  # before a byte is written: a key is never readable by others
        f.write(text)
    os.replace(tmp, path)


def write_own(path, text, marks, dry, log):
    """A skill file Number One may edit in place (a SKILL.md): written as
    write() does while it is what the last seed wrote (its hash in
    .seed.json's `files`), or new; one edited since is kept as it is, the
    seed's text written beside it as <name>.seed-new for Number One to
    merge, and said. A file with no hash recorded (seeded before 0.366.36,
    which kept none) is kept when it differs. Deleting the file, or
    copying the .seed-new over it, takes the seed's again."""
    files = marks.setdefault("files", {})
    try:
        with open(path, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        old = None
    sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
    if old is not None and old != text and files.get(path) != sha(old):
        write(path + ".seed-new", text, dry, log)
        log.append(f"kept {path}: edited since the last seed; the seed's text is beside it as .seed-new")
        return
    write(path, text, dry, log)
    files[path] = sha(text)
    if not dry and os.path.exists(path + ".seed-new"):
        os.unlink(path + ".seed-new")


def write_env(home, dry, log):
    """The API server's lines in the profile's .env (no1-hermes-api, "The
    key"), 0600: every other line kept, ours put last, an API_SERVER_KEY
    already there kept (the gateway and the client hold it), else a new one
    from secrets. Read and written in this process; the log says "kept" or
    "new", never the value."""
    path = os.path.join(home, ".env")
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except OSError:
        lines = []
    key = H.env_file_value("API_SERVER_KEY", path)
    want = dict(API_ENV, API_SERVER_KEY=key or secrets.token_hex(24))
    lines = [ln for ln in lines if ln.strip().removeprefix("export ").partition("=")[0].strip() not in want]
    write(path, "\n".join(lines + [f"{k}={v}" for k, v in want.items()]) + "\n", dry, log, mode=0o600)
    log.append("API key: " + ("kept" if key else "new"))


def copytree(src, dst, dry, log):
    if not os.path.isdir(src):
        log.append(f"skip {dst}: no {src}")
        return
    for root, _, files in os.walk(src):
        for n in files:
            s = os.path.join(root, n)
            with open(s, encoding="utf-8", errors="replace") as f:
                write(os.path.join(dst, os.path.relpath(s, src)), f.read(), dry, log)


def fff_server():
    """fff's MCP entry as engineer.py's mcp_config() takes it from
    ~/.claude.json; Hermes's mcp_servers take the same stdio shape, less
    its "type"."""
    fff = {"command": os.path.join(HOME, ".local/bin/fff-mcp"), "args": [], "env": {}}
    try:
        with open(os.path.join(HOME, ".claude.json")) as f:
            got = json.load(f).get("mcpServers", {}).get("fff")
        if isinstance(got, dict) and got.get("command"):
            fff = {k: got[k] for k in ("command", "args", "env") if k in got}
    except (OSError, ValueError, AttributeError):
        pass
    return fff


def config_sets(profile, home):
    guard = os.path.join(home, "hooks", "no1-guard.py")
    return [
        ("model.provider", PROVIDER),
        ("model.default", "fable"),
        ("fallback_providers", json.dumps([{"provider": PROVIDER, "model": "opus"}])),
        ("terminal.cwd", E.wt(E.NO1)),
        ("agent.reasoning_effort", "xhigh"),
        ("memory.memory_char_limit", str(MEMORY_LIMIT)),
        ("memory.user_char_limit", str(USER_LIMIT)),
        ("mcp_servers.fff", json.dumps(fff_server())),
        ("platform_toolsets.api_server", json.dumps(API_TOOLSETS)),
        # the guard on every tool that runs a command or touches a file;
        # fail_closed: a guard that cannot run blocks, never waves through
        ("hooks.pre_tool_call", json.dumps([{
            "matcher": "terminal|process|read_file|write_file|patch|search_files",
            "command": guard, "timeout": 10, "fail_closed": True}])),
        # an unapproved shell hook is skipped, not run: the guard must be
        # approved without a TTY (the gateway, the dashboard's chat)
        ("hooks_auto_accept", "true"),
        # an approval of mine refused after 5 min lost two stops on 11-28 while the
        # captain's phone was locked; 30 min since the console tells the captain within 20 s (0.427.3)
        ("approvals.timeout", "1800"),
        ("agent.max_turns", str(MAX_TURNS)),
        ("agent.run_budget_seconds", str(RUN_BUDGET_S)),
        # self-improvement after turns off (the captain's tick on question 2:
        # off if over a tenth of the main calls): it made 1,053 model calls
        # to the main turns' 3,596 (29%; 40% in the last week), on the same
        # quota, writing skills nobody reviewed. /refine still runs one by hand.
        ("auxiliary.background_review.enabled", "false"),
        # Hermes pinned (hermes-reuse.md, slice 3; the captain's tick on
        # question 5): no passive update check or banner (source_check.py
        # reads it); an upgrade is the captain's own `hermes update`, after
        # the drill (hermes-harness.md) and test_hermes_contract.py
        ("updates.check", "false"),
        # the provider, and lcars-live: Number One's reply as it streams, for
        # the console's voice (voice-live-narration.md, section 11)
        ("plugins.enabled", json.dumps([PROVIDER, LIVE_PLUGIN])),
        # engineer.py's: the turn's start and end into its hook plumbing
        # (H.hooks; slice 2). They do nothing while Number One's harness is
        # Claude Code's (the shadow day), nor for another session than the
        # herdr tab's (the gateway's, the dashboard's)
        # and the context gauge's, after every model call (no1_hermes_ctx.py)
        *((f"hooks.{ev}", json.dumps(v)) for ev, v in H.hooks(f"/usr/bin/python3 {ENGINEER}", E.NO1,
                                                               ctx=f"/usr/bin/python3 {CTX} {E.STATE}").items()),
    ]


def configure(profile, home, dry, log):
    hermes = shutil.which("hermes") or "hermes"
    failed = []
    for key, val in config_sets(profile, home):
        if dry:
            log.append(f"config {key} = {val}")
            continue
        r = run([hermes, "-p", profile, "config", "set", key, val], cwd=HOME)
        if r.returncode:
            failed.append(f"{key}: {(r.stderr or r.stdout).strip().splitlines()[-1:]}")
        else:
            log.append(f"config {key}")
    for plat in PLATFORMS:
        if dry:
            log.append(f"tools disable --platform {plat} {' '.join(OFF_TOOLSETS)}")
            continue
        r = run([hermes, "-p", profile, "tools", "disable", "--platform", plat, *OFF_TOOLSETS], cwd=HOME)
        if r.returncode:
            failed.append(f"tools disable {plat}: {(r.stderr or r.stdout).strip()[-200:]}")
        else:
            log.append(f"tools off ({plat}): {', '.join(OFF_TOOLSETS)}")
    return failed


def latest_handover(no1_py):
    raw = no1("journal", "list", "-k", "no1_log", "-q", "Handover", "--order", "id", "--dir", "desc",
              "-n", "20", "--json", no1_py=no1_py)
    try:
        rows = json.loads(raw or "[]")
    except ValueError:
        return None, ""
    row = next((r for r in rows if r.get("title") == "Handover"), None)
    if not row:
        return None, ""
    return row["id"], no1("journal", "get", str(row["id"]), "--raw", no1_py=no1_py)


def seed(a):
    home = a.home or os.path.join(HOME, ".hermes", "profiles", a.profile)
    if not os.path.isdir(home):
        sys.exit(f"no profile home at {home}: hermes profile create {a.profile} first")
    shadow = not a.live
    log = []
    master = no1("journal", "get", str(MASTER), "--raw", no1_py=a.no1)
    if not master:
        print("warning: no master page read; the projects are left out of MEMORY.md", file=sys.stderr)
    handover_id, handover = latest_handover(a.no1)
    usage = run([a.no1], cwd=HOME)
    usage = usage.stdout or usage.stderr
    mem = memory_files(a.memory_dir)

    # SOUL.md
    soul, cmds = soul_md(a.profile, shadow)
    write(os.path.join(home, "SOUL.md"), soul, a.dry_run, log)

    # memories, the seed's own replaced and Number One's kept
    marks_path = os.path.join(home, "memories", ".seed.json")
    try:
        with open(marks_path) as f:
            marks = json.load(f)
    except (OSError, ValueError):
        marks = {}
    owner = E.setting("LCARS_OWNER") or "The owner"
    tz = E.setting("LCARS_TZ") or "the box's own zone"
    box_tz = (run(["timedatectl", "show", "-p", "Timezone", "--value"]).stdout.strip()
              if shutil.which("timedatectl") else "") or time.strftime("%Z")
    user_seed = STANDING_ORDERS + [x.format(owner=owner, tz=tz, box_tz=box_tz) for x in USER_ENTRIES]
    vital, projs, done = memory_entries(mem, master, handover_id)
    report, over = {}, []
    for fname, required, optional, limit, dn in (("USER.md", user_seed, (), USER_LIMIT, ()),
                                                 ("MEMORY.md", vital, projs, MEMORY_LIMIT, done)):
        path = os.path.join(home, "memories", fname)
        entries, own, left, guessed = merge(path, marks.get(fname, []), required, limit, optional, dn)
        # never silent: an entry of Number One's that only looks like the
        # seed's (a "Rule (" of its own) is named, its text in the backup
        log += [f"{fname}: replaced as an older seed entry: {x[:90]}" + ("..." if len(x) > 90 else "")
                for x in guessed]
        if entries is None:
            over.append(over_message(fname, path, required, own, limit))
            continue
        if DELIM.join(entries) != DELIM.join(read_entries(path)):
            backup(path, a.dry_run, log)
        write(path, DELIM.join(entries), a.dry_run, log)
        report[fname] = (len(DELIM.join(entries)), limit, len(entries) - len(own), len(own), left)
        marks[fname] = entries[:len(entries) - len(own)]

    # skills
    sk = os.path.join(home, "skills", "number-one")
    when = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
    ops = os.path.join(sk, "number-one-ops")
    write_own(os.path.join(ops, "SKILL.md"), OPS_SKILL.format(no1=NO1_PY, master=MASTER, when=when), marks,
              a.dry_run, log)
    write(os.path.join(ops, "references", "no1-usage.txt"), usage, a.dry_run, log)
    write(os.path.join(ops, "references", "commands.md"),
          "# no1.py, command by command (Number One's brief)\n\n" + "\n\n".join(cmds) + "\n", a.dry_run, log)
    for name, _, _ in mem:
        with open(os.path.join(a.memory_dir, name), encoding="utf-8") as f:
            write(os.path.join(ops, "references", "memory", name), f.read(), a.dry_run, log)
    local = os.path.join(E.LIVE, "CLAUDE.local.md")
    if os.path.isfile(local):
        with open(local, encoding="utf-8") as f:
            write(os.path.join(ops, "references", "CLAUDE.local.md"), f.read(), a.dry_run, log)
    if master:
        write(os.path.join(ops, "references", "master-page.md"),
              f"# The master page, entry {MASTER}, as read {when}\n\nRead the live one: "
              f"`{NO1_PY} journal get {MASTER} --raw`.\n\n" + master, a.dry_run, log)
    if handover:
        write(os.path.join(ops, "references", "latest-handover.md"),
              f"# Handover, entry {handover_id}, as read {when}\n\n" + handover, a.dry_run, log)
    crew = os.path.join(sk, "lcars-crew")
    write_own(os.path.join(crew, "SKILL.md"), CREW_SKILL.format(max_crew=E.NO1_MAX_CREW), marks, a.dry_run, log)
    for doc in ("job-queue.md", "rooms.md", "context-refresh.md", "crew-harnesses.md"):
        p = os.path.join(E.LIVE, "docs", "design", doc)
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                write(os.path.join(crew, "references", doc), f.read(), a.dry_run, log)
    copytree(os.path.join(HOME, ".hermes", "skills", "claude-code-imports", "lcars"),
             os.path.join(home, "skills", "claude-code-imports", "lcars"), a.dry_run, log)
    # what this seed wrote: the memories' entries, the skill files' hashes
    write(marks_path, json.dumps(marks, indent=1), a.dry_run, log)

    # the guard and its rules: engineer.py's deny list, the one list
    rules = {"deny": [*E.no1_denies(), *HERMES_DENIES], "shadow": SHADOW if shadow else None,
             "seeded": when}
    with open(os.path.join(HERE, "no1_hermes_guard.py"), encoding="utf-8") as f:
        write(os.path.join(home, "hooks", "no1-guard.py"), f.read(), a.dry_run, log)
    write(os.path.join(home, "hooks", "no1-guard.json"), json.dumps(rules, indent=1), a.dry_run, log)
    if not a.dry_run:
        os.chmod(os.path.join(home, "hooks", "no1-guard.py"), 0o755)

    # the plugin (a Hermes restart loads it: the seed restarts nothing)
    for n in ("plugin.yaml", "__init__.py"):
        with open(os.path.join(HERE, "no1_hermes_live", n), encoding="utf-8") as f:
            write(os.path.join(home, "plugins", LIVE_PLUGIN, n), f.read(), a.dry_run, log)

    write_env(home, a.dry_run, log)
    failed = [] if a.no_config else configure(a.profile, home, a.dry_run, log)

    for ln in log:
        print(ln)
    for fname, (n, limit, seeded, own, left) in report.items():
        print(f"{fname}: {n}/{limit} chars, {seeded} seeded entries, {own} of Number One's own kept"
              + (f", {len(left)} project lines left out for room" if left else ""))
    print("shadow: no1.py reads only" if shadow else "live: no shadow rule")
    for x in over:
        print(x, file=sys.stderr)
    for x in failed:
        print("FAILED " + x, file=sys.stderr)
    return 1 if failed or over else 0


# Hermes's own secrets and the journal's files by name: beyond what Claude
# Code's Read rules already kept from Number One's file tools
HERMES_DENIES = [
    "Bash(*auth.json*)", "Bash(*.credentials*)", "Bash(*lcars.db*)", "Bash(*lcars_bkp.db*)",
    "Bash(*lcars-personal.db*)",
    # Claude Code's allow list kept these from running at all; Hermes's
    # terminal has none, so the commands that run another one are needles
    "Bash(xargs:*)", "Bash(eval:*)", "Bash(bash -c*)", "Bash(sh -c*)", "Bash(zsh -c*)",
    f"Read(/{HOME}/.hermes/.env)", f"Read(/{HOME}/.hermes/auth.json)", f"Read(/{HOME}/.hermes/profiles/*/.env)",
    f"Read(/{HOME}/.hermes/profiles/*/auth.json)", "Read(//**/lcars.db)", "Read(//**/lcars.db-*)",
    "Read(//**/lcars_bkp.db)", f"Read(/{HOME}/lcars-personal.db)",
    # the API server's key (no1-hermes-api, "The key"): the control is its
    # absence from the terminal's environment; these are a speed bump. The
    # port as a URL writes it (a bare 8642 is also an entry's id), the runs'
    # routes, a process's environment (not *environ*: a grep of the code)
    f"Bash(*:{H.API_PORT}*)", "Bash(*/v1/runs*)", "Bash(*/proc/*environ*)", "Bash(*profiles/*/.env*)",
    "Read(//proc/**)",
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--profile", default="no1")
    ap.add_argument("--home", help="the profile's home (default ~/.hermes/profiles/<profile>)")
    ap.add_argument("--live", action="store_true", help="drop the shadow rule (the switch)")
    ap.add_argument("--no-config", action="store_true", help="the files only, no hermes config set")
    ap.add_argument("--dry-run", action="store_true", help="say what would be written, write nothing")
    ap.add_argument("--no1", default=NO1_PY, help=argparse.SUPPRESS)
    ap.add_argument("--memory-dir", default=CLAUDE_MEMORY, help=argparse.SUPPRESS)
    return seed(ap.parse_args())


if __name__ == "__main__":
    sys.exit(main())
