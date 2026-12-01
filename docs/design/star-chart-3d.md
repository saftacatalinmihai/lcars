# The star chart in 3D, and the embedder checked

The captain's order of 11-01: "update the star chart (the embedding
feature showing entries) so it can go into the third dimension, so I can
move through the space of entries in 3D. See if the embedder we currently
have is good to go, or if we could do something different given we have
better hardware than when that feature was first implemented."

A design pass and a bake-off; no console code moves until the captain
picks. Status: **proposed** (Zimmerman, 2026-11-01); slices 1-6 **built**
(Okafor, 0.359.0-0.361.0 and slice 6 after; see A7); left, one look on a
real iPhone. The bake-off's
scripts, sample and raw numbers are in the research folder
(`research/zimmerman-c39/bake/`: `bake.py`, `corpus.py`, `analyze.py`,
`layout.js`, `out/`), not in the tree.

## 0. What is there today

- **The console's chart** (`S`, index.html "stellar cartography",
  ARCHITECTURE.md "Embeddings and the star chart"): the vectors synced into
  the `lcars-stars` IndexedDB, `starLayout` (UMAP: k 12, 200 epochs) in a
  worker to **two** coordinates, k-means constellations named by their
  words, drawn as pixels in one `ImageData` on a 2D canvas; pan, pinch,
  wheel, search by meaning (`/embed`), the year, the selected star's eight
  nearest as lines, the card, open.
- **The deck already has a 3D chart.** Every stellar cartography room
  (deck.html `cartography`, `chartInRoom`) puts the journal round its
  platform in three coordinates: `starLayout3` is `starLayout` with a z
  (the same neighbours, springs and curve), run in its own worker, kept in
  `localStorage` (`lcars.deck.chart3`, int16), coloured by kind, named by
  the console's constellations when it has them, one `THREE.Points` with an
  additive shader. You aim at a star for its title, click to read it, E to
  take it in hand. What it lacks is the captain's ask: **moving through**
  the cloud - it is fixed round a platform at room scale, and it has no
  search, no nearest, no names but the constellations'.

So the 3D layout exists and costs nothing new to prove; the work is a
view you can fly in, and one layout shared by the two pages instead of
two computed apart.

## A. The 3D chart

### A1. The layout in three coordinates: cost

Measured on this box (one Cascade Lake core, node, 16,977 synthetic unit
vectors in 60 noisy clusters; `layout.js` runs index.html's `starLayout`
and deck.html's `starLayout3` as they are, each phase's wall time):

| | dim | PCA | kNN | springs | epochs | **total** |
|---|---|---|---|---|---|---|
| 2D `starLayout` | 384 | 2.5 s | 7.7 s | 14.4 s | 198 s | **223 s** |
| 3D `starLayout3` | 384 | 3.6 s | 6.3 s | 12.3 s | 202 s | **227 s** |
| 2D | 256 | 1.8 s | 5.4 s | 10.3 s | 190 s | 211 s |
| 3D | 256 | 2.6 s | 4.1 s | 9.3 s | 199 s | 219 s |

- **A third axis costs 2-4 %.** The PCA start does a third power
  iteration; the epochs do a third coordinate's arithmetic beside the
  `Math.pow` that dominates them.
- **The epochs are nine tenths of it**, not the neighbour search and not
  the vector width: 200 rounds over ~300k springs with five strangers
  pushed per pull. At 17k entries the chart is ~3.5 minutes of a VPS
  core; an iPhone's performance core runs this kind of JS about 1.5-2x
  faster, so **~2 minutes in the worker the first time**, then kept
  (new entries placed by their neighbours, as now). The synthetic set
  is an upper-ish bound: the real journal's spring weights are more
  uneven, so fewer springs are pulled every round.
- That is a cost today's 2D chart already pays, and it is the first
  thing to cut (slice 6), not a reason against 3D.

### A2. One layout for both pages

Today the console keeps a 2D layout in `lcars-stars` and the deck a 3D
one in localStorage, each computed apart: two minutes twice on a phone,
and two different maps of one journal. The 3D chart makes **one 3D
layout, kept in `lcars-stars` as `lay3`** (`{model, ids, q: Int16Array
n*3, cl, labels, placed, at}`, the deck's int16 packing), written by
whichever page charts first, read by both. The deck stops writing
`lcars.deck.chart3` (reads it once, as a migration, then drops it). The
2D layout stays the console's own (it is what a device without WebGL
gets). The constellations are k-means on the 3D positions (`starFinish`
with a z) and named the way they are now.

`starLayout3` moves out of deck.html into **`lcars-ui/stars3.js`**, a
plain script both pages load on demand (the worker is still built from
its source text, so the two cannot drift); `sw.js` and `ui-pack` ship it
with the shell. The chart's renderer and camera rig (A4) live there too.

### A3. The renderer: where first

**The console's `S` view first, with three.js loaded on demand**, the
deck's platform second. Why:

- The ask is the star chart, and the console's is the one with the
  tools: search by meaning, the nearest, the year, the card, open. The
  deck's room has the cloud but none of those.
- It is one tap from the list on a phone; the deck is a world walked
  to, and its chart is pinned to a room's size (a 10 m ball you stand
  in the middle of, cut by the top-down view's clip).
- The deck gets it almost free afterwards (slice 5): the same `Points`,
  shader and rig, entered from the platform ("step into the chart").

How: `S` gets a **2D / 3D** chip in its bar (3D the default where WebGL2
answers, the choice kept). On the first 3D open the page imports
`vendor/three-0.186.1-r2.min.js` (907 KB, ~230 KB gzipped, cached by the
service worker after) and `stars3.js` - the same file the deck's
importmap names, so a device that has been on the deck has it already.
While it loads, the 2D chart is shown (immediate feedback, the standing
rule). The canvas is a WebGL one in place of `#scanvas`; the 2D canvas is
kept for the fallback (no WebGL, a lost context, the QuickJS suite).

What is drawn:

- **The stars: one `THREE.Points`**, one draw call: position, colour
  (the constellation's palette, `starRGB`, as in 2D; kind colours the
  deck's way when there are no constellations), size by entry length
  (`starR`'s rule) - the deck's shader without its twinkle, plus a
  `dim` attribute for search and year filters (a 0.18 factor, as 2D).
- **The selection and hits**: a second `Points` of at most 25 with a ring
  shader (the hits' `GMATCH`, the selection's `GHOT`).
- **The nearest**: a `LineSegments` of eight from the selected star.
- **Constellation names**: sprites at their 3D centroids (the deck's
  `chartLabel`), faded by distance so the near ones lead.
- **Star titles**: an HTML overlay of at most `STAR_NAMES` (24) labels -
  the stars within a few units of the camera and in front of it,
  projected; recomputed when the camera settles and every fourth frame
  while it moves, never per star per frame.
- Depth: a faint fog (stars farther than the focus dim), so a cloud of
  17k has a front and a back on a phone's screen.

### A4. Moving through it: the controls

The camera always has a **focus** (a star or a point) and orbits it;
flying moves the focus.

| | phone | desk | deck |
|---|---|---|---|
| look round the focus | one finger drags (orbit) | drag | the deck's look |
| closer / farther | two fingers pinch (dolly toward the focus, log scale, never through it) | wheel, `+` `-` | stick forward / back |
| move the focus | two fingers drag (pan) | right-drag, shift-drag, arrows | stick sideways |
| fly forward along the view | - | `W` `S` (and `A` `D` strafe, `Q` `E` down/up) | the stick |
| select | tap (the nearest projected star within 22 px, front-most) | click | aim (as now) |
| fly to the selected | **Fly** on the card | `F` | `F` on an aimed star (E stays "take in hand") |
| open the entry | **Open** on the card, double-tap (as 2D) | `Enter`, double-click (as 2D) | click (as now) |
| frame all | **Fit** | `0` | - |
| back to 2D | the chip | `2` | - |

A flight is a 600 ms ease of position and focus (`starFlyStep`'s shape),
ending a little off the star so its neighbours are round it; any touch
stops it. Voice orders (`VCMDS`): "chart in three d" / "flat chart",
"fly to it", "fly to <query>" (search, then fly to the best), "fit the
chart", "open it", "closer" / "farther".

### A5. The 2D chart's tools, in 3D

- **Search** (`starSearch`): unchanged scoring (`/embed`, the word
  fallback); the 24 hits lit, the rest dimmed, and the flight frames the
  best and the three hits nearest it **in 3D** (a bounding sphere, not a
  box).
- **Nearest**: the same eight by cosine (`starNearest`), as lines; the
  card lists them, and the next/previous of them is a tap on the card,
  so you can walk a chain of neighbours star to star.
- **Names**: as A3; constellation names large and far, titles near.
- **Kind colours, the year**: the same palette and the same dimming.
- **Placed stars** (`starPlace`): the neighbours' weighted middle, in
  three coordinates (the deck's `chartPlace` already does this).

Kept as they are: `starSync`, the IDB store, `starWorker`'s pattern,
`starFinish`'s naming, `starSearch`, `starNearest`, `starCard`,
`starOpen`, the year control, `starKeep`/`starRechart`'s rules, the 2D
drawing (the fallback).

### A6. The frame budget at 390 px

- GPU: 17k points at most ~12 px across (`gl_PointSize` capped; the
  device pixel ratio capped at 2, as `starSize` does) is a few million
  fragments of additive blending: well inside an iPhone's GPU at 60 fps,
  and one draw call.
- Main thread per frame: the camera matrix and two uniforms. Picking
  only on a tap: 17k projections, ~0.5 ms. Title labels throttled (A3).
  No per-star JS in the frame loop at all, unlike the 2D chart's pixel
  loop.
- Checks: `perf.py` gets `stars3d-orbit` and `stars3d-fly` (4000 rows,
  main-thread time, 16.7 ms p99, as every scenario); headless Chromium's
  WebGL is software, so its GPU time is not the phone's - **the frame
  rate needs one look on an iPhone** before 3D becomes the default there.
  `deckmem.py`'s rule applies to the console too: closing `S` disposes
  the geometry, the material and the renderer (a phone keeps few WebGL
  contexts).

### A7. The slices

1. **One layout** (no visible change): `stars3.js` with `starLayout3`
   out of deck.html; `lay3` in `lcars-stars`, the deck reading and
   writing it, the localStorage copy migrated; `starFinish` taking a z.
   Tests: deckboot.js, the behaviour suite on the store.
2. **`S` in 3D**: the chip, three.js on demand, the stars, orbit / pinch
   / pan, tap to select, the card, Open, Fit; the 2D fallback.
   Tests: a Chromium check (WebGL on, the canvas drawn, a tap selects),
   perf scenarios, keyboard, targets, axe.
3. **The tools in 3D**: search and its flight, nearest lines and the
   chain, year, names and constellation sprites, fly to.
4. **Desk and voice**: WASD flight, keys in `KEYS` and the help, the
   voice orders, the manual's page.
5. **The deck**: "step into the chart" from the platform, the same rig
   on the deck's stick and look; the shared layout.
   *As built:* deck.html loads stars3.js and keeps no layout of its own:
   it reads and writes `lay3` in `lcars-stars` (a chart it lays out has
   no constellations, and the console names it with `star3Name` on its
   next opening, the places kept), and moves a kept `lcars.deck.chart3`
   into `lay3` once. Stepping in draws through `starView3` on the
   deck's own renderer (`opts.renderer`: no second WebGL context) while
   the deck's scene is not drawn; ~10 draw calls a frame. The use key is
   a click at the middle (or Enter), a tap where it lands; on nothing at a
   desk it steps out, on a phone the Platform pill does. Leaving the room
   steps out first. `test/deckchart.py` checks it in Chromium at both
   sizes. The same slice moved a phone's flown-to star above its card
   (the view's `setLift`, `star3Lift` in index.html).
6. **The layout faster** (helps 2D as much): a warm start from the kept
   layout (new and moved stars only, ~50 epochs), and the epochs' inner
   loop without `Math.pow` (b = 0.8951: one `exp(b*log d2)` per pull,
   shared between the spring and its strangers) - measured against
   `layout.js`. A layout computed once on the server, the same on every
   device (TODO: "the chart is per device"), is the bigger step; out of
   this design.
   *As built:* the rounds are `starPull` (index.html) and `s3pull`
   (stars3.js), plain functions called a chunk of 1024 springs at a time,
   the strangers' mulberry32 inline on the generator's state (`state()`);
   a cold layout comes out the same as before to the last bit. The cold
   speed-up is node's only: there, inside the generator, each phase's loop
   was compiled on its own and thrown away as the next began (4000 stars
   8.6 s to 6.1 s, 16977 47 s to 36 s, loaded as a script - layout.js's
   `eval` of `var` constants made every read a dynamic lookup and slowed
   both sides ~2.5x). Chromium's V8 never paid that, and its cold layout
   is as before (4000 stars: 2D 4.3 s, 3D 4.7 s; 16977: 26 s, 28 s; ours
   within 5%). `exp(b log d2)` for `Math.pow` was faster in node and ~8%
   slower in Chromium, so d2^b stays `Math.pow`; nor can one exp be shared
   between a spring and its strangers (their d2 are different pairs). The
   gain is the warm start, in Chromium 4000 stars 0.9 s (from 4.3-4.7 s
   cold), 16977 7.5-8 s (from 26-28 s), the kept stars unmoved. Warm:
   `starWarm` (the page) and `chartLay(ids, from)` (the deck) start from
   the kept chart when a catch-up gives up (past 30% new) and it still
   holds half of today's stars: no principal components, only the free
   stars' neighbours searched (the new, the moved, the `loose` placed by
   neighbours since, kept in `lay`/`lay3`), placed by their neighbours,
   then 50 rounds pulling only them; every other star stays exactly where
   it was, and in depth the result is not put through `starBall3` again.
   Re-chart is still from scratch. The deck's step-in also stopped
   throwing a desk out on a near miss: a click within `NEAR_PX` (44 px)
   of a star lets go of the selection, or picks it.

## B. The embedder

### B1. The bake-off

Every model a llama-server (this box's llama.cpp, ggml 0.15.3) on a
scratch port, one slot, `--cache-ram 0`, sent what the indexer sends: 16
texts a request of 800 bytes (half the synth journal's markdown, half
Romanian prose), with each model's own document and query prefixes. The
live service and journal were never touched.

**Speed and memory** (MB are RSS of llama-server):

| model | gguf | threads | entries/s | 17k re-embed | tokens / 800 B (md, ro) | RSS at rest | after a batch | after a long entry |
|---|---|---|---|---|---|---|---|---|
| multilingual-e5-small q8_0 (today) | 126 MB | 1 | 3.35 | 85 min | 253, 218 | 273 | 526 | 730 (468 tokens) |
| multilingual-e5-small q8_0 | 126 MB | **3** | **9.09** | **31 min** | 253, 218 | 272 | 524 | 728 (468 tokens) |
| EmbeddingGemma-300M q8_0 | 318 MB | 3 | 2.21 | 128 min | 240, 248 | 397 | 686 | 1332 (920 tokens) |
| Qwen3-Embedding-0.6B q8_0 | 609 MB | 3 | 0.47 | 602 min | 215, 284 | 805 | 1179 | 1950 (978 tokens) |

- **The free win: `-t 3` alone makes today's indexer 2.7x faster**, and
  the vectors are the same (lowest cosine between the `-t 1` and `-t 3`
  vectors of the sample: 1.0000), so nothing is re-embedded.
- **The memory trap is still there.** RSS grows ~1 MB per input token
  and stays: e5 (250k vocabulary) +455 MB after 468 tokens, Gemma (262k)
  +935 MB after 920, Qwen (151k) ~0.6 MB a token on top of its weights.
  This llama.cpp still reserves a vocabulary-wide logits row per token
  when only embedding. So the 800-byte cap, `-c 512` and exiting when
  idle all stay, whatever the model.

**Neighbour quality**, on a sample written for the test (`corpus.py`):
24 topics of a family journal (sleep, the gym, the car, the server, the
doctor, money...), each three English entries and their three Romanian
translations, 144 in all, among 200 synth entries as distractors; 24
queries, one English and one Romanian per topic for 12 topics. Every
vector put through the server's int8 first.

| model, dim | topic purity of top 5 | translation is the nearest | translation in top 5 | same-language strangers in top 5 | contrast (same topic over background, sd) | background cosine | query top 5 on topic (all / Romanian) |
|---|---|---|---|---|---|---|---|
| e5-small 384 (today) | 0.32 | 0.53 | 0.69 | 0.66 | 0.91 | 0.81 | 0.55 / 0.50 |
| Gemma 768 | 0.43 | **0.85** | 0.95 | 0.55 | 1.58 | 0.33 | **0.68 / 0.65** |
| **Gemma 384** (Matryoshka) | 0.41 | 0.80 | **0.95** | 0.58 | 1.53 | 0.38 | 0.62 / 0.63 |
| Gemma 256 | 0.39 | 0.78 | 0.92 | 0.59 | 1.48 | 0.40 | 0.63 / 0.65 |
| Qwen3 1024 | 0.43 | 0.84 | 0.96 | 0.51 | **2.01** | 0.29 | 0.61 / 0.55 |
| Qwen3 384 (Matryoshka) | **0.44** | 0.84 | 0.96 | **0.48** | 1.88 | 0.31 | 0.63 / 0.53 |

Top-10 agreement between models (the share of an entry's ten nearest two
models have in common): e5 with Gemma 768 0.48, with Qwen 0.41; Gemma
with Qwen 0.51; Gemma 768 with its own 384 cut 0.80, 256 0.73; Qwen 1024
with its 384 cut 0.76. The two new models agree with each other more than
either does with e5, and both disagree with e5 the same way.

**By eye** (`out/byeye.txt`): e5 files a Romanian entry with Romanian
entries. "Am trecut prin bugetul lunii..." finds two Romanian money
entries and a Romanian car one, not its English twin; "Plimbare de seară
în jurul lacului" finds a Romanian hike, a Romanian soup recipe and a
Romanian garden. Gemma 384 puts the English twin first in both ("Went
through the monthly budget...", "Evening walk around the lake..."). A
third of e5's top five are the right topic; two thirds are the same
language on another topic. That is the "Romanian cluster of its own"
ARCHITECTURE.md feared from an English model, half there with e5.

Read with care: 144 entries are a small sample, and close translations
are the easiest case for cross-language matching (the real journal's two
languages are less parallel). The gap is large and the same on every
measure, though, and the numbers come from the vectors as the server
would store them.

### B2. Recommendation

**EmbeddingGemma-300M (q8_0), cut to 384 dimensions**, and in the
meantime **`-t 3` for today's e5**.

- Gemma at 384 matches its own 768 within a few points on every measure,
  and beats e5 on all of them: the translation nearest 80 % of the time
  against 53 %, on topic in the top 5 far more often, Romanian queries
  0.63 against 0.50. Same payload as today.
- Qwen3-0.6B is no better where it matters (Romanian queries are worse),
  and is 4.7x slower than Gemma: 10 hours to re-embed 17k, and 0.8 GB at
  rest before the trap. Not worth it on four cores without a GPU.
- 256 saves a third of the payload for a few points; 384 keeps the
  payload as it is today, so the client sees no change in size.
- Cost: a re-embed of ~2 hours 10 minutes in the background (Nice 19,
  one slot). `GET /embeddings` serves only the configured model's
  vectors, so for those two hours the chart, related and the meaning
  search see only the entries re-embedded so far, growing to all: switch
  at night. Gemma's licence is the
  Gemma Terms of Use, not MIT like e5's: fine for the captain's box; the
  public build ships no model and names whichever is configured.

The `-t 3` change stands alone: no re-embed, no new memory, 2.7x faster.
It is the unit's line only.

### B3. What changes where

**`lcars_embed.h`**

- The prefix rule: `bool e5` becomes a prefix pair chosen by the model's
  name - `e5`: `passage: ` / `query: `; `embeddinggemma`: `title: none |
  text: ` / `task: search result | query: ` (the model card's document
  and query prompts; a later recipe could put the entry's real title in
  place of `none`, untested here); anything else none (Qwen's `Instruct:
  ... Query: ` would go here too).
- **`LCARS_EMBED_DIM`** (new, default 0, meaning the model's own): a
  Matryoshka cut, the first N components kept and renormalised before
  the int8 scaling. It joins the stored key (`model + recipe + dim`), so
  changing it re-embeds the way a model change does. `/embed` cuts the
  same way, or a search compares 768 against 384.
- `EMBED_DEFAULT_MODEL` stays the default for a box with no settings; the
  captain's box sets `LCARS_EMBED_MODEL=embeddinggemma-300m` and
  `LCARS_EMBED_DIM=384` in `~/.env`.
- `EMBED_MAX_DIM` (4096) needs no change: 768 from the service fits, as
  do the arena sizes (16 x 768 floats as JSON is ~280 KB of the 4 MB).
  `EMBED_TEXT_BYTES` stays 800: Gemma tokenizes 800 bytes to ~245 tokens,
  e5 to ~235, and the trap is a megabyte a token for both. Prose only:
  dense text passes 512 in 800 bytes in both (rechecked 2026-11-02 with
  `llama-tokenize`: base64 e5 612, Gemma 571; a table of dates and
  symbols e5 ~460, Gemma ~580; code and URLs 425 and 438), as entry 3914
  did with e5 (544). `EmbedOne` cuts such an entry in the proportion
  llama-server's refusal names and retries, twice at most, then stores it
  with no vector until its next edit; the refusal's words are llama-
  server's, not the model's, so the same guard serves Gemma.
- The comments on e5's crowded cosines (0.81 background here) become a
  note that Gemma's is ~0.38; nothing in the page depends on it, as every
  rule there (`REL_COS_Z`, the meaning search's floor, the topics' mean
  subtraction) is relative to the background.

**`scripts/lcars-embed.service`**

- `-m` the Gemma gguf (`ggml-org/embeddinggemma-300M-GGUF`,
  `embeddinggemma-300M-Q8_0.gguf`, 318 MB, in `~/lcars/resources/`).
- `--pooling mean` dropped (the gguf carries its pooling and the two
  dense layers after it).
- `-t 3` (four cores; one left for the server and the crew).
- `-c 512 -b 512 -ub 512` kept: it caps one entry at 512 tokens, so the
  trap at ~400 + 512 MB.
- `MemoryMax=1200M` (from 800M: Gemma's peak with the cap is ~0.9 GB, and
  the box has 8 GB); exiting after 10 idle minutes kept.

**The star chart's payload**: none at 384 - `/embeddings` stays ~8.5 MB
of JSON, **6.2 MB gzipped**, 6.2 MB in IndexedDB at 17k entries (768
would be 12.3 MB, Qwen's 1024 16.5 MB). Every device fetches the whole
set once after the switch (`starSync` sees another model and starts
over), and its kept chart is laid out again.

## C. Open questions for the captain

1. The renderer: the console's `S` in 3D first (recommended), or the
   deck's platform first?
2. The embedder: Gemma 384 (recommended), and when - it re-embeds for
   ~2 hours, during which the chart and the meaning search hold only the
   entries done so far.
3. `-t 3` for e5 now, on its own? (One line of the unit; no re-embed.)
