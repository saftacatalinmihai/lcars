# The hype video

The captain's order of 1 December 2026, through Number One (room
videos): a quick hype video of the whole app, to bring in users. This
note is the writer's part, the script: the beats, the shots, the words
on screen and the cuts. Lt. Kim builds it (Remotion in `video/explainer`,
as the explainer, the shorts and "We Rise" are), after the explainer's
refresh. Nothing here is code, and nothing is filmed, generated or
published from it yet.

## 1. The brief

- **Length and frame.** 45-60 s (61.0 s as edited, section 2). A 16:9 cut, 1920x1080, for the README
  and the landing page, and a 9:16 cut, 1080x1920, for social
  (section 5). 30 fps.
- **Picture.** Real app footage, after a short cinematic opener made with
  Higgsfield: a few shots, about 6-8 s in all, at most 150 credits
  (section 6).
- **Sound.** "Optimistic Discovery", the captain's instrumental under the
  explainer and the shorts (Suno Pro, cleared for commercial use:
  explainer-video.md 7d), cut to a minute on whole phrases (section 2).
  No narrator (section 7). (The script's first version was timed to a new
  track, "LCARS: All Hands"; the captain's correction of 1 December put it
  back to this one.)
- **The pitch** (the captain's standing rule): LCARS is a starship
  computer for one person, run by a crew that lives inside it: Number
  One, the engineers with their ranks and rooms, the receptionist you
  call. Never "AI wrote the code". The goal: a visitor wants to try the
  demo or star the repo.
- **Nothing private on screen.** The made-up journals only, as in the
  shorts (shorts.md, "Screens"): `lcars-ui/test/shots.py`'s rows, the
  made-up crew of `site/manual/shots_crew.py`, `stars_journal.py`'s
  chart, and `deck.html?demo` / the public demo's build for the deck. The
  public release's leak rules hold (open-source.md and the export's
  audit): no name, place or row of the captain's, no box path, host or
  address. In the terminal shot, a scratch HOME and a plain prompt
  (`$`), never the box's user or host name.

## 2. The track, its grid and the edit

`media/music/optimistic-discovery-7fb609a0.wav` in the media store,
`video/explainer/music.py`'s default (`SRC`), 179.7 s.

Measured with `video/explainer/mv_analyze.py audio` on 1 December
(its `audio.json` in the writer's research folder,
`research/jake-c38/hype-od/`): **147.15 bpm** (explainer-video.md 7d
has 147.7, from ffmpeg), a beat every 0.408 s, a bar every 1.631 s, the
first downbeat at 0.04 s, the phase by the low end and the chord changes;
111 bars. A phrase is four bars (6.52 s), starting on bars 1, 5, 9, …

What the low band says, bar by bar: the quiet swell and a light intro
(bars 1-20, 0-32.7 s); **the drop at bar 21 (32.66 s)**, the band
doubling, and the full groove from there to bar 53 (86 s); a breakdown
(bars 54-65), the full band again, its peak at bars 93-98 (150-160 s),
a dip (bars 99-100), then the ending: **a hit at bar 106 (171.30 s)**,
the last chord from bar 109 (176.2 s), silence at 178.1 s.

**Superseded for the sound by section 10** (3 December): the cuts now lay
one wav, variant a (the swell, a join at E3 into the riser, a second at
E31 into the ending's lead-in); the
pictures' bars below are unchanged. What follows is the first edit, kept
for its bars.

**The edit: three pieces, joined on phrase starts** (as `musicPlan` in
`Music.tsx` joins: on a downbeat, a 120 ms crossfade), 61.0 s:

| piece | source bars | source (s) | in the edit (s) | what it is |
|---|---|---|---|---|
| A | 1-4 | 0.00-6.57 | 0.00-6.57 | the quiet swell and the intro's first phrase: the opener |
| B | 21-48 | 32.66-78.33 | 6.57-52.23 | the drop, then seven phrases of the full groove: the drop lands on the opener's end |
| C | 105-end | 169.67-178.1 | 52.23-60.67 | the ending's last phrase: a bar, the hit (bar 106) for the end card, the last chord to silence |

The video ends at 61.0 s, a few frames of black after the silence. The
two joins: A to B, from the intro's fifth bar to the drop (the jump *is*
the big hit); B to C, from a full bar into the ending's own phrase (the
cut to shot 20, on black, hides it). `musicPlan` makes one jump today;
this plan has two, so Kim either extends it to a list of pieces or
renders the edit to one wav first (ffmpeg's `atrim` and `acrossfade`)
and gives the composition that.

The edit's bars, as used below (E1-E38, time of each bar's one in the
edit; E1-E4 are source bars 1-4, E5-E32 source bars 21-48, E33-E38
source bars 105-110):

| bar | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | E9 | E10 | E11 | E12 | E13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s | 0.00 | 1.67 | 3.31 | 4.94 | 6.57 | 8.20 | 9.83 | 11.46 | 13.09 | 14.72 | 16.35 | 17.98 | 19.62 |

| bar | E14 | E15 | E16 | E17 | E18 | E19 | E20 | E21 | E22 | E23 | E24 | E25 | E26 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s | 21.25 | 22.88 | 24.51 | 26.14 | 27.77 | 29.40 | 31.03 | 32.66 | 34.29 | 35.93 | 37.56 | 39.19 | 40.82 |

| bar | E27 | E28 | E29 | E30 | E31 | E32 | E33 | E34 | E35 | E36 | E37 | E38 | silence | end |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| s | 42.45 | 44.08 | 45.71 | 47.34 | 48.97 | 50.60 | 52.23 | 53.86 | 55.50 | 57.13 | 58.76 | 60.39 | 60.67 | 61.0 |

**Two anchors to confirm by ear** before the cut is locked (the grid is
a fit, and a downbeat's phase is never sure: music-video.md, section 1):
the drop at source 32.66 s, where the opener ends, and the ending's hit
at source 171.30 s, where the end card lands. If the ear puts either
elsewhere, move that join with it (`mv_analyze.py audio ... --downbeat
T`); the beat sheet is in the edit's bars, the seconds follow.

## 3. The moments, ranked

What sells fastest, by the shorts' numbers (Number One's day-3 report of
13 November: the crew angle leads; One binary was the most watched
single short) and by what no other journal shows at a glance:

1. **The 3D deck, the bridge and the crew**: a ship you walk; the
   cinematic opener lands on it.
2. **The crew at work**: an order to Number One, an engineer's report, a
   deploy landing.
3. **A call to the receptionist**: you talk, it writes, with an Undo.
4. **The 3D star chart**: every entry a star, the chart growing in time.
5. **One binary, self-hosted, open source**: the reason to star it.
6. **Capture by voice**: one sentence, one entry.
7. **Secret entries**: encrypted in the browser.
8. **The planner**: the year on one screen.
9. **The reader and the editor**: the plainest, so the shortest.

The cut follows the ranking where the story allows: the ship and its
crew first (1-3), the journal as stars (4) to say what the ship is
*for*, then the journal's own features as a fast run on the groove
(6-9), then the install (5), then the end card. One binary goes
last because it is the bridge to the call to action: "this runs on your
server, here it is".

## 4. The beat sheet (16:9)

Every cut is on a downbeat (or a beat, where it says). On-screen text:
the console's `--disp` face (Antonio), upper case, big (about 120 px at
1080p, one line, at most five words), `--txt` on a black plate with the
orange elbow (explainer-video.md, section 2), slammed in on the cut and
out on the next one. A label in **bold** is on screen as written; a
phrase in quotes is said after "computer,", each checked on 1 December
against `VCMDS` in `lcars-ui/index.html` and the manual
(`site/manual/pages/`). Every app shot is filmed as the shorts are
(`film_console.py` for the console at desk size, `film.desk`;
`film.py` for the deck), with the shorts' stand-ins where a feature needs
the server (the crew, the call, the voice). "Clip of short N" means the
same steps as that short, filmed again at desk size for 16:9.

| # | bars | time (s) | shot | from | on screen | the cut |
|---|---|---|---|---|---|---|
| 1 | E1-E2 | 0.00-3.31 | A starship alone in the dark, drifting past a planet's night side | Higgsfield, prompt A (section 6) | - | in from black, on the swell |
| 2 | E3 | 3.31-4.94 | Its bridge, one console waking, panels lighting in amber, lilac and blue | Higgsfield, prompt B | A STARSHIP COMPUTER | on E3 |
| 3 | E4 | 4.94-6.57 | A push into one glowing panel until it fills the frame, flaring white | Higgsfield, prompt C | FOR ONE PERSON. | on E4 |
| 4 | E5 | 6.57-8.20 | The real deck: walking onto the Main bridge (`bridge-in`, the shorts' quicker path) out of the white | `film.py`, `deck.html?demo` | **LCARS** (the wordmark, large) | white flash, 2 frames, on the drop |
| 5 | E6-E7 | 8.20-11.46 | Down the starboard side past the officers at their stations (`bridge-tour`) | `film.py` | RUN BY A CREW | on E6 |
| 6 | E8-E9 | 11.46-14.72 | **Chats**, Number One's conversation: said "computer, number one, the week view should show each day's tasks as dots"; his answer "Aye, Captain. A room for it: Calendar week view. Chief Reyes has the seat and takes it" | clip of short 1 (`film.crew`, shots_crew.py's crew, the order's words at the foot) | GIVE AN ORDER | on E8; his answer on screen by E9 (the order's words cut in already half said if need be) |
| 7 | E10-E11 | 14.72-17.98 | Chief Reyes's conversation: **⋯**, **Deploy**, **Deploy**; the steps run; "deployed reyes-c12 as 1.4.3: 6 files" lands on E11's one | clip of short 2 (`film.crew`, `film.eng`; no real deploy) | THE CREW SHIPS IT | on E10; speed the steps' middle (2x at most) so "deployed" meets E11 |
| 8 | E12-E14 | 17.98-22.88 | Tap **Receptionist**: the bar at the foot, **listening**. Said: "make a task to call the plumber on Friday". The bar: "writing…", then the entry with **Undo**; the task at the top of the list | clip of short 45, its second request (the stood-in call, `film.call`) | E12: JUST CALL IT; E14: IT WRITES. YOU UNDO. | on E12; the task lands on E14 |
| 9 | E15-E17 | 22.88-27.77 | **Stars** in **3D** with **Age** on, then **Time** ("computer, show me how it grew"): the chart filling from the first entry, turning | clip of short 31 at 16:9 (its `31-the-chart-in-time-wide.json`), played from its middle, sped 2x | EVERY ENTRY, A STAR | on E15 |
| 10 | E18-E19 | 27.77-31.03 | Tap **Voice**, said "computer, capture called the garage, Friday": the row at the top of the list | new: one `say` step (`capture {…}`, `voiceCapture`), the recogniser stood in as short 3's | SAY IT. IT'S WRITTEN. | on E18; the row lands on E19 |
| 11 | E20 | 31.03-32.66 | The reader: "HTTP arena sizing notes" open, its text | new, shots.py's row, opened in `film.before` | READ | on E20 |
| 12 | E21 | 32.66-34.29 | **Edit**, a line typed, the chip **● Editing** turning **✓ Saved** | new, the same row | WRITE | on E21; "✓ Saved" on its fourth beat |
| 13 | E22-E23 | 34.29-37.56 | "computer, the planner": **Quarter**, then tap **Year**: the five blocks, the amber line today | clip of short 41 (its five spans) | THE YEAR, PLANNED | on E22; **Year** tapped on E23's one |
| 14 | E24-E25 | 37.56-40.82 | The row "▮ Classified" in the list; tap it, **Unlock**, the password typed (dots), the dialog's **Unlock**: the text back | clip of short 5 (a made-up password set in `film.before`) | ONLY YOU CAN READ IT | on E24; the text back on E25's one |
| 15 | E26 | 40.82-42.45 | A terminal: `./lcars init ~/journal`, its answer | clip of short 30 (the latest release's tarball, a scratch HOME, `$` prompt) | ONE BINARY | on E26 |
| 16 | E27 | 42.45-44.08 | `./lcars --data ~/journal --port 8080`, the start log | the same | YOUR SERVER | on E27 |
| 17 | E28 | 44.08-45.71 | The console at that address: **Connect**, the empty journal, the version beside **LCARS** | the same | YOUR DATA | on E28 |
| 18 | E29-E31 | 45.71-50.60 | The deck again: a step to the bridge's starboard station, its console opening an entry ("The layout pass, finally") | `film.py` `station`, `film.static` (short 4's) | THE SHIP IS YOUR JOURNAL | on E29 |
| 19 | E32 | 50.60-52.23 | Four flashes, one a beat: the chart, Number One's answer, the planner's year, the bridge | frames of shots 9, 6, 13, 5 | - | on each beat |
| 20 | E33 | 52.23-53.86 | Black; the **LCARS** wordmark fades up small, centred | Remotion | OPEN SOURCE. | on E33 (the join into the ending, under black) |
| 21 | E34-end | 53.86-61.0 | The end card (below) | Remotion | the card | slammed in on the ending's hit, held through the last chord to the end |

**The end card** (section 2's frame, black, the elbow): large, **LCARS**;
under it "A starship computer for one person."; then two lines a viewer
can type, mono, `--amber`:

    Try the demo   public.mihai-safta.dev/lcars-demo/index.html
    Star it        github.com/saftacatalinmihai/lcars

and small, `--dim`: "Open source. One binary. On your own server." and
"Music: made with Suno." The demo's address is `DEMO` in
`video/explainer/src/numbers.ts`, as the shorts' cards have it (https
left off on screen; the README and the landing page link it whole).
"On your own server" is there because the crew, the call and the voice
shown need the server (the demo answers those with a note:
demo-static.md, "What is off").

The licence is settled: "Optimistic Discovery" was made under the
captain's Suno Pro plan and is cleared for commercial use, the landing
page's explainer already carries it (explainer-video.md 7d); the credit
line is the explainer's.

## 5. The 9:16 cut

Same track, same cuts, same text (set at the top third, above the
picture's middle, at about 110 px so five words fit 1080 wide). Most
beats already have an upright clip: the shorts were filmed at a phone's
size, so the 9:16 cut takes their clips as rendered (the clip, not the
short's frame and captions).

| # | 9:16 |
|---|---|
| 1-3 | The Higgsfield shots cropped to their centre (the prompts keep the subject in the middle third). A crop of a 1080p frame is 608 px wide upscaled 1.8x: the stylised look (section 6) takes that; if it reads soft, Higgsfield's reframe on shot 1 alone, inside the budget |
| 4-5 | Short 4's upright bridge walk (`film.py --short`) |
| 6 | Short 1's clip |
| 7 | Short 2's clip |
| 8 | Short 45's clip, its second request |
| 9 | Short 31's upright clip |
| 10 | Refilmed at 390x844 (the phone's capture: the order's words at the foot) |
| 11-12 | Refilmed at 390x844: the reader, then **Edit** in the phone's editor bar |
| 13 | Short 41's clip (**Year**) |
| 14 | Short 5's clip |
| 15-17 | The 16:9 terminal cropped to its left 60%, the font made large for it (the terminal panel's type scaled up for the upright cut); 17 is short 30's console at the phone's crop |
| 18 | Short 4's upright station shot |
| 19 | Frames of the upright clips above |
| 20-21 | The end card laid out upright: the wordmark, the line, the two links on two lines each |

## 6. The Higgsfield opener

**Stylised, not photoreal.** The real footage after it is flat LCARS
panels and a low-poly deck: a photoreal ship would make the first app
frame a step down, where a graphic look in the console's own palette
makes the white flash into the bridge one world. It also hides a
diffusion model's artefacts in 2-second shots, and survives the 9:16
crop's upscale.

Three shots, the skill's default video model (Seedance), each at its
shortest length and trimmed. **Price every request first**
(`higgsfield generate cost` with the real parameters, as
deck-pipeline.md does) and keep a tally against the 150: three
generations and one retake. If the four do not fit, shot C is dropped and
B runs to the white flash with a push in of Kim's own in Remotion.

Rules for all three: an original ship and room, not any franchise's (no
named ship, no insignia, no studio's design in the prompt); no text or
lettering (a model's letters come out as nonsense); no human faces;
the subject in the middle third, for the 9:16 crop.

- **A, the ship (3.3 s, over the swell):** "Deep space. A small original starship of
  clean angular design, a matte charcoal hull with warm amber running
  lights, drifts slowly past the night side of a planet, rim-lit by a
  distant star. A slow camera dolly alongside it. Stylised cinematic
  illustration, graphic flat shading, a limited palette of black, amber
  orange, soft lilac and pale blue, fine film grain, anamorphic lens
  flare. The ship in the centre third of the frame. No text, no logos,
  no insignia."
- **B, the console wakes (1.6 s):** "Inside the same small starship, a
  quiet dark bridge built for one person: a single curved console. Its
  panels light up one after another as if waking, flat blocks with
  rounded ends in amber orange, lilac and pale blue against black. A slow
  push in. Stylised cinematic illustration, graphic flat shading, the
  same limited palette, fine film grain. The console centred. No
  people, no readable text, no logos."
- **C, into the light (1.6 s):** "A fast push in toward one glowing amber
  panel of the same console until it fills the frame and flares to pure
  white. Stylised, graphic flat shading, amber and black, fine film
  grain. Centred. No text."

## 7. A spoken line, or text only

**Text only. No narrator, no ship's voice over the cut.** Most feeds
play muted, so the text has to carry it anyway; at 147 bpm one spoken
line needs two bars of the music ducked, and the only places one would
go (the opener's drop, or the end card's hit) are where the edit hits
hardest. The
receptionist's beat stays silent too, its words shown as the page draws
them on the bar: the film's call speaks with a stand-in Aura voice, not
the real receptionist's, so hearing it would misrepresent the feature.
With no synthetic voice, the end card needs no synthetic-voice notice.

If the captain wants one line all the same: "Computer." in the ship's
voice (Aura-2 athena, the shorts') on the white flash of shot 4, the
music not ducked: a single word, the wake word, and the one thing every
voice short says.

## 8. For the build

- The beat sheet is in the edit's bars: Kim's timeline places every cut
  on the analysed grid (`audio.json`'s `downbeats`, `beats`, mapped
  through section 2's three pieces), as `timeline.ts` does for "We
  Rise", so a moved anchor (section 2) moves everything after it.
- The edit is the composition's music: section 2's pieces, its level as
  the explainer's title and end cards (no voice to duck under), and
  `render.sh`'s loudnorm to -14 LUFS.
- The new filming: shots 10, 11 and 12 (desk and phone); the desk-size
  clips of shorts 1, 2, 5, 41 and 45; the deck's bridge at 16:9 (the
  explainer's bridge film may serve). The rest are existing clips.
- Delivery as the explainer's (`deliver.sh`): 1080p and 720p, a poster
  (shot 9, the chart mid-play), published with `scripts/report.py`, never
  committed. Posting and the landing page's swap are the captain's.

## 9. The recut (Uhura's fresh review, 2 December)

Number One's order of 2 December, after Uhura's blind review of the two
public cuts (RECUT: 9 blockers, 13 should-fixes; her file is in her
research folder, `hype-fresh-review.md`). The track, the 61 s grid and the
beat order stay; what changed:

- **One journal, one build.** Every console film seeds
  `video/explainer/hype/journal.json` (`film.journal`): two dozen made-up
  rows over three weeks, each with its own first line, where shots.py's
  rows all ended in "DOING water the plants". The page filmed is the
  0.434.10 release's (`LCARS_FILM_UI`, a `git archive` of its commit: the
  same page as main's but for `APP_VERSION`), the version the install's
  terminal shows, so the minute has one version on screen. Each beat's
  16:9 and 9:16 films come from one props file's steps (`hype-*-wide` and
  `-phone`), the deploy's "1.4.3" in both.
- **The shots.** Number One's answer in plain words, nothing said after
  it. The call: the toast's copy of Undo kept off (the bar's line holds
  the write and its Undo), the Undo tapped and the row taken back: two
  cuts, the call to its write (E12-E14) and the Undo (E14-E15). The
  capture: "capture ran 8 km", no "computer," (the bar says no wake word
  is needed), short enough for the phone's bar to show whole, its toast kept
  off the list; three bars from the Voice tap (E17-E20). The chart: Age on,
  then Time at 2x, the camera brought closer (`starZoom`: fitted, the
  points were 2 px on black), two bars (E15-E17) of its fuller half. The
  planner opened on last month's first (below). The install: the console
  over three entries written to the new journal before the page opens, no
  tap after Connect; the cut leaves the server's log before its "off"
  lines. The station: the demo's reading list in the console, the entry
  waited for before the film goes on, the sheet's carry pills out of
  sight (`film.py`), filmed at 1920x1080 and 1080x1920 at 30 fps.
- **The 9:16 frame.** Words inside the feeds' safe zone (y 16-78%, x
  8-84%): over the console from 16% down in a 500 px band, over the deck
  and the opener with their foot at 78%. The desk and terminal films in a
  card inside the same sides as the phone films. The opener's ship, wider
  than a 9:16 crop, panned tail to nose.
- **The edit.** The opener conformed to 30 fps (ffmpeg's `minterpolate`,
  `opener-a30.mp4`) and up from black over 0.35 s; a warm dissolve from
  the panel into the bridge in place of the two white frames; the beats'
  sequences premounted, so no clip shows a black first frame; the words
  whole on a cut's first frame; the flashes moving; the black "open
  source" card merged into the end card (the elbow drawn on at E33, the
  line and the links on the hit, E34).
- **Shots B and C regenerated** (Number One's go, 2 December; Uhura's
  10): the first round's flat, rounded "cushion" panels read as a toy
  beside the ship and the deck. Seedance 2.5, 720p, 4 s, no audio, 28
  credits each, first takes kept (56 credits, no retake; balance 481.92
  to 425.92; the ledger is the engineer's research notes, `hype/ledger.tsv`).
  The prompts ask for a console's own geometry: B, "rows of fine
  segmented light bars, thin strips with rounded ends and small
  rectangular keys wake one after another ... beneath dark reflective
  glass ... never large cushions", lit "like a ship passing a planet's
  night side" (it came back with the planet's limb behind the console);
  C, a fast push into one amber bar of the same console until it fills
  the frame and blooms. Both conformed to 30 fps as A was
  (`opener-b30.mp4`, `opener-c30.mp4`: `minterpolate=fps=30:mi_mode=mci:
  mc_mode=aobmc:me_mode=bidir:vsbmc=1`, x264 crf 14).
- **Left as it was.** The music's ending: the track has no other. Its
  own ending is bar 108's thinning into bar 109's held chord (176.2 s),
  decaying to silence by 178.1 s, which piece C already lands on E37 and
  its tail by 60.67 s; per bar, the onsets fall from 0.35 (the groove) to
  0.23 and 0.14 there. A splice a bar later ends it at 58.7 s with two
  seconds of silence on the card, a bar earlier cuts the tail. The demo's
  address keeps `/index.html`: `/lcars-demo/` answers 404 (the bucket
  serves no index), and a rule for it is the captain's.

**The planner's missing month (a bug, reported, not fixed here).** At
Quarter, the axis names the view's left edge and drops any month's first
within the view's first 20% (`planChartHtml`'s `top` filter), so on the 1st
to about the 15th of a month the planner's home (today a sixth in) shows
no name over that month's weeks: on 2 December, NOV 2026 then 6 13 20 27
with no DEC. The films open the planner on last month's first.

## 10. The music's joins (the captain's note, 3 December)

"The only thing I don't like is the discontinuities in the background
music." Measured with `video/explainer/hype_joins.py measure` (chroma,
the drums' sixteenths, level, and the hats' eighth-note phase):

- **The groove is slower than the grid.** Section 2's 147.15 bpm holds for
  the intro's start and the track's last third (bars 93-110, the hats on
  the grid's eighths within 15 ms), but from the drop to bar 56 a bar is
  1.651 s (145.36 bpm: each four-bar phrase matched to the next repeats
  every 6.60 s; the drop's downbeat at 32.62 s). By bar 49 the grid is
  0.525 s, 1.3 beats, early.
- **B to C (52.23 s): a short bar.** B was cut at the grid's 78.33 s,
  inside bar 48's drum fill: a bar of 2.7 beats, then the ending's
  downbeat. The chord moves G to B-flat with a 0.7 chroma match where a
  bar line here has 0.9, and the hats' phase jumps 110 ms.
- **A to B (6.57 s): a key change and no build.** The intro's fifth bar
  (around D and F) into the drop (E): a 0.36 chroma match against a bar
  line's 0.90, +3.3 dB where the track rises 0.6 dB there, and the drop's
  own two-bar riser (bars 19-20) skipped; the 120 ms fade-in softens its
  attack, and both fades are linear (a 6 dB hole at their middle).
- **Under the picture**, the groove drifts against the edit's grid (the
  hats' phase wanders 200 ms over B), so the later cuts land off the beat.

`hype_joins.py render DIR` makes the variants (its `VARIANTS`): the
groove brought to 147.15 bpm (rubberband, pitch kept, 1.2 %), so its
bars meet the picture's and the ending's on the beat, and equal-power
fades of half a bar to a bar centred on the seam's downbeat:

| variant | joins (edit s) | what |
|---|---|---|
| live | 6.57, 52.23 | the live cut rebuilt, for comparison |
| a | 3.31 (E3), 48.98 (E31) | the intro's bar 3 into the riser's bar 19, so the drop comes from its own build; the groove's bar 47 into the ending's lead-in, bar 103 |
| b | 48.98 (E31) | one join: the opener is the riser (bars 17-20) up from silence, running into the drop; then as a |
| b2 | 39.19 (E25) | b's opener; the groove's bar 41 into the peak's bar 97 (the best match in the track), then the peak, a two-bar dip under E27-E28, the lead-in and the ending |

The picture is unchanged in every one.

**a is the music** (the captain's pick, 3 December: "go with Kim's pick:
a"). It keeps the quiet swell under the opener, where b and b2 open on
the riser, cold; its first join sits on the picture's cut at E3 and
hands over to the drop's own two-bar riser, and its second goes into the
ending's lead-in (bars 103-104), so the drop and the end card's hit both
arrive the way the track brings them, with no dip mid-film. Uhura's
listening test (research/uhura-a1/hype-music-joins.md) had ranked b2
first (no seam heard anywhere, the dip sitting naturally under One
binary / Your server), then b, then a; b2 was 0.435.4's music, on R2 as
`lcars-landing/hype-170e0ef4.mp4` and `hype-tall-c623d07f.mp4`.

`hype_joins.py bed` writes the chosen variant (`BED`) to
`public/music/hype-bed.wav`, and `Hype.tsx` lays that one wav from the
first frame in both cuts, the three pieces and their 120 ms fades gone.
The renders of 3 December with a, against 0.435.4's: the 16:9 every
frame equal (ffmpeg's PSNR infinite over all 1830 frames); the 9:16
equal but for 25 frames, 51.03-51.83 s, inside the filmed phone clip
(Number One's chat, standing still), at most 14 levels in 255 on 0.5 %
of the pixels (PSNR 73.5 dB at its lowest), the same in two renders of
a, its cause not found (the music has no way into the picture);
blackdetect the same in both (the first 0.07 s of the 16:9, 0.17 s of
the 9:16); the sound a to within 0.999 correlation at 0 ms in each;
loudnorm's -14.0 LUFS and -2.6 dBFS peak. On R2: `lcars-landing/
hype-70da5b7d.mp4` and `hype-tall-7888c5ad.mp4`, the README's links. The
posters are byte for byte the old ones (`hype-poster-669c8647.jpg`,
`hype-tall-poster-6898fbe6.jpg`, the frame at 26.2 s), kept.
