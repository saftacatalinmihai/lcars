#!/usr/bin/env python3
"""The seat: one crew Claude Code at a time on this box.

The VPS has 4 cores and 8GB (since 2026-10-14; it had one and 2GB) for the
server, the embedder, the chat and the crew. Memory would now hold several
Claude Codes (200-400MB each), but an engineer's test runs fill the cores:
the full web suite takes all four, and two engineers testing at once would
each run at half speed (docs/ops/engineer-time.md; two seats want 8 cores).
So production's crew take turns in one seat: the deck's engineers (interactive sessions, engineer.py)
and the scheduled roles (`claude -p`, crew.py) alike. Number One is the
exception, always on outside it, so the captain can always reach him.

How the seat moves:

- Whoever is seated works until their turn ends. A message for someone not
  seated waits in their inbox (a crew_inbox entry) and puts them in the
  queue; they are started (resuming their conversation) when the seat comes
  to them, and handed their messages.
- A turn that ends with others queued hands the seat on: the one seated is
  stopped (their conversation, worktree and branch stay) and the next in line
  is started. With nobody queued they keep it, idle, until reap stops them,
  so the loop goes on with the same crew while no one else has work.
- `engineer.py yield <name> [<to>]`: done; the seat passes when this turn
  ends, to <to> (who gets the message on stdin) or whoever is next.
- A turn that ends without a yield leaves them waiting on an answer (a
  question, a report), but one that only answered the ship's note (a
  deploy's outcome, a rollback) is done: nobody asked them anything.
- Nobody is cut off mid-turn for someone else's work: a turn runs to its
  end, however long, and the seat passes then. The captain's message puts
  its engineer first in line, and Number One's queue like anyone's.
- Except on the captain's explicit order: `engineer.py seat-relieve
  [<name>]` (or "preempt": "<name>" set in the entry's JSON block) has the
  one seated interrupted (Esc) and stopped, and back in the queue with a
  note to carry on; <name>, or whoever is first, takes the seat.
- And a holder that is stuck, with others waiting: at a question on screen
  for SLICE (30 minutes), or "working" with no word in its transcript for
  SLICE (a hung tool, a dead process herdr still shows), is relieved the
  same way. One that is working never is. One that is gone ("off") frees
  the seat at once.
- A scheduled role waits its turn in the queue as `crew:<role>` and is never
  cut short: its own timeout bounds it.
- The captain (the console's Queue view) and Number One (`no1.py crew
  queue`) may reorder the line (`move`) and take one out of it (`remove`:
  their undelivered messages cancelled, kept for `restore`, the undo).
  Checked against the line as the editor read it (`Changed`: a 409), and
  only the line: never the one seated, never a turn.
- A pair hold (docs/design/code-pairing.md 2.5): the captain working with
  an engineer in the Code view. Each Ask, Change, Suggest or Approve renews
  it (`pair_renew`, 10 minutes on, an hour from the first at most), and while
  it holds a turn's end, a yield's too, does not hand the seat on: the
  conversation is not broken up by the line. Only an idle holder's seat is
  held. A question left on screen, a stuck holder and the captain's own
  seat-relieve all go as ever, and Queue can end it (`pair_end`). A hold
  run out with others waiting cannot be renewed until the seat has passed,
  so the line is served after an hour whatever is asked.
- Beside the seat, the job line (docs/design/job-queue.md): a heavy job
  submitted by the one seated runs outside any session, one at a time; the
  submitter yields, and its result queues them at the head of the line.

The state is the journal's, not a file's: one entry of kind crew_seat whose
text says who is seated, who is queued and who waits on an answer, over a
JSON block that is the state itself. The captain can read it, and edit the
block (reorder the queue, drop someone); the next move reads it back. A block
that does not parse stops the seat (and says so) rather than being guessed
at. Messages are crew_inbox entries, ticked done when delivered, so a message
can be read, edited or cancelled before it lands. Both kinds are the crew
login's (lcars_logins.h), the same login the scheduled roles post with.

What stays a file, on purpose: the locks. The entries API has no
compare-and-swap, so two hooks firing together would both read "the seat is
free"; every read-modify-write of the entry happens under seat.lock here, and
one mover at a time under seat.run. And the journal is not reachable while
lcars.service restarts (a deploy): a move that meets that fails quietly and
the next one (every five minutes, reap) does it.

This module is the state and the decisions (`step` is pure); engineer.py
gathers the facts and carries the moves out.
"""

import contextlib
import copy
import datetime as dt
import fcntl
import json
import os
import re
import sys
import time
import urllib.parse

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crew_tool as T  # noqa: E402 - the crew login and its HTTP
import rooms as R  # noqa: E402 - the crew messages' header and rows (rooms.md)

SEAT_KIND = "crew_seat"
INBOX_KIND = "crew_inbox"
SLICE = int(os.environ.get("LCARS_SEAT_SLICE_MIN") or 30) * 60
PAIR_TURN = 10 * 60  # a pair hold: this long from each Ask or Change
PAIR_CAP = 60 * 60  # and this long from the first, at most
LOG_MAX = 20
CREW_PREFIX = "crew:"
# who queues the ship's notes (a deploy finished or failed, a rollback): the
# `by` of their place in line, and the holder's `turn` while answering one
SHIP = "report"


class Down(Exception):
    """The journal did not answer (a restart, a deploy): try again later."""


class Broken(Exception):
    """The seat entry's JSON block does not parse: the captain's to fix."""


class Changed(Exception):
    """The queue is not what the caller saw (a handoff, a new order, another
    edit came first): nothing was changed; read it again."""


# the removals kept for an undo (restore), newest last
REMOVED_MAX = 10


def empty():
    return {"holder": None, "queue": [], "waiting": {}, "preempt": None, "note": "", "log": [], "removed": [],
            "pair": None, "jobs": jobs_empty()}


def is_crew(name):
    return name.startswith(CREW_PREFIX)


# ---- the decisions --------------------------------------------------------------

def log(s, now, text):
    s["log"] = (s.get("log") or [])[-(LOG_MAX - 1):] + [[int(now), text]]


def want(s, name, by, now, pid=None):
    """`name` has work: queue them, unless they hold the seat. The captain's
    word (and a handover) goes to the front; it does not cut the turn of
    the one seated (relieve does, on the captain's order)."""
    s["waiting"].pop(name, None)
    h = s.get("holder")
    if h and h["name"] == name:
        if pid:
            h["pid"] = pid
        # what this turn is for: a person's order outranks the ship's note,
        # whichever came first, so a turn is the ship's only when nothing
        # else was asked of it
        if by != SHIP or not h.get("turn"):
            h["turn"] = by
        return
    q = [e for e in s["queue"] if e["name"] != name]
    e = {"name": name, "t": int(now), "by": by}
    if pid:
        e["pid"] = pid
    if by in ("captain", "handover"):
        q.insert(0, e)
    else:
        # someone already queued keeps their place
        old = next((x for x in s["queue"] if x["name"] == name), None)
        if old:
            return
        q.append(e)
    s["queue"] = q
    log(s, now, f"{name} queued ({by})")


def relieve(s, name, now):
    """The captain's explicit order: cut the turn of the one seated now and
    seat `name` (queued first), or whoever is first in line. False when
    there is nobody to seat."""
    if name:
        want(s, name, "captain", now)
        h = s.get("holder")
        if h and h["name"] == name:
            return False
    if not s["queue"]:
        return False
    s["preempt"] = name or s["queue"][0]["name"]
    log(s, now, f"the captain relieves the seat for {s['preempt']}")
    return True


def drop(s, name, now, why="left the queue"):
    n = len(s["queue"])
    s["queue"] = [e for e in s["queue"] if e["name"] != name]
    if s.get("preempt") == name:
        s["preempt"] = None
    if len(s["queue"]) != n:
        log(s, now, f"{name} {why}")


# The captain's edits of the line, from the Queue view or Number One's
# `crew queue`: the same as editing the block by hand, but checked against
# the line the editor saw. `expect` is that line (names, in order), or None
# not to check: a seat moved on, or another order queued someone, between
# the reading and the press, and the press would land on a line nobody saw.
# Only the queue is touched: the one seated, and their turn, never are.

def _at(s, name, expect):
    if expect is not None and [e["name"] for e in s["queue"]] != list(expect):
        raise Changed("the queue changed since it was read")
    i = next((i for i, e in enumerate(s["queue"]) if e["name"] == name), None)
    if i is None:
        raise Changed(f"{name} is not in the queue (seated, or gone)")
    return i


def move(s, name, to, now, expect=None):
    """`name` one place up or down the line, or to its front. False when
    they are already there."""
    i = _at(s, name, expect)
    j = {"up": i - 1, "down": i + 1, "first": 0}[to]
    j = max(0, min(j, len(s["queue"]) - 1))
    if j == i:
        return False
    s["queue"].insert(j, s["queue"].pop(i))
    log(s, now, f"{name} moved {to} the queue, to #{j + 1}")
    return True


def remove(s, name, now, orders, expect=None):
    """`name` out of the line, and a record of it for restore: where they
    were, their entry, and `orders` - the inbox rows ({id, title}) the
    caller cancels, which a restore makes live again."""
    i = _at(s, name, expect)
    e = s["queue"].pop(i)
    if s.get("preempt") == name:
        s["preempt"] = None
    rec = {"name": name, "at": i, "entry": e, "orders": list(orders), "t": int(now)}
    s["removed"] = (s.get("removed") or [])[-(REMOVED_MAX - 1):] + [rec]
    log(s, now, f"{name} taken out of the queue" + (f", {len(orders)} order{'s' * (len(orders) != 1)} cancelled"
                                                    if orders else ""))
    return rec


def restore(s, name, now):
    """Undo the latest removal (of `name`, or anyone's): back where they
    were in the line - unless an order queued them again meanwhile, which
    moves them there, or they hold the seat. The record, for the caller to
    make its orders live again."""
    rs = s.get("removed") or []
    k = next((k for k in range(len(rs) - 1, -1, -1) if not name or rs[k]["name"] == name), None)
    if k is None:
        raise Changed(f"no removal of {name} to undo" if name else "no removal to undo")
    rec = rs.pop(k)
    n = rec["name"]
    if (s.get("holder") or {}).get("name") != n:
        old = next((e for e in s["queue"] if e["name"] == n), None)
        s["queue"] = [e for e in s["queue"] if e["name"] != n]
        s["queue"].insert(min(rec["at"], len(s["queue"])), old or rec["entry"])
    log(s, now, f"{n} put back in the queue")
    return rec


def turn_ended(s, name, now):
    """The one seated finished a turn. Unless they yielded, they are waiting
    on an answer (a question, a report) - which is what the entry shows.
    Except after a turn that only answered the ship's note (a deploy
    finished or failed, a rollback: `turn` is SHIP): nobody asked them a
    thing, and the line they type is their report, so the turn is over as
    if they had yielded - the next move stands them down and the seat is
    free. A turn after a person's order keeps the rule: ended without a
    yield is how Number One sees a question."""
    h = s.get("holder")
    if not h or h["name"] != name:
        return
    h["idle"] = int(now)
    job_release(s, name)
    turn = h.pop("turn", None)
    if h.get("yielded") and pair_on(s, now):
        # the hold keeps them: the yield is spent, or the next turn, a
        # follow-up to the report, would end as done whatever it ended on
        h.pop("yielded")
        return
    if h.get("yielded"):
        return
    if turn == SHIP:
        h["yielded"] = int(now)
        s["waiting"].pop(name, None)
        log(s, now, f"{name} is done, a ship's note answered")
        return
    s["waiting"][name] = int(now)


def yielded(s, name, to, now):
    h = s.get("holder")
    if h and h["name"] == name:
        h["yielded"] = int(now)
        s["waiting"].pop(name, None)
        log(s, now, f"{name} is done" + (f", handing over to {to}" if to else ""))
    if to and to != name:
        want(s, to, "handover", now)


def pair_on(s, now):
    """The one seated is held: their turn's end does not hand the seat on."""
    p, h = s.get("pair"), s.get("holder")
    return bool(p and h and p.get("start") and p["name"] == h["name"] and now < p["until"])


def pair_renew(s, name, now):
    """The captain's Ask or Change to `name`. Seated: the hold starts, or runs
    on to PAIR_TURN from now within PAIR_CAP of its start. Not seated: it is
    marked, to start when the seat comes to them (no `start`, and `until`
    only so a message taken out of the line leaves no mark for ever).
    Refused, False: another engineer holds the seat by one, or the hold ran
    out with others waiting, whose turn it is. True otherwise."""
    p, h = s.get("pair"), s.get("holder")
    # a hold's mark, live or run out, is the seated one's: another's Ask must
    # not write over the mark that stops a second hour
    if p and p["name"] != name and p.get("start"):
        return False
    if not (h and h["name"] == name):
        s["pair"] = {"name": name, "until": int(now + PAIR_CAP)}
        return True
    if p and p["name"] == name and p.get("start"):
        if now < p["until"]:
            p["until"] = int(min(now + PAIR_TURN, p["start"] + PAIR_CAP))
            return True
        if s["queue"]:
            return False
    s["pair"] = {"name": name, "start": int(now), "until": int(now + PAIR_TURN)}
    log(s, now, f"{name} held for pairing")
    return True


def pair_end(s, name, now):
    """Queue's End hold: the seat is free to pass at the next move."""
    p = s.get("pair")
    if not p or p["name"] != name or (p.get("start") and not pair_on(s, now)):
        return False  # a hold run out is over; its mark stays till the seat passes
    s["pair"] = None
    log(s, now, f"{name}'s pair hold ended by the captain")
    return True


def step(s, facts, now, pinned=()):
    """One move: (the new state, the actions to carry out). `facts` maps a
    name to "working", "blocked", "idle" or "off" for an engineer, "alive" or
    "off" for a scheduled role; a name it lacks is off. "stuck" is an
    engineer herdr calls working whose transcript has said nothing for
    SLICE. Actions:
    ("stop", name) - their turn is over, close them; ("relieve", name, why) -
    interrupt a turn, then close them; ("start", name) - start an engineer
    and hand them their inbox; ("grant", name) - a waiting scheduled role
    may run. `pinned`: the engineers the captain keeps running (engineer.py's
    pin), who work outside the seat: never in the line, never seated, never
    stopped. Pure: the caller does the doing."""
    s = copy.deepcopy(s)
    acts = []
    # a waiting mark is the seated one's only (turn_ended sets it for the
    # holder): one naming anyone else is stale - left by a holder who went
    # off or was stood down before the paths below dropped it - and would
    # show the Queue view a stuck engineer who is not. It decides nothing.
    h = s.get("holder")
    for k in [k for k in s["waiting"] if not (h and h["name"] == k)]:
        s["waiting"].pop(k)
    # scheduled roles that stopped waiting (killed, timed out) leave the queue
    for e in list(s["queue"]):
        if is_crew(e["name"]) and facts.get(e["name"], "off") == "off":
            drop(s, e["name"], now, "gave up waiting")
        elif e["name"] in pinned:
            drop(s, e["name"], now, "left the line: pinned, outside the seat")
    h = s.get("holder")
    if h and h["name"] in pinned:
        # at work or not: they carry on outside it, and nobody waits on them
        log(s, now, f"{h['name']} left the seat: pinned, outside it")
        s["waiting"].pop(h["name"], None)
        s["holder"] = h = None
    if h and facts.get(h["name"]) in ("working", "stuck"):
        # at it again (a message, the captain in the Claude app): not idle,
        # not waiting on anyone
        h.pop("idle", None)
        s["waiting"].pop(h["name"], None)
    # since when the one seated has sat at a question: the clock for
    # calling them stuck, which only a move every few minutes (reap) reads
    if h and facts.get(h["name"]) == "blocked":
        h.setdefault("blocked", int(now))
    elif h:
        h.pop("blocked", None)
    if h and facts.get(h["name"], "off") == "off":
        log(s, now, f"{h['name']} left the seat")
        s["waiting"].pop(h["name"], None)
        s["holder"] = h = None
    if h and h.get("yielded") and not is_crew(h["name"]) and facts.get(h["name"]) == "idle" and not pair_on(s, now):
        acts.append(("stop", h["name"]))
        log(s, now, f"{h['name']} stood down, done")
        s["waiting"].pop(h["name"], None)
        s["holder"] = h = None
    # a hold is the seated one's: gone with them. One run out stays while
    # they sit with others waiting, the mark that it cannot be renewed
    p = s.get("pair")
    if p and p.get("start") and not (h and h["name"] == p["name"]):
        s["pair"] = None
    elif p and now >= p["until"] and not (p.get("start") and s["queue"]):
        s["pair"] = None
    if not s["queue"]:
        return s, acts
    if h:
        f = facts.get(h["name"])
        if is_crew(h["name"]):
            return s, acts  # a scheduled run is never cut; its timeout bounds it
        if f == "idle" and pair_on(s, now) and not s.get("preempt"):
            return s, acts  # pairing: the line waits, as the captain chose
        if f == "idle":
            acts.append(("stop", h["name"]))
            log(s, now, f"{h['name']} stood down for {s['queue'][0]['name']}")
        elif s.get("preempt") or f == "stuck" or (f == "blocked" and now - h["blocked"] >= SLICE):
            why = (f"the captain's order, for {s['preempt']}" if s.get("preempt")
                   else f"no sign of work for {SLICE // 60} minutes" if f == "stuck"
                   else f"at a question for {(now - h['blocked']) // 60:.0f} minutes")
            acts.append(("relieve", h["name"], why))
            log(s, now, f"{h['name']} relieved mid-turn: {why}")
            # back in line, to carry on where they stopped
            s["queue"].append({"name": h["name"], "t": int(now), "by": "relieved"})
        else:
            return s, acts
        s["waiting"].pop(h["name"], None)
        s["holder"] = None
    nxt = s["queue"].pop(0)
    if s.get("preempt") == nxt["name"]:
        s["preempt"] = None
    s["waiting"].pop(nxt["name"], None)
    # a mark waiting for them starts now; a hold of the one who left ends
    p = s.get("pair")
    if p and p["name"] == nxt["name"]:
        s["pair"] = {"name": nxt["name"], "start": int(now), "until": int(now + PAIR_TURN)}
        log(s, now, f"{nxt['name']} held for pairing")
    elif p and p.get("start"):
        s["pair"] = None
    s["holder"] = {"name": nxt["name"], "since": int(now), "by": nxt.get("by", ""), "turn": nxt.get("by", "")}
    if nxt.get("pid"):
        s["holder"]["pid"] = nxt["pid"]
    acts.append(("grant" if is_crew(nxt["name"]) else "start", nxt["name"]))
    log(s, now, f"{nxt['name']} seated ({nxt.get('by', '')})")
    return s, acts


# ---- the job line (docs/design/job-queue.md) -----------------------------------
#
# Beside the seat, a line of heavy jobs (a full run.sh, perf, buttons.py, a
# release build), run outside any session, so the engineer who submits one
# stops while another takes the seat, and the result brings them back. It
# lives in this same block, under the same lock: a job's end and its
# engineer's place in the seat's line are one write.
# A job: {id, name, cmd, label, wt, head, tree, t, timeout, cls} and, as it
# goes, hold (the submitter's turn is not over), started, unit, inline.
#
# More than one may run ("More than one", the job side): up to `limit` (its
# ceiling LCARS_JOBS_MAX, 2), when every one running and the next are
# shared, their core weights fit the box, and the readings say there is
# room. The readings come in as an argument (`r`: avail_mb, cpu_psi,
# mem_psi, swapin_kbs, each None when unknown): nothing here reads /proc.

RECENT_MAX = 5
# who queues a job's result, as the seat's `by` (the inbox's sender too)
JOB = "job"
# those a completion goes in behind, at the front of the line: the captain's
# word, a handover (as good as it), and earlier completions
JOB_AHEAD = ("captain", "handover", JOB)

# A job's class (engineer.py's job_class, from heavy_command's parse): its
# core weight and its memory peak in MB, measured on the VPS on 2026-10-22
# (the design's table). "exclusive" runs alone - it measures time (perf,
# deckshots) or fills the box (the render) - and is the class of anything
# not known, and of a job written before classes (no `cls`). "parallel"
# (run.sh with PERF=0) was 1800 until run.sh's screens stage (0.327.3)
# put two more Chromiums beside keyboard's shards: measured again on
# 2026-10-24 at 2707-2764 MB of PSS across 61 processes, ~35 s in, plus
# ~220 MB written to /tmp (a tmpfs: RAM too), so 3000. With it the reserve
# keeps a second run.sh from ever starting beside one (the box has ~5.4
# GB free at rest, ~2.7 GB with one run.sh going).
JOB_CLASSES = {"exclusive": (4, 3000), "explainer": (4, 3500), "parallel": (2, 3000), "browser": (1, 700),
               "test": (1, 900), "build": (1, 300)}
JOB_CORES = 4
JOB_RESERVE_MB = 1500  # MemAvailable kept beside a second job, less its peak
JOB_CPU_OPEN = 25  # CPU PSI some avg60 (%) under which a second job may start
# closing: any one of these drops the limit by one (never below 1)
JOB_CLOSE = {"avail_mb": 1000, "mem_psi": 5, "swapin_kbs": 2048, "cpu_psi": 40}
JOB_REOPEN = 5 * 60  # good readings for this long before it opens again
JOB_FRESH = 90  # a job started this recently has not shown its memory yet


def job_cls(x):
    c = (x or {}).get("cls")
    return c if c in JOB_CLASSES else "exclusive"


def job_weight(x):
    return JOB_CLASSES[job_cls(x)][0]


def job_peak(x):
    return JOB_CLASSES[job_cls(x)][1]


def job_shared(x):
    return JOB_CLASSES[job_cls(x)][0] < JOB_CORES


def jobs_empty():
    return {"running": [], "queue": [], "recent": [], "note": ""}


def job_busy(s):
    j = s.get("jobs") or jobs_empty()
    return bool(j["running"] or j["queue"])


def job_find(s, name):
    """`name`'s job: (job, "running" | place in the line from 1) or (None, None)."""
    j = s.get("jobs") or jobs_empty()
    for x in j["running"]:
        if x["name"] == name:
            return x, "running"
    for i, x in enumerate(j["queue"]):
        if x["name"] == name:
            return x, i + 1
    return None, None


def job_submit(s, job, now, seatless=False):
    """The seated engineer's job: run inline ("inline") when nobody wants the
    seat and no job runs or waits - yielding would hand the seat to nobody -
    else queued ("queued"), held until their turn ends (nothing edits under
    a job), and the holder yielded as `yield` does, so the seat passes.
    `seatless`: a pinned engineer's, who has no seat to hand on, so who wants
    it does not matter: only the job line decides."""
    j = s["jobs"]
    job = dict(job, t=int(now))
    if (seatless or not s["queue"]) and not job_busy(s):
        j["running"].append(dict(job, inline=True, started=int(now)))
        log(s, now, f"{job['name']} runs {job['label']} inline")
        return "inline"
    j["queue"].append(dict(job, hold=True))
    yielded(s, job["name"], None, now)
    log(s, now, f"{job['name']} queued a job, {job['label']} (#{len(j['queue'])})")
    return "queued"


def job_release(s, name):
    """`name`'s turn is over: their held job may start."""
    for x in (s.get("jobs") or jobs_empty())["queue"]:
        if x["name"] == name:
            x.pop("hold", None)


def _bad(r):
    """Why the readings close the limit, or "" (an unknown reading is no reason)."""
    if r.get("avail_mb") is not None and r["avail_mb"] < JOB_CLOSE["avail_mb"]:
        return f"memory: {r['avail_mb']} MB free"
    if r.get("mem_psi") is not None and r["mem_psi"] > JOB_CLOSE["mem_psi"]:
        return f"memory pressure {r['mem_psi']:g}%"
    if r.get("swapin_kbs") is not None and r["swapin_kbs"] > JOB_CLOSE["swapin_kbs"]:
        return f"swapping in {r['swapin_kbs'] / 1024:.1f} MB/s"
    if r.get("cpu_psi") is not None and r["cpu_psi"] > JOB_CLOSE["cpu_psi"]:
        return f"CPU pressure {r['cpu_psi']:g}%"
    return ""


def job_limit(s, r, now, jobs_max):
    """The jobs' current limit, moved by these readings, kept in the block
    (`jobs.limit`: n, max, why, good_since). It opens at the ceiling. A bad
    reading drops it by one (never below 1) - a job over it runs to its end,
    nothing is killed; it rises by one only after JOB_REOPEN of readings
    that are good (none bad, CPU pressure under JOB_CPU_OPEN), so one
    reading does not make it flap. jobs_max 1: always 1, today's line."""
    j = s["jobs"]
    jobs_max = max(1, int(jobs_max))
    lim = j.get("limit") if isinstance(j.get("limit"), dict) else {}
    n = min(jobs_max, max(1, int(lim.get("n") or jobs_max)))
    good_since = lim.get("good_since")
    why = _bad(r)
    if jobs_max == 1:
        n, good_since, why = 1, None, ""
    elif why:
        if n > 1:
            n -= 1
            log(s, now, f"jobs held at {n}: {why}")
        good_since = None
    elif r.get("cpu_psi") is None or r["cpu_psi"] >= JOB_CPU_OPEN:
        good_since = None
    elif n < jobs_max:
        if good_since is None:
            good_since = int(now)
        elif now - good_since >= JOB_REOPEN:
            n += 1
            good_since = None
            log(s, now, f"jobs opened to {n}")
    held = lim.get("why", "") if n < jobs_max and not why else why
    j["limit"] = {"n": n, "max": jobs_max, "why": held if n < jobs_max else "", "good_since": good_since,
                  "at": int(now)}
    return n


def job_next(s, facts, now, deploying=False, mem_ok=True, r=None):
    """The job to start now, or (None, why not). Nothing while a deploy is
    queued or running (a deploy is the head of this line). The line's head
    is the first job that may start: a held one (its submitter's turn not
    yet over) does not block, and starts once their session is idle or off
    by `facts` - the Stop hook's word lost, reap's move still starts it.
    With nothing running, the head starts if `mem_ok` (today's rule). Beside
    running jobs (up to `jobs.limit`, job_limit's), only the head, only if
    it and every running one are shared, their weights fit JOB_CORES, the
    memory free less its peak (and the peaks of those started too recently
    to show) keeps JOB_RESERVE_MB, and CPU pressure is under JOB_CPU_OPEN.
    An unknown reading keeps it waiting. Pure; job_started records it."""
    j = s["jobs"]
    run = j["running"]
    if not j["queue"]:
        return None, ""
    if deploying:
        return None, "a deploy has the cores first"
    x = next((x for x in j["queue"] if not x.get("hold") or facts.get(x["name"], "off") in ("idle", "off")), None)
    if not x:
        return None, ("waiting for the submitter's turn to end" if not run else
                      f"{', '.join(r_['name'] for r_ in run)}'s job is running")
    if not run:
        return (x, "") if mem_ok else (None, "waiting for memory")
    r = r or {}
    lim = (j.get("limit") or {}).get("n") or 1
    names = ", ".join(r_["name"] for r_ in run) + ("'s job is" if len(run) == 1 else "'s jobs are") + " running"
    if len(run) >= lim:
        why = (j.get("limit") or {}).get("why")
        return None, names + (f" (held at {lim}: {why})" if why else "")
    if not job_shared(x):
        return None, names + f"; {x['name']}'s runs alone"
    alone = next((r_ for r_ in run if not job_shared(r_)), None)
    if alone:
        return None, f"{alone['name']}'s job runs alone"
    if sum(job_weight(r_) for r_ in run) + job_weight(x) > JOB_CORES:
        return None, names + ": no cores to spare"
    avail = r.get("avail_mb")
    fresh = sum(job_peak(r_) for r_ in run if now - (r_.get("started") or r_.get("t") or 0) < JOB_FRESH)
    if avail is None or avail - fresh - job_peak(x) < JOB_RESERVE_MB:
        return None, names + "; waiting for memory"
    if r.get("cpu_psi") is None or r["cpu_psi"] >= JOB_CPU_OPEN:
        return None, names + "; the CPU is busy"
    return x, ""


def job_started(s, jid, now, unit=""):
    j = s["jobs"]
    x = next((x for x in j["queue"] if x["id"] == jid), None)
    if not x:
        return None
    j["queue"].remove(x)
    x.pop("hold", None)
    x = dict(x, started=int(now), **({"unit": unit} if unit else {}))
    j["running"].append(x)
    log(s, now, f"{x['name']}'s job started: {x['label']}" + (f" ({len(j['running'])} running)"
                                                              if len(j["running"]) > 1 else ""))
    return x


def job_adopt(s, job, now):
    """A job whose run is under way or has ended (its files say so) but that
    the block has lost - written over by an older engineer.py or seat.py
    across the deploy that upgraded the line, which read a newer block its
    own way: back in `running`, so that its end is settled and reported as
    any other's. The job, or None if the block has it (or just had it)."""
    j = s["jobs"]
    if any(x["id"] == job["id"] for x in j["running"] + j["queue"] + j["recent"]):
        return None
    x = dict(job, started=int(job.get("started") or now))
    x.pop("hold", None)
    j["running"].append(x)
    log(s, now, f"{x['name']}'s job carried over: {x['label']}")
    return x


def job_back(s, name, now):
    """A job's result for `name`: to the front of the seat's line, behind
    the captain's word, a handover and earlier completions - they are
    mid-task, the context hot. Except behind anyone who has waited SLICE:
    without that cap an engineer submitting a job every turn would never
    let the seat go, and the stuck rule does not catch them (never stuck).
    Nothing when they hold the seat (recalled while it ran)."""
    s["waiting"].pop(name, None)
    h = s.get("holder")
    if h and h["name"] == name:
        return
    q = [e for e in s["queue"] if e["name"] != name]
    i = 0
    while i < len(q) and q[i].get("by") in JOB_AHEAD:
        i += 1
    for k, e in enumerate(q):
        if now - e.get("t", now) >= SLICE:
            i = max(i, k + 1)
    q.insert(i, {"name": name, "t": int(now), "by": JOB})
    s["queue"] = q
    log(s, now, f"{name} queued, #{i + 1} (their job's result)")


def job_done(s, jid, outcome, now, back=True, told=None):
    """The job `jid` ended (or was refused, or cancelled): out of the lines,
    into `recent`, and its engineer back in the seat's line unless `back`
    is false (cancelled: nobody waits on it). `told`, kept on the record
    for the watchdog: how its engineer hears of it - "inbox" (a [job]
    message), "turn" (an inline run's waiter, in their own turn), "no".
    The job, or None if it is not in the block (already done: the caller
    reports nothing twice)."""
    j = s["jobs"]
    x = next((x for x in j["running"] if x["id"] == jid), None)
    if x:
        j["running"].remove(x)
    else:
        x = next((x for x in j["queue"] if x["id"] == jid), None)
        if not x:
            return None
        j["queue"].remove(x)
    rec = {k: x[k] for k in ("id", "name", "label", "t", "started") if k in x}
    rec.update(ended=int(now), outcome=outcome, told=told or ("inbox" if back else "no"))
    j["recent"] = (j["recent"] + [rec])[-RECENT_MAX:]
    log(s, now, f"{x['name']}'s job {outcome}: {x['label']}")
    if back:
        job_back(s, x["name"], now)
    return x


def jobs_normal(j):
    """The job block as read back (the captain may have edited it): its
    fields present and of their type; a job without an id or name dropped.
    `running` was one job or none before 0.298.6: read into the list."""
    out = jobs_empty()
    if not isinstance(j, dict):
        return out
    ok = lambda x: isinstance(x, dict) and all(isinstance(x.get(k), str) and x[k] for k in ("id", "name", "cmd"))
    fix = lambda x: dict(x, label=str(x.get("label") or x["cmd"])[:80], t=int(x.get("t") or time.time()),
                         timeout=int(x.get("timeout") or 0))
    seen = set()
    r = j.get("running")
    for x in r if isinstance(r, list) else [r]:
        if ok(x) and x["id"] not in seen:
            seen.add(x["id"])
            out["running"].append(fix(x))
    for x in j.get("queue") or []:
        if ok(x) and x["id"] not in seen:
            seen.add(x["id"])
            out["queue"].append(fix(x))
    out["recent"] = [x for x in (j.get("recent") or []) if isinstance(x, dict)][-RECENT_MAX:]
    out["note"] = str(j.get("note") or "")
    lim = j.get("limit")
    if isinstance(lim, dict) and isinstance(lim.get("n"), int) and isinstance(lim.get("max"), int):
        out["limit"] = {"n": lim["n"], "max": lim["max"], "why": str(lim.get("why") or ""),
                        "good_since": lim["good_since"] if isinstance(lim.get("good_since"), int) else None,
                        "at": int(lim.get("at") or 0)}
    return out


def normal(s):
    """A state read back from the entry, which the captain may have edited:
    every field present and of its type, the queue without duplicates or
    the holder."""
    if not isinstance(s, dict):
        raise Broken("the JSON block is not an object")
    out = empty()
    h = s.get("holder")
    if isinstance(h, dict) and isinstance(h.get("name"), str) and h["name"]:
        out["holder"] = dict(h, since=int(h.get("since") or time.time()))
    seen = {out["holder"]["name"]} if out["holder"] else set()
    for e in s.get("queue") or []:
        if isinstance(e, str):
            e = {"name": e}
        if isinstance(e, dict) and isinstance(e.get("name"), str) and e["name"] and e["name"] not in seen:
            seen.add(e["name"])
            out["queue"].append(dict(e, t=int(e.get("t") or time.time()), by=str(e.get("by") or "captain")))
    w = s.get("waiting")
    out["waiting"] = {k: int(v) for k, v in w.items() if isinstance(v, (int, float))} if isinstance(w, dict) else {}
    p = s.get("preempt")
    out["preempt"] = p if isinstance(p, str) and any(e["name"] == p for e in out["queue"]) else None
    out["note"] = str(s.get("note") or "")
    out["log"] = [x for x in (s.get("log") or []) if isinstance(x, list) and len(x) == 2][-LOG_MAX:]
    out["removed"] = [r for r in (s.get("removed") or []) if isinstance(r, dict) and isinstance(r.get("name"), str)
                      and isinstance(r.get("entry"), dict) and isinstance(r.get("at"), int)
                      and isinstance(r.get("orders"), list)][-REMOVED_MAX:]
    p = s.get("pair")
    if isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"] and isinstance(p.get("until"), (int, float)):
        out["pair"] = {"name": p["name"], "until": int(p["until"])}
        if isinstance(p.get("start"), (int, float)):
            out["pair"]["start"] = int(p["start"])
    out["jobs"] = jobs_normal(s.get("jobs"))
    return out


# ---- the entry -----------------------------------------------------------------

BLOCK_RE = re.compile(r"```json\s*\n(.*?)\n```", re.S)


def when(t):
    """A time in the captain's zone, as the crew reports give it."""
    return dt.datetime.fromtimestamp(t, T.TZ).strftime("%a %H:%M")


def render(s, now, host=""):
    """(title, content) of the seat entry: what a person reads, then the
    state as a JSON block, which is what is read back."""
    h = s.get("holder")
    q = s.get("queue") or []
    if h:
        title = f"Seat: {h['name']}" + (f" · {len(q)} waiting" if q else "")
    else:
        title = "Seat: empty" + (f" · {len(q)} waiting" if q else "")
    lines = [f"The crew's one Claude Code seat{' on ' + host if host else ''}: they take turns in it, and Number "
             "One is always on, outside it. To change the queue, edit the JSON block at the bottom; the next "
             "move reads it back.", ""]
    if h:
        mins = max(0, int(now - h["since"]) // 60)
        st = "done, standing down" if h.get("yielded") else "between turns" if h.get("idle") else "working"
        lines.append(f"- **Seated:** {h['name']}, since {when(h['since'])} ({mins} min), {st}")
    else:
        lines.append("- **Seated:** nobody")
    if q:
        lines.append("- **Queue:** " + " · ".join(f"{i + 1}. {e['name']} ({e.get('by', '')}, {when(e['t'])})"
                                                   for i, e in enumerate(q)))
    if pair_on(s, now):
        lines.append(f"- **Held for pairing:** {s['pair']['name']}, until {when(s['pair']['until'])}, "
                     f"{when(s['pair']['start'] + PAIR_CAP)} at the latest")
    if s.get("waiting"):
        lines.append("- **Waiting on an answer:** " + ", ".join(f"{k} (since {when(v)})"
                                                               for k, v in sorted(s["waiting"].items())))
    j = s.get("jobs") or jobs_empty()
    lim = j.get("limit") or {}
    for r in j["running"]:
        lines.append(f"- **Job running:** {r['name']}, {r['label']}, since {when(r.get('started') or r['t'])} "
                     f"({max(0, int(now - (r.get('started') or r['t']))) // 60} min)" + (" (inline)" * bool(r.get("inline")))
                     + (f" ({len(j['running'])} of {lim.get('n', 1)})" if len(j["running"]) > 1 else ""))
    if lim.get("max", 1) > 1 and lim.get("n", 1) < lim["max"]:
        lines.append(f"- **Jobs held at {lim['n']} of {lim['max']}:** {lim.get('why') or 'waiting for good readings'}")
    if j["queue"]:
        lines.append("- **Jobs queued:** " + " · ".join(f"{i + 1}. {x['name']}, {x['label']}"
                                                         + (" (turn not over)" if x.get("hold") else "")
                                                         for i, x in enumerate(j["queue"]))
                     + (f" ({j['note']})" if j.get("note") else ""))
    if s.get("note"):
        lines.append(f"- **Note:** {s['note']}")
    if s.get("log"):
        lines += ["", "Recent:"] + [f"- {when(t)} {x}" for t, x in reversed(s["log"][-10:])]
    lines += ["", "```json", json.dumps(s, indent=1, ensure_ascii=False), "```"]
    return title, "\n".join(lines)


def _http(method, path, body=None):
    status, text = T.http(method, path, body, timeout=20)
    if status == 0 or status >= 500:
        raise Down(f"{method} {path.split('?')[0]}: {status or text[:200]}")
    if status >= 300:
        raise RuntimeError(f"{method} {path.split('?')[0]}: {status} {text[:300]}")
    try:
        return json.loads(text)
    except ValueError:
        return None


def read():
    """(entry id or None, state). The oldest crew_seat entry is the seat; a
    deleted one is simply made again."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": SEAT_KIND, "order": "id", "dir": "asc", "limit": 1, "content": 1}))
    if not rows:
        return None, empty()
    row = rows[0]
    m = BLOCK_RE.findall(row.get("content") or "")
    if not m:
        raise Broken(f"the seat entry #{row['id']} has no ```json block")
    try:
        return row["id"], normal(json.loads(m[-1]))
    except ValueError as e:
        raise Broken(f"the seat entry #{row['id']}'s JSON block does not parse: {e}")


def write(rid, s, now, host=""):
    title, content = render(s, now, host)
    if rid is None:
        r = _http("POST", "/entries", {"kind": SEAT_KIND, "title": title, "content": content})
        return (r or {}).get("id")
    _http("PUT", f"/entries/{rid}", {"title": title, "content": content})
    return rid


# ---- the inbox -----------------------------------------------------------------

FRESH = " [fresh]"
# Number One's threads (docs/design/no1-threads.md): the thread a note is for,
# on the sender, "number-one ← crew#deck: …", where the captain can read it
THREAD_MARK = re.compile(r"#([a-z][a-z0-9-]{0,23})$")


def inbox_title(to, sender, text, fresh=False, thread=None):
    first = (text.strip().splitlines() or [""])[0]
    return f"{to} ← {sender}{'#' + thread if thread else ''}{FRESH if fresh else ''}: {first[:90]}"


def inbox_add(to, sender, text, fresh=False, thread=None):
    """A message for `to`. `fresh`: an order for a new task, delivered into a
    cleared conversation - marked on the title (the content is what is
    typed), where the captain can see it and take it off. `thread`: the one
    of Number One's threads it is for (typed under that thread's tag line)."""
    r = _http("POST", "/entries", {"kind": INBOX_KIND, "title": inbox_title(to, sender, text, fresh, thread),
                                   "content": text})
    return (r or {}).get("id")


def inbox_fresh(row):
    """Whether an inbox row asks for a cleared conversation: the mark is on
    the sender, before the title's first ": " (the text after it may say
    anything)."""
    t = row.get("title") or ""
    head = t[t.find(" ← ") + 3:].split(": ", 1)[0] if " ← " in t else ""
    return head.endswith(FRESH)


def inbox_all():
    """Every undelivered message, oldest first: crew_inbox rows not done."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": INBOX_KIND, "done": 0, "order": "id", "dir": "asc", "limit": 200, "content": 1})) or []
    return [r for r in rows if not r.get("deleted")]


def inbox_delivered(limit=300):
    """The latest delivered messages, newest first (titles and times, no
    content): when an order was given, for the Queue view's times."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": INBOX_KIND, "done": 1, "order": "id", "dir": "desc", "limit": limit})) or []
    return [r for r in rows if not r.get("deleted")]


def inbox_sender(row):
    """The sender as the title has it, marks and all: "crew#deck [fresh]"."""
    t = row.get("title") or ""
    return t.split(" ← ", 1)[1].split(": ", 1)[0] if " ← " in t else ""


def inbox_to(row):
    """(to, sender) from an inbox row's title, "to ← sender[#thread][ [fresh]]: …"."""
    t = row.get("title") or ""
    if " ← " not in t:
        return "", ""
    sender = inbox_sender(row)
    sender = sender[:-len(FRESH)] if sender.endswith(FRESH) else sender
    return t.split(" ← ", 1)[0], THREAD_MARK.sub("", sender)


def inbox_room(row):
    """The room an inbox row is for (the sender's `#<room>` mark, threads
    v2's `#<thread>`), or None (main's)."""
    sender = inbox_sender(row)
    m = THREAD_MARK.search(sender[:-len(FRESH)] if sender.endswith(FRESH) else sender)
    return m.group(1) if m else None


inbox_thread = inbox_room  # threads v2's name


# The mark a sender's message is typed with, so the one it reaches knows whose
# word it is (Number One's orders put them under its watch, engineer.py)
MARKS = {"No.1": "[No.1]"}


def inbox_text(row):
    """What delivery types for an inbox row: its content as the entry holds
    it now, read at delivery (inbox_all), never a copy from when it was
    queued - the captain may have edited the order in the meantime (the
    console's Inbox, Open). A mark his edit took off is put back."""
    text = (row.get("content") or "").strip()
    mark = MARKS.get(inbox_to(row)[1], "")
    if text and mark and not text.startswith(mark):
        text = mark + " " + text
    return text


def inbox(to):
    """`to`'s undelivered messages, oldest first: crew_inbox rows not done
    whose title names them."""
    pre = to + " ← "
    return [r for r in inbox_all() if (r.get("title") or "").startswith(pre)]


def inbox_done(rid):
    _http("PUT", f"/entries/{rid}", {"done_bool": 1})


# A cancelled message: ticked done, never delivered, and its title marked
# so - before the name, so inbox_to no longer reads it as theirs (the Queue
# view's times count delivered orders)
CANCELLED = "[cancelled] "


def inbox_cancel(row):
    _http("PUT", f"/entries/{row['id']}", {"done_bool": 1, "title": CANCELLED + row["title"]})
    _msg_quietly(msg_cancelled, row["id"])


def inbox_uncancel(row):
    """`row` as inbox_cancel had it: {id, title} before the mark."""
    _http("PUT", f"/entries/{row['id']}", {"done_bool": 0, "title": row["title"]})
    _msg_quietly(msg_cancelled, row["id"], True)


def _msg_quietly(fn, *a):
    """A message row's bookkeeping, which must never fail what carries it."""
    try:
        return fn(*a)
    except Exception:  # noqa: BLE001 - the record only: the slip is what delivers
        return None


# ---- the crew's messages (docs/design/rooms.md) ---------------------------------
# A crew_msg row is the record of one message, whole, never pruned; the
# crew_inbox row above is the slip that delivers it, linked by value_int,
# and its delivery ticks the message done. These raise as _http does: the
# callers (engineer.py's msg_post) make a failed write cost nothing but the
# row, never a delivery.

def msg_add(frm, to, room, text, delivered=True, slip=0, extra=()):
    """A message's row: from `frm` (captain, no1, an engineer, ship), to `to`
    (a crew member, or "" for the room's members), in `room`. `delivered`:
    typed already, or nobody is typed to; else `slip`, the inbox row that
    will deliver it."""
    room = room if room and R.ROOM_ID_RE.match(room) else R.MAIN
    r = _http("POST", "/entries", {"kind": R.MSG_KIND, "title": R.title(frm, to, room, text),
                                   "content": R.content(text, room, to, extra),
                                   "value_int": int(slip or 0), "done_bool": 1 if delivered else 0})
    return (r or {}).get("id")


def msg_waiting():
    """The messages not yet delivered: crew_msg rows not done, oldest first."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": R.MSG_KIND, "done": 0, "order": "id", "dir": "asc", "limit": 500})) or []
    return [r for r in rows if not r.get("deleted")]


def msg_delivered(slips):
    """The messages the inbox rows `slips` carried ({slip id: the text typed},
    or a list of ids), ticked delivered. The captain may have edited an order
    in its inbox before delivery (the console's Inbox): the row then takes
    the text as typed, so it says what was said."""
    slips = {int(k): v for k, v in (slips.items() if isinstance(slips, dict) else ((x, None) for x in slips)) if k}
    if not slips:
        return 0
    n = 0
    for r in msg_waiting():
        k = int(r.get("value_int") or 0)
        if k not in slips:
            continue
        body = {"done_bool": 1}
        typed = slips[k]
        p = R.title_parse(r.get("title")) or {}
        if typed and p and R.strip(typed).strip() != R.strip(r.get("content") or "").strip():
            room, to = p["room"] or R.MAIN, p["to"] or None
            body.update(title=R.title(p["frm"], p["to"], room, typed), content=R.content(typed, room, to))
        _http("PUT", f"/entries/{r['id']}", body)
        n += 1
    return n


def msg_cancelled(slip, back=False):
    """A message whose inbox row was cancelled (queue remove): marked so and
    done, never delivered; `back` (queue restore) undoes it."""
    if back:
        rows = _http("GET", "/entries?" + urllib.parse.urlencode(
            {"kind": R.MSG_KIND, "done": 1, "order": "id", "dir": "desc", "limit": 300})) or []
    else:
        rows = msg_waiting()
    for r in rows:
        if int(r.get("value_int") or 0) != int(slip):
            continue
        t = r.get("title") or ""
        if back and t.startswith(CANCELLED):
            _http("PUT", f"/entries/{r['id']}", {"done_bool": 0, "title": t[len(CANCELLED):]})
        elif not back:
            _http("PUT", f"/entries/{r['id']}", {"done_bool": 1, "title": CANCELLED + t})


def msgs_all(min_id=0, limit=500):
    """crew_msg rows with their text, oldest first, past `min_id`."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": R.MSG_KIND, "order": "id", "dir": "asc", "limit": limit, "content": 1, "min_id": min_id})) or []
    return [r for r in rows if not r.get("deleted")]


def msg_get(mid):
    """One entry by id, whole (a crew_msg row, the caller checks), or None
    when there is none (a 404); Down as _http."""
    try:
        return _http("GET", f"/entries/{int(mid)}")
    except RuntimeError as e:
        if ": 404 " in str(e) + " ":
            return None
        raise


def rooms_rows():
    """The crew_room rows, oldest first (the lowest id of an `id::` wins)."""
    rows = _http("GET", "/entries?" + urllib.parse.urlencode(
        {"kind": R.ROOM_KIND, "order": "id", "dir": "asc", "limit": 500, "content": 1})) or []
    return [r for r in rows if not r.get("deleted")]


def room_put(rid, name, by="no1", closed=False):
    """A project room's row made, or its name and state set: one per id."""
    row = next((r for r in rooms_rows() if R.room_row_id(r) == rid), None)
    if row is None:
        r = _http("POST", "/entries", {"kind": R.ROOM_KIND, "title": name or rid,
                                       "content": f"id:: {rid}\nby:: {by}", "done_bool": 1 if closed else 0})
        return (r or {}).get("id")
    if (row.get("title"), bool(row.get("done_bool"))) != (name or rid, bool(closed)):
        _http("PUT", f"/entries/{row['id']}", {"title": name or rid, "done_bool": 1 if closed else 0})
    return row["id"]


# ---- the locks -----------------------------------------------------------------

@contextlib.contextmanager
def locked(state_dir, which="seat.lock"):
    os.makedirs(state_dir, exist_ok=True)
    with open(os.path.join(state_dir, which), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


@contextlib.contextmanager
def changing(state_dir, host=""):
    """Read the entry, let the caller change the state, write it back if it
    changed - all under the lock. Yields the state (a dict to mutate)."""
    with locked(state_dir):
        rid, s = read()
        before = json.dumps(s, sort_keys=True)
        yield s
        if json.dumps(s, sort_keys=True) != before or rid is None:
            write(rid, s, time.time(), host)
            # the seat's and the job line's gauges, as of this write. Guarded
            # here too, not only inside eng_metrics.record: the module missing
            # or broken (a bad deploy, a syntax error) must never cost a seat
            # move, which is already written by now
            try:
                import eng_metrics as M
                M.record(state_dir, lambda m: M.seat_gauges(m, s))
            except Exception as e:  # noqa: BLE001
                print(f"seat: metrics not recorded: {type(e).__name__}: {e}", file=sys.stderr)
