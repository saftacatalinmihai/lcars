# BUG-2: on a phone a tagged row's kind is cut to a stub (AC-9's fix moved the cut from the tags to the kind)

Severity: High. Every tagged row on a phone, the list being the first
screen.

## Steps

1. A journal with entries of kind `personal_log` carrying everyday tags
   (made up): `garden,diy`; `woodworking,diy`; `photography`;
   `home-renovation`; `family-recipes,diy,health`; some marked done.
2. Open the console at 393x852 with a finger; then at 320 wide.
3. Read line 2 of those rows.

## Expected

The first tag whole and a count (AC-9), and the row's kind still whole,
as on a row with no tag and as on main ("the tags give way before the
kind does": main draws "Personal log" whole on each of these rows).

## Actual

The tags are whole and the kind is cut instead, on every one of the
rows: "Persona…" beside "garden +1", "Pe…" beside "woodworking +1 done",
"P…" beside "family-recipes +2 done"; at 320 wide a bare "F" sliver (6px
of 78) beside "woodwo… +1", where the first tag is cut as well.

## Evidence

`.kchip`'s drawn width / the width its text needs, and the tags',
headless Chromium, the same five rows:

    main   393  kind 78/78 on all five; tags 42/96, 66/90, 42/143, 47/67, 42/63
    branch 393  kind 32/78, 66/78, 28/78, 58/78, 65/78; tags whole
    main   320  kind 78/78 on all five
    branch 320  kind 6/78, 43/78, 6/78, 22/78, 28/78; first tag cut on three

The tester's pictures of it: the phone's list at 393 (kind "Pe…",
"Persona…", "P…", "Person…") and at 320 ("F", "Pers…", "F", "P…").
In the full run (job `data-lqj-20261211-151538`) targets.py's own row
(the tags `garden,diy,health`, a running stopwatch beside them) has the
kind drawn 0px wide:

    FAIL AC-9: the row's kind is whole beside its tags at 390px, never cut for them: ['Personal log', 78, 0]

`targets.py`'s rule:listrow did not see it (its long-kind row has no
tag, its tagged row was measured for the tags only); the tester's added
line "AC-9: the row's kind is whole beside its tags" fails until fixed.

## Suspected layer

The page's phone CSS (`lcars-ui/index.html`, "below the desk"): the
rule `.item .m>.rtags{flex:0 1000 auto;min-width:0}` was replaced by
`.item .m>.rtags{display:flex;gap:4px;max-width:60%}`, so `.rtags` is
now `flex:none` (from `.item .m>*`) and up to 60% of the line, and the
only item left that shrinks is `.kchip` (`flex:0 1 auto`).

## Root cause and fix

The phone rule for .rtags lost its flex:0 1000 auto and min-width:0, so the kind shrank in its place. Fixed: the tags give way before the kind again, the count unshrinking inside them. spec.md's AC-9 says so. A row of flags (done, a date) has no room for a tag at 390px, and cuts its kind with none, on main too: the checks lend their tags to a plain row. Regression check: targets.py, "AC-9: the row's kind is whole beside its tags".
