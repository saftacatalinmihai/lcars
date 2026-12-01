# The star chart in time

The captain's order of 11-02: "can we make an animation of the star chart,
embeddings, show how it grew in time from when I started adding entries
till now? Or some other ideas, but make it cool looking and performant."

A design pass on top of star-chart-3d.md (slices 1-5 live in 0.361.1,
slice 6 Okafor's). Status: **built** for slices 1 and 2 and the film
(slice 3, Kim, 2026-11-02: section 8) (Okafor,
2026-11-02: the captain's picks as Number One gave them - a play of 30 s
at 1x, Loop on by default with the 3 s hold, a phone's card hidden while
it plays); slices 3 and 4 **proposed** (Zimmerman, 2026-11-02). The
prototype (a patched copy of stars3.js and a Playwright harness over
perf.py's fake API, 3000 synthetic rows whose topics start at different
times) is in the research folder (`research/zimmerman-c39/growth/`:
`patch3.py`, `proto.py`, `out/`), not in the tree; its pictures are in
the report "The star chart in time".

## 0. What the growth is, and is not

Every star already has its place (`lay3`) and its entry's `created_at_utc`
(the rows): both on the device. The growth plays the **finished map**
filling in: each star appears where it is today, on the day it was
written. It is not the map as it looked then (the layout of 2024's
journal alone would be another picture, minutes of layout per frame):
"where your writing went, in the order you wrote it". No new server
data, no new layout, no request.

## 1. The growth

### 1.1 In depth: one attribute, a few uniforms

stars3.js's point shader gets:

- `attribute float born`: the star's birth on the **play clock** (1.3),
  in seconds of a play at 1x; set once when the growth starts
  (`view.setBirth(born)`), never per frame.
- `uniform float now` (the clock) and `uniform float tau` (the flash's
  length, 0.6 s of play scaled by the speed, so a newborn flashes as long
  at 4x as at 1x).
- In the shader: a star with `now < born` is put off the screen with size
  0 (no fragments); otherwise `fl = exp(-(now - born) / tau)`, its colour
  mixed toward white by `0.6*fl` and brightened `1 + 1.8*fl`, its size
  `1 + 1.6*fl` times (the cap raised by the same): a newborn is a bright
  point that settles into its constellation's colour in about a second.
- Off (no growth): `now` is +inf, `born` all 0: the shader's output is
  today's, to the bit.

Per frame the main thread sets `now` (one uniform), and the readout and
the names below; nothing loops over the stars. Prototyped at 3000 stars
(the patch is 30 lines of stars3.js).

### 1.2 Flat: a sorted prefix

The flat canvas (`starPixels`) draws by group (`sc.groups`: a colour's
`idx`, `r`, `yr`). Starting the growth sorts each group's three arrays by
birth once; a frame draws each group's `subarray(0, k)`, `k` found by a
binary search of the group's births. A frame at the end costs exactly
today's flat draw, which `stars-pan` holds in budget; no newborn flash
flat (a dot loop is the whole cost there; a ring for the last day's
births, at most `MARKS`, is the flat's newborn mark).

### 1.3 The clock

A linear clock is wrong for this journal: a sparse tail of imported years
and dense recent months would show nothing for most of the play and then
everything in its last seconds. **Each day of the journal gets play time
of `FLOOR + entries that day`**, `FLOOR` a third of the average day's
entries: a busy week plays slowly enough to see it fill, a quiet year
still passes visibly. The table is one cumulative sum over the days
(~1400 for four years), made when the growth starts; `born[i]` is the warp
of its timestamp, the readout's date the inverse (a binary search).

- A play is **30 s at 1x**; speeds 0.5x, 1x, 2x, 4x (a chip cycling them).
- **Loop** (on by default): at the end it holds 3 s on today, then starts
  again. Off, it stops on today and the chart is the chart again.
- **The scrubber**: the bar's track is the play clock, with the years
  ticked at their warped places (`'24 '25 '26`): dragging it sets `now`
  directly (paused while dragged). Reduced motion (`beamOk()` false):
  no autoplay and no flash; the scrubber and the step keys only.

### 1.4 What is on the screen

```
 ┌ STELLAR CARTOGRAPHY ─────────────────────────────┐
 │ [plot a course...                              ] │
 │ [every year v] [2D|3D] [TIME] [FIT] [+] [-] ...  │   TIME: .mini, .on while the clock is up
 │┌────────────────────────────────────────────────┐│
 ││ 6 FEB 2024 · 1,493 STARS            (#snote off)││   readout: Antonio, --amber, --fs-meta
 ││        SLEEP · IDEA                            ││
 ││           ∴∵                    ∵∴             ││   names fade in (1.5)
 ││                 ✦ ← newborn                    ││
 ││ ( ❚❚ )  ━━━━━━━━●──┼────┼──┼   ( 1× ) ( LOOP ) ││   the bar: .mini pills, 44px, over the canvas
 │└────────────────────────────────────────────────┘│
 └──────────────────────────────────────────────────┘
```

- **The readout** takes `#snote`'s place while the clock is up (`6 FEB
  2024 · 1,493 STARS`): the count is the same binary search over the sorted
  births. Its text changes only when the day or the count does.
- **The bar** sits over the canvas's foot, on a dark plate: play/pause,
  the scrubber, the speed, Loop. Each a `.mini` at 44 px (ui-rules
  "Targets"). On a phone the card (`#scard`) is hidden while it plays; a
  tap on a star pauses and shows its card, as now.
- The year control dims as now; a search lights its hits as now, so
  "garden" playing shows when the garden began.

### 1.5 The constellations' names

A name fades in once its constellation has `max(12, a fifth of its
stars)`: each constellation's births sorted once; per frame at most 16
binary searches, the sprites' opacity multiplied by the result in
`place()` (where it is set already). Flat, the same rule filters
`sc.lay.labels`.

### 1.6 Where it lives

- **The `TIME` chip in S's bar** (3D and flat). It opens the clock at the
  first entry and plays; again (or Close) puts the chart back as today.
- **Keys** in the S view: `T` the clock on and off, space play/pause,
  `,` `.` a month back and on (paused), `[` `]` slower and faster. All
  handled in `starKey` and stopped there (the page's T is not reached).
- **Voice** (`VCMDS`): "show me how it grew" / "the chart's history" /
  "play the chart" (opens S if closed, then the clock), "pause" and
  "play" while it is up, "faster" / "slower", "stop the clock".
- **The palette**: "star chart · how it grew".
- The manual's star chart page gets a paragraph and the keys.

### 1.7 The camera while it plays

**A slow orbit round the fitted cloud** (one turn in 90 s, yaw only),
from the frame Fit gives. Still is dull in depth (a cloud seen from one
side reads as flat); following the newest cluster jumps from topic to
topic, sometimes several times a second at a busy week, which is
dizzying on a phone and makes the clip unwatchable. Any touch, drag or
key takes the camera over and stops the orbit (not the clock); Fit
starts it again. Reduced motion: no orbit.

## 2. Other ideas

| idea | cost | verdict |
|---|---|---|
| **Stars by age** (cool to warm) | a second attribute beside `born`, `ad` (the date from first to last as 0..1: `born` is warped), and one uniform: a ramp in the shader (blue 2023, lilac, orange, pale gold this month); a chip `AGE` beside `TIME`, the 2D draw's group colour by year | **build**, slice 2: free once the growth is in, and it answers "what is new" at a glance on the still chart |
| **The chart as ambient's backdrop** (z) | ambient mode loading three.js and a WebGL context on an idle screen; the orbit plus the growth on loop | **later, desk only**: lovely on a wall display, but a phone's battery and its few WebGL contexts are wrong for an idle screen. Opt-in, a setting, after the growth |
| **A day's path** (the entries in order, as a line) | a `Line` of at most a day's entries; `frame()` on them | **not as drawn**: the prototype's last 40 entries are a scribble, the order jumping topic to topic. Only as "today", a handful of stars with a numbered ring each; low value against the reader's own day view |
| **A film of the growth** (the blog, a short) | `video/explainer/film_console.py`'s rig at 1170x2532 with the growth's own clock (the growth is driven by `now`, so a frame is `setClock(t)` then a shot: deterministic, no real time) | **build, slice 3**, on the **synthetic** journal for anything public (nothing of the captain's titles or topics is on screen with names off), and on his own only for him |

## 3. Performance

The rule for every idea: **no per-frame JavaScript over the stars.** In
depth the stars change only through uniforms; attributes are written once
when a mode starts. Flat, a sorted prefix per group. Per frame the main
thread does: one uniform, at most 16 binary searches (the names), one
binary search and a text change when the day turns (the readout), the
orbit's yaw - well under 1 ms against A6's 16.7 ms.

- GPU: no more fragments than the full chart (unborn stars draw none);
  newborns are larger for a second, at most a day's few dozen at a time.
- Memory: one Float32Array of n (68 KB at 17k), the cumulative day table
  (11 KB), the sorted births per constellation (68 KB).
- Checks:
  - `perf.py` gains **`stars3d-grow`** (390 px: the clock played over the
    4000 rows at 4x for 3 s, the orbit on, a scrub, p99 under 16.7 ms)
    and **`stars-grow`** (the flat chart's prefix, played the same).
    `stars-chart`, `stars3d-orbit` and `stars3d-fly` must stay in budget
    (the shader's added lines are a branch and an `exp`).
  - `test/stars3d.py` gains a growth section: the clock at the start
    draws nothing (the canvas's lit pixels, its `LIT`); a year in, the
    readout's count equals the rows created by that day, and the lit
    pixels grow with the clock; at the end the picture equals the chart
    off; no attribute's `version` moves between two frames of play; a
    name hidden before its constellation's threshold and shown after;
    the bar's buttons, `T`, space, `,` `.` and the voice orders; a tap
    pauses; Close puts today back. With `--shots`, the report's moments.
  - The QuickJS suite: the warp table (monotone, its inverse, the floor),
    the readout's text, the keys in `KEYS`, the orders in `VCMDS`.
  - `targets.py`/`axe.py`: the bar's controls (the scrubber a
    `role="slider"` with `aria-valuetext` the readout's date).
  - Not checked headless: the frame rate on an iPhone's GPU (swiftshader
    is software): **one look on the captain's iPhone** before the slice
    is called done, as A6 says.

## 4. Slices (Okafor's, after slice 6)

1. **The growth**: stars3.js's `born`/`now`/`tau` and `setBirth`,
   `setClock`, the names' alpha; the clock and its warp, the readout, the
   bar, the TIME chip, the keys, the voice, the orbit; the flat prefix.
   Tests as 3. A feature, the largest of the four.
2. **Stars by age**: the AGE chip, the shader's ramp, the flat's year
   colours. Small.
3. **The film**: a `film` step that plays the growth on the synthetic
   journal (film_console.py), for a short; the captain's own on request.
4. Later, if wanted: the chart as ambient's backdrop on a desk.

## 5. Recommendation

Build slice 1 (the growth, with the orbit and the warped clock), then
slice 2 (age colours) - together they are the "cool looking" ask, at the
cost of two attributes and four uniforms. The film is the share-worthy
extra. Leave the day's path out.

## 6. Open questions for the captain

1. A play of 30 s at 1x: right, or longer (60 s) for a journal of four
   years?
2. Loop on by default (the chart breathes while left open), or stop on
   today?
3. The film: of the synthetic journal for the public short, of his own
   for him alone - agreed?

## 7. As built (slices 1 and 2, Okafor, 2026-11-02)

As written above, but:

- **The readout** is two facts apart (`.facts`, ui-rules "Facts apart,
  never dotted"): `6 FEB 2024   1,493 STARS`, uppercased by Antonio; the
  scrubber's `aria-valuetext` is the same two, comma-joined.
- **"stop the clock"** was the stopwatch's alias: it is now one order that
  puts the chart's clock away when it is up and stops the stopwatch
  otherwise. "pause", "play", "faster" and "slower" stand only while the
  clock is up (`when`), so a bare "pause" elsewhere is still no order.
- **At the end** (and through Loop's hold) the uniform is NOW_OFF, so the
  picture is the chart off to the byte (stars3d.py compares the pixels).
- **A new chart** (a re-chart, 2D/3D, a catch-up landing) puts the clock
  down: its births were the old chart's.
- **Flat**, the newborn ring is round the readout day's births (at most
  25), and a constellation's name is drawn once its moment has passed.
- Code: `starTime*`, `starWarp*`, `starTimeData`, `starAge` in index.html
  (the "chart in time" block); stars3.js's `setBirth`, `setAges`,
  `setClock`, `setAge`, `setNameAlpha`, `versions`, `NOW_OFF`.

## 8. As built: the film (slice 3, Kim, 2026-11-02)

- **`film.stars`** in `video/explainer/film_console.py`: the scratch
  journal is `stars_journal.py`'s instead of shots.py's - about 1,600
  made-up entries over three and a half years on a dozen topics, each
  starting (some ending) at its own time, denser as the years go on, three
  trips as a week's burst each - and GET /embeddings is answered by the
  film with each row's topic's vector (no embedder); the embeddings
  feature on, swiftshader's WebGL2 for the chart in depth. Nothing of the
  captain's: no row of the live journal reaches the scratch server.
- **The clock**: no new step. The growth is `sc.tm.t`, moved by the page's
  requestAnimationFrame, and film_console's clock is Playwright's: each
  frame moves the page 1/fps s, so the play, the flash and the orbit
  advance exactly a frame's worth however long swiftshader takes to draw
  it. The film taps **Time** and holds 30 s; **Age** is tapped in Loop's
  3 s hold on today, and the clip ends before the hold does.
- **The cuts**: `shorts/31-the-chart-in-time.json` (the Short, a setup and
  a punch, no hook) and `-wide.json` (`film.wide`: 1280x720 at 1.5, the
  blog's 16:9, delivered as filmed by `deliver.sh --wide`).
- `video/explainer/test_film.py` checks the journal (seeded, its topics'
  spans, denser later, the vectors near their own) and the props files.
