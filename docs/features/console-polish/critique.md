# Critique: the console's edges, finished like its middle (second pass)

**Verdict: GO**

- **Is the problem real?** Yes. The strings are in `lcars-ui/index.html`
  today, and critique-1 lists them by line. The duplicate toast, "Failed
  to fetch" in the pane, "basic auth user", "localStorage", "entry
  vectors" and "scripts/report.py" are all there. ui-rules.md's states
  rule has no check. The demand is still the weak part. The order is
  vague, and the owner, on a warm mirror, rarely sees these states. The
  audience is a newcomer after `lcars init` (InitDB plants no seed). The
  brief's open question (is the edges what he meant?) stays open and is
  the main kill criterion. That is a reason to keep the feature small,
  not to stop it.
- **Build at all?** Yes. These are the page's own states. No routine,
  crew role, setting or template covers them. The second pass already
  takes the cheap route on voice: "sign in" is an alias on `settings`,
  and "try again" / "retry" is one new order. A grep finds no existing
  "retry" order, so there is no collision.
- **The smallest version**: what the spec now asks.
  - reword `showOffline` and drop its toast when nothing is held;
  - the Standby mark for a cold load;
  - a first-run branch in `renderMore`, with the chips hidden at zero;
  - the refusal inside the dialog, and three labels and the note
    renamed;
  - a no-entry guard in Statistics, and Reports' line reworded;
  - one voice order and one alias.
- **The cut**: nothing more. All six of critique-1's changes are taken:
  - AC-7 presses the visible Retry and otherwise refuses;
  - AC-2 lists the raw words and moves the raw cause to `console.warn`;
  - AC-5 defines empty as count 0 with no deleted row, and says what
    only-deleted and only-Secret journals show;
  - 401 and 403 are both a refusal;
  - AC-8 walks only two states;
  - Reports is one string check.

  No padding. AC-2 and AC-3 are the two branches of one catch. AC-6
  pairs a real guard with a one-line rewording that is checked by one
  string, which is acceptable.
- **Served by what exists**: about 75%. The no-link pane, the 401
  branch, `signInCap`, the empty state, the Standby mark, the `toast()`
  action button, the `reload` and `settings` rows, and the targets.py
  and axe.py harnesses all exist.
- **Top risks** (likelihood x impact, mitigation):
  - AC-7, "the current toast's Retry" (medium x medium). `toast()`
    takes any `{label, fn}`, and most actions are Undo. Mitigation: the
    order presses `toast._cur.action` only when its label is "Retry",
    never Undo or another action. A tests.js line holds an Undo toast
    and checks that "retry" refuses on it. Retry buttons drawn inside
    the chats (`oqacts`, `codStrip`, the architect's chip) are not in
    scope: the order refuses there. The implementation should state
    this, not guess at it.
  - AC-3's toast (low x low). The AC does not say whether the toast
    carries a Retry action. Mitigation: give it one (AC-7 assumes it
    can press it), with the same label "Retry".
  - AC-5's count (low x medium). "The server's count 0" must come from
    the stats call `loadAll` already makes, not a new request. Hiding
    the chips must read the same figure, or a journal of only deleted
    rows loses its way to the Trash. AC-5's negative case checks this.
  - The phone (low). A long host wraps with `overflow-wrap:anywhere`.
    AC-8's width check covers it.
  - Privacy (low). No entry text appears in these states. The
    classified and CSP blocks are untouched. The fixtures are
    `journal.example` and `sam`.
  - The frame budget (low). One static mark before the first page.
    perf.py's cold load (1.3x) is the check, so run perf in full.
  - The public repo and upkeep (low). These are words. The manual's
    pages 12 and 13 must follow, and manual.py enforces it.
- **Cost of ownership**: about 90-130 net page lines. That is 2.5-3.5x
  `growth.py history`'s median of 37, between its p75 (69) and its max
  (203). It is acceptable for seven states plus a new check on a rule
  that had none. Add about 60 lines in tests.js (AC-1 to AC-7) and two
  state walks in targets.py and axe.py. No vendored code, no C, no
  schema change. Over 150 net page lines means the build has grown past
  the spec: stop and say why.
- **Kill criteria**:
  - the owner answers the open question with "not this";
  - the first-run state or the dialog's refusal fails at 393x852 on a
    real device;
  - perf.py's cold load regresses past 1.3x;
  - within a month the owner asks for the raw error back on screen.
- **Required changes**: none blocking. Two notes for the build, from the
  risks above:
  1. AC-7 presses a toast's action only when its label is "Retry", with
     a tests.js line for an Undo toast.
  2. AC-3's toast carries a Retry action.
