#!/usr/bin/env python3
# test/stars3d.py (~40s, no server): the star chart in depth
# (docs/design/star-chart-3d.md, slice 2) in headless Chromium at an
# iPhone's 390x844 with touch, against perf.py's fake API: 3D the default
# where WebGL2 is, three.js and stars3.js loaded on demand, the canvas drawn,
# the chart in depth kept as lay3 and read back on a reopen, a tap selecting
# the star under the finger, the card's Fly ending near it, a pinch coming
# closer and never through the focus, Fit, the chip back to 2D and its
# choice kept, closing disposing the view; and with WebGL2 taken away, the
# flat chart and no chip. Slices 3 and 4 (slice34): constellation colours and
# names, a search lit and framed in 3D, the year, the nearest's lines and
# the walk (Next, Back), the titles near the camera, the desk's keys (W A S D
# Q E, F, 0, 2, 3) and the spoken orders. Slice 5's phone fix: a star flown
# to is drawn above the card that covers a phone's lower half (the lift),
# and at a desk, where the card is to the side, in the middle. The chart in
# time (docs/design/star-chart-time.md, slices 1 and 2: growth()): nothing
# drawn at the clock's start, the count a year in the rows by that day, the
# lit pixels growing, the end the chart off to the byte, no attribute
# written between frames of play, a name hidden before its threshold and
# shown after, the bar, the keys, the voice, a tap pausing, the orbit, AGE,
# the flat prefix, and Close putting today back.
#
#     python3 test/stars3d.py [--rows N] [--shots DIR]
#
# --shots keeps the pictures the report shows: 2D beside 3D, the card, a
# flight's end; the growth's moments (the first month, a year in, today) at
# a phone and a desk, and a clip of each (a play at 4x, webm). The page is a file:// one (perf.py's), so Chromium is started
# with --allow-file-access-from-files: a module import from file:// is
# otherwise refused, where the server's /ui/ is one origin.
import argparse, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
from playwright.sync_api import sync_playwright

ARGS = ["--allow-file-access-from-files", "--enable-unsafe-swiftshader", "--use-angle=swiftshader"]
fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

# the centre of the canvas's lit pixels and how many there are: read in the
# same task as a render, so the drawing buffer is still there to read
LIT = """() => {
  sc.v3.render();
  const cv = document.querySelector('#s3canvas'), gl = cv.getContext('webgl2');
  const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let n = 0;
  for (let i = 0; i < px.length; i += 4) if (px[i] + px[i + 1] + px[i + 2] > 60) n++;
  return n; }"""
# the same, with a sum of every byte: a picture's fingerprint
PIX = """() => {
  sc.v3.render();
  const cv = document.querySelector('#s3canvas'), gl = cv.getContext('webgl2');
  const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
  gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let n = 0, s = 0;
  for (let i = 0; i < px.length; i += 4) { if (px[i] + px[i + 1] + px[i + 2] > 60) n++; s = (s * 31 + px[i] + 7 * px[i + 1] + 13 * px[i + 2]) % 1000000007; }
  return [n, s]; }"""
# rows charted by a day's end (local), the clock's count's truth
BYDAY = """d => { const L = sc.lay; let n = 0;
  for (const id of L.ids) { const e = starEntry(id); if (e && starDayN(localOf(e.created_at_utc)) <= d) n++; }
  return n; }"""


def boot(p, rows, init="", viewport=None):
    browser = p.chromium.launch(headless=True, args=ARGS)
    ctx = (browser.new_context(viewport=viewport, device_scale_factor=1) if viewport else
           browser.new_context(viewport=perf.PHONE, has_touch=True, is_mobile=True, device_scale_factor=2))
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));"
                        % perf.BASE + init)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(perf.PAGE)
    page.wait_for_function("st.all.length >= %d && !st.loading" % len(rows), timeout=120000)
    page.wait_for_timeout(500)
    return browser, page, errs


VOICE = "(t => { const m = vMatch(vWords(t), 0); if (!m) return null; m.cmd.fn(m.arg); return m.cmd.say; })"
SHOWN = "Array.from(document.querySelectorAll('#s3names span')).filter(e => !e.hidden)"


def slice34(page, shots):
    """Slices 3 and 4: the tools in depth, the desk's keys and the voice."""
    ok(page.evaluate("sc.v3.labels") == page.evaluate("sc.lay.labels.length") > 0,
       "the constellations' names are sprites in space, one each")
    ok(page.evaluate("""(() => { const L = sc.lay, c = new Map(); let bad = 0;
         for (let i = 0; i < L.ids.length; i++) if (L.cl[i] >= 0) { const h = star3ClHex(L.cl[i]);
           if (c.has(L.cl[i]) && c.get(L.cl[i]) !== h) bad++; c.set(L.cl[i], h); }
         return !bad && new Set(c.values()).size > 1; })()"""), "the stars are coloured by constellation")
    # a search: 24 lit, the rest dimmed, the flight framing the best and its three nearest
    page.click("#sfit")
    page.fill("#sq", "garden")
    page.press("#sq", "Enter")
    page.wait_for_function("sc.hits && sc.hits.size", timeout=10000)
    page.wait_for_timeout(900)
    r = page.evaluate("""(() => { const L = sc.lay, top = [...sc.hits], b = sc.sel;
      const d2 = i => (L.x[i]-L.x[b])**2 + (L.y[i]-L.y[b])**2 + (L.z[i]-L.z[b])**2;
      const four = [b].concat(top.filter(i => i !== b).sort((i, j) => d2(i) - d2(j)).slice(0, 3));
      const on = four.map(i => sc.v3.project(i)).filter(p => p && p.x >= 0 && p.x <= sc.w && p.y >= 0 && p.y <= sc.h).length;
      return [sc.hits.size, on, sc.v3dim !== null && sc.v3dim.includes(','), sc.v3.flying]; })()""")
    ok(r[0] == 24 and r[1] == 4 and r[2] and not r[3],
       f"a search lights 24, dims the rest, and its flight frames the best and its three nearest in 3D ({r})")
    if shots: page.screenshot(path=str(shots / "5-search.png"))
    page.fill("#sq", "")
    page.dispatch_event("#sq", "input")
    # the year's dimming reaches the view in depth
    page.evaluate("sc.year = starYear(starEntry(sc.lay.ids[0])); starDraw()")
    ok(page.evaluate("sc.v3dim.startsWith(String(sc.year))"), "the year's dimming is drawn in depth")
    page.evaluate("sc.year = 0; starDraw()")
    # the nearest: eight lines from the selected, listed on the card; a walk
    page.evaluate("starSelect(5); star3Fly(5)")
    page.wait_for_timeout(800)
    ok(page.evaluate("sc.v3.lines") == 8 and page.evaluate("document.querySelectorAll('#snear li').length") == 8,
       "the selected star's eight nearest: lines from it, listed on its card")
    first = page.evaluate("sc.sel")
    page.click("#snext")
    page.wait_for_timeout(800)
    a = page.evaluate("[sc.sel, sc.chain.slice(), sc.v3.flying]")
    page.click("#snext")
    page.wait_for_timeout(800)
    b = page.evaluate("[sc.sel, sc.chain.slice(), document.querySelectorAll('#snear li.was').length]")
    ok(a[0] != first and a[1] == [first, a[0]] and b[1] == [first, a[0], b[0]] and b[0] not in (first, a[0]),
       f"Next walks a chain of neighbours star to star ({b[1]}), never back onto one walked")
    if shots: page.screenshot(path=str(shots / "6-chain.png"))
    page.click("#sback")
    page.wait_for_timeout(800)
    ok(page.evaluate("[sc.sel, sc.chain.length]") == [a[0], 2], "Back returns along it")
    # the titles near the camera: at most STAR_NAMES, the selected's hot
    names = page.evaluate(SHOWN + ".map(e => [e.textContent, e.classList.contains('hot')])")
    sel_t = page.evaluate("starTitle(starEntry(sc.lay.ids[sc.sel]))")
    ok(1 < len(names) <= 24 and any(h and sel_t.startswith(t.rstrip('…')) for t, h in names),
       f"titles of the stars near the camera ({len(names)}), the selected's among them, lit")
    if shots: page.screenshot(path=str(shots / "7-titles.png"))
    # none drawn half behind the open card (short 7, Uhura): a title whose
    # span meets it is left out; checked at a few turns of the chart, so some
    # title lands on the card's edge
    under = []
    for turn in range(12):
        # a little turned, and moved so the titles above the card slide down
        # across its top edge (pan: a drag of 14px down)
        page.evaluate("sc.v3.orbit(4, 0); sc.v3.pan(0, 14); sc.v3cam = ''; star3Names()")
        page.wait_for_timeout(120)
        under += page.evaluate("""() => { const c = document.querySelector('#scard').getBoundingClientRect();
          return """ + SHOWN + """.filter(e => { const r = e.getBoundingClientRect();
            return r.left < c.right && c.left < r.right && r.top < c.bottom && c.top < r.bottom; }).map(e => e.textContent); }""")
        if shots and turn == 5: page.screenshot(path=str(shots / "7b-card-edge.png"))
    ok(page.evaluate("document.querySelector('#scard').classList.contains('on')") and not under,
       f"no title meets the open card, the chart turned and moved twelve times ({under})")
    page.evaluate("star3Fit()")
    page.wait_for_timeout(300)
    far = page.evaluate(SHOWN + ".length")
    ok(far <= 1, f"and none from afar but the selected's ({far})")
    # the desk's keys, with the chart focused: W flies along the view, the
    # page's own S A D Q E kept out of it
    page.evaluate("document.querySelector('#s3canvas').focus()")
    f0 = page.evaluate("[sc.v3.focus.x, sc.v3.focus.y, sc.v3.focus.z, sc.v3.rig.dist]")
    for k in "wwasdqe":
        page.keyboard.press(k)
    f1 = page.evaluate("[sc.v3.focus.x, sc.v3.focus.y, sc.v3.focus.z, sc.v3.rig.dist]")
    ok(f1[:3] != f0[:3] and abs(f1[3] - f0[3]) < 1e-6 and page.evaluate("sc.open && !document.querySelector('#chrows')"),
       "W A S D Q E fly the focus, the distance kept, and open nothing of the page's")
    page.keyboard.press("f")
    page.wait_for_timeout(800)
    ok(page.evaluate("Math.hypot(sc.v3.focus.x - sc.lay.x[sc.sel], sc.v3.focus.y - sc.lay.y[sc.sel], sc.v3.focus.z - sc.lay.z[sc.sel]) < 0.01"),
       "F flies to the selected")
    d = page.evaluate("sc.v3.rig.dist")
    page.keyboard.press("0")
    ok(page.evaluate("sc.v3.rig.dist") > d, "0 fits")
    page.keyboard.press("2")
    ok(page.evaluate("!sc.v3 && star3Mode() === '2d'"), "2 lays it flat")
    page.wait_for_function("!sc.job && sc.lay && !sc.lay.z", timeout=60000)
    page.evaluate("document.querySelector('#scanvas').focus()")
    page.keyboard.press("3")
    page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=30000)
    ok(True, "and 3 brings it back in depth")
    # the voice
    said = page.evaluate(VOICE + "('fly to garden')")
    page.wait_for_function("sc.hits && sc.hits.size", timeout=10000)
    page.wait_for_timeout(800)
    ok(said == "fly to {*}" and page.evaluate("sc.q") == "garden" and page.evaluate("sc.sel >= 0"),
       "\u201cfly to garden\u201d searches and flies to the best")
    d = page.evaluate("sc.v3.rig.dist")
    page.evaluate(VOICE + "('closer')")
    d1 = page.evaluate("sc.v3.rig.dist")
    page.evaluate(VOICE + "('farther')")
    ok(d1 < d and page.evaluate("sc.v3.rig.dist") > d1, "\u201ccloser\u201d and \u201cfarther\u201d")
    page.evaluate(VOICE + "('fit the chart')")
    d2 = page.evaluate("sc.v3.rig.dist")
    page.evaluate(VOICE + "('fly to it')")
    page.wait_for_timeout(800)
    ok(page.evaluate("sc.v3.rig.dist") < d2, "\u201cfit the chart\u201d, \u201cfly to it\u201d")
    s0 = page.evaluate("sc.sel")
    page.evaluate(VOICE + "('next star')")
    ok(page.evaluate("sc.sel") != s0 and page.evaluate("sc.chain.length") == 2, "\u201cnext star\u201d walks on")
    page.evaluate(VOICE + "('previous star')")
    ok(page.evaluate("sc.sel") == s0, "\u201cprevious star\u201d walks back")


def growth(page, shots, tag="phone"):
    """The chart in time (star-chart-time.md, slices 1 and 2)."""
    page.fill("#sq", "")
    page.dispatch_event("#sq", "input")
    page.evaluate("star3Fit(); sc.sel = -1; sc.near = []; starCard(-1); starDraw()")
    page.evaluate("document.querySelector('#s3canvas').focus()")
    page.keyboard.press("t")
    ok(page.evaluate("""!!sc.tm && sc.tm.play === beamOk() && document.querySelector('#stime').classList.contains('on')
                        && !document.querySelector('#stbar').hidden && getComputedStyle(document.querySelector('#snote')).display === 'none'
                        && !document.querySelector('#stread').hidden"""),
       "T puts the clock up, playing, TIME on, the bar shown and the readout in the note's place")
    # the frames driven here: swiftshader's compositor at a desk's size
    # gives one a second or so, which is not what is under test
    TICK = "(() => { const t = performance.now(); sc.tm.last = t; starFrameTick(t + 100); return [sc.v3.versions, sc.tm.t]; })()"
    ok(page.evaluate(TICK)[1] > 0, "and it runs")
    # no attribute written between two frames of play
    v0 = page.evaluate(TICK)
    v1 = page.evaluate(TICK)
    ok(v0[0] == v1[0] and v1[1] > v0[1], f"no attribute's version moves between frames of play ({v0[0]})")
    page.evaluate("starTimePlay(false); starTimeSeek(0)")
    n0 = page.evaluate(LIT)
    ok(n0 == 0, f"at the clock's start nothing is drawn ({n0} lit pixels)")
    rd = page.evaluate("document.querySelector('#stread').textContent")
    ok(rd.endswith("0 stars"), f"and the readout counts none ({rd})")
    # a year in (or half the journal's span, if shorter)
    d = page.evaluate("(w => w.d0 + Math.min(365, Math.floor((w.d1 - w.d0) / 2)))(sc.tm.td.w)")
    page.evaluate("d => starTimeSeek(starWarpEnd(sc.tm.td.w, d))", d)
    want = page.evaluate(BYDAY, d)
    got = page.evaluate("[sc.tm.n, document.querySelector('#stread').textContent, starDayS(sc.tm.day)]")
    ok(got[0] == want and got[1].endswith(f"{want:,} stars") and got[2] == page.evaluate("starDayS", d),
       f"a year in the readout is that day and counts the rows written by it ({got[1]}, {want} rows)")
    if shots:
        page.wait_for_timeout(300)
        page.screenshot(path=str(shots / f"g-{tag}-2-year.png"))
    sl = page.evaluate("[document.querySelector('#stscrub').getAttribute('role'), document.querySelector('#stscrub').getAttribute('aria-valuetext')]")
    ok(sl[0] == "slider" and sl[1] == page.evaluate("starTimeText(sc.tm.day, sc.tm.n).join(', ')"),
       f"the scrubber is a slider, its value text the readout's ({sl[1]})")
    lit = []
    for f in (0.2, 0.5, 0.8):
        page.evaluate("f => starTimeSeek(f * STAR_T_PLAY)", f)
        lit.append(page.evaluate(LIT))
    ok(lit[0] < lit[1] < lit[2], f"the lit pixels grow with the clock ({lit})")
    # a name hidden before its constellation's threshold, shown after
    k = page.evaluate("""(() => { const td = sc.tm.td; let best = -1, bt = 0;
      sc.v3labs.forEach((l, k) => { const t = td.tth.get(l.c); if (t > bt && t < STAR_T_PLAY - 1) { bt = t; best = k; } });
      return best; })()""")
    page.evaluate("k => starTimeSeek(sc.tm.td.tth.get(sc.v3labs[k].c) - 0.05)", k)
    a0 = page.evaluate("k => sc.tm.alpha[k]", k)
    page.evaluate("k => starTimeSeek(sc.tm.td.tth.get(sc.v3labs[k].c) + 1)", k)
    a1 = page.evaluate("k => sc.tm.alpha[k]", k)
    ok(k >= 0 and a0 == 0 and a1 == 1, f"a constellation's name is hidden before max(12, a fifth) of its stars and shown after ({a0}, {a1})")
    # the end is the chart off, to the byte
    page.evaluate("starTimeSeek(STAR_T_PLAY)")
    end = page.evaluate(PIX)
    page.evaluate("starTime(false)")
    off = page.evaluate(PIX)
    ok(end == off and off[0] > 200, f"at the end the picture is the chart without the clock ({end} vs {off})")
    ok(page.evaluate("!sc.tm && document.querySelector('#stbar').hidden && !document.querySelector('#stime').classList.contains('on')"),
       "TIME again puts it away")
    # the moments, played: the first month, a year in, today
    page.evaluate("starTime(true); starTimePlay(false)")
    if shots:
        page.evaluate("starTimeSeek(starWarpEnd(sc.tm.td.w, sc.tm.td.w.d0 + 30))")
        page.wait_for_timeout(300)
        page.screenshot(path=str(shots / f"g-{tag}-1-month.png"))
        page.evaluate("starTimeSeek(STAR_T_PLAY)")
        page.wait_for_timeout(300)
        page.screenshot(path=str(shots / f"g-{tag}-3-today.png"))
    if tag != "phone":
        page.evaluate("starTime(false)")
        return
    # the bar
    page.evaluate("starTimeSeek(5)")
    page.click("#stplay")
    ok(page.evaluate("sc.tm.play") and page.evaluate("document.querySelector('#stplay').textContent") == "Pause", "Play plays, and says Pause")
    page.click("#stspeed")
    ok(page.evaluate("sc.tm.speed") == 2 and page.evaluate("document.querySelector('#stspeed').textContent") == "2×", "the speed chip: 1× to 2×")
    page.click("#stloop")
    ok(page.evaluate("!sc.tm.loop && document.querySelector('#stloop').getAttribute('aria-pressed') === 'false'"), "Loop off")
    page.click("#stloop")
    box = page.evaluate("(() => { const r = document.querySelector('#sttrack').getBoundingClientRect(); return [r.left, r.top, r.width]; })()")
    page.mouse.click(box[0] + box[2] * 0.75, box[1] + 2)
    ok(abs(page.evaluate("sc.tm.t / STAR_T_PLAY") - 0.75) < 0.03, "a tap on the scrubber sets the clock there")
    # the keys (the chart focused)
    page.evaluate("starTimePlay(false); document.querySelector('#s3canvas').focus()")
    page.keyboard.press(" ")
    ok(page.evaluate("sc.tm.play"), "space plays")
    page.keyboard.press(" ")
    ok(not page.evaluate("sc.tm.play"), "and pauses")
    dd = page.evaluate("sc.tm.day")
    page.keyboard.press(",")
    d1 = page.evaluate("sc.tm.day")
    page.keyboard.press(".")
    page.keyboard.press(".")
    d2 = page.evaluate("sc.tm.day")
    ok(25 <= dd - d1 <= 31 and 25 <= d2 - dd <= 31 and not page.evaluate("sc.tm.play"), f", and . step a month back and on, paused ({d1 - dd}, {d2 - dd} days)")
    s0 = page.evaluate("sc.tm.speed")
    page.keyboard.press("]")
    s1 = page.evaluate("sc.tm.speed")
    page.keyboard.press("[")
    page.keyboard.press("[")
    ok(s1 > s0 and page.evaluate("sc.tm.speed") < s0, f"] faster, [ slower ({s0}, {s1}, {page.evaluate('sc.tm.speed')})")
    ok(page.evaluate("sc.open && !!sc.tm"), "and none of them reaches the page's own keys")
    # the voice
    page.evaluate(VOICE + "('play')")
    ok(page.evaluate("sc.tm.play"), "\u201cplay\u201d")
    page.evaluate(VOICE + "('pause')")
    ok(not page.evaluate("sc.tm.play"), "\u201cpause\u201d")
    s0 = page.evaluate("sc.tm.speed")
    page.evaluate(VOICE + "('faster')")
    s1 = page.evaluate("sc.tm.speed")
    page.evaluate(VOICE + "('slower')")
    ok(s1 > s0 and page.evaluate("sc.tm.speed") == s0, "\u201cfaster\u201d, \u201cslower\u201d")
    page.evaluate(VOICE + "('loop the chart')")
    l0 = page.evaluate("sc.tm.loop")
    page.evaluate(VOICE + "('loop the chart')")
    dd = page.evaluate("sc.tm.day")
    page.evaluate(VOICE + "('a month back')")
    d1 = page.evaluate("sc.tm.day")
    page.evaluate(VOICE + "('a month on')")
    ok(not l0 and page.evaluate("sc.tm.loop") and 25 <= dd - d1 <= 31 and page.evaluate("sc.tm.day") == dd,
       "\u201cloop the chart\u201d off and on, \u201ca month back\u201d, \u201ca month on\u201d")
    ok(page.evaluate("document.querySelector('#stspeed').getAttribute('aria-label').startsWith(document.querySelector('#stspeed').textContent)"),
       "the speed chip is named by what it shows")
    said = page.evaluate(VOICE + "('stop the clock')")
    ok(said == "stop the clock" and page.evaluate("!sc.tm"), "\u201cstop the clock\u201d puts it away")
    said = page.evaluate(VOICE + "('show me how it grew')")
    ok(said == "show me how it grew" and page.evaluate("!!sc.tm && sc.tm.play"), "\u201cshow me how it grew\u201d brings it back, playing")
    # the orbit while it plays; a touch takes the camera, Fit gives it back
    page.evaluate("starTimeSeek(3)")
    y0 = page.evaluate("sc.v3.rig.yaw")
    for _ in range(5): page.evaluate(TICK)
    y1 = page.evaluate("sc.v3.rig.yaw")
    # the real frames between the driven ones add their own time, never less
    turn = 0.5 * 2 * math.pi / 90
    ok(turn * 0.95 < y1 - y0 < turn * 2.5, f"the chart turns once in 90 s while it plays ({y1 - y0:.4f} rad in 0.5 s of play)")
    # a phone's card is away while it plays; a tap pauses and brings it
    page.evaluate("starSelect(sc.tm.td.order[0])")
    ok(page.evaluate("getComputedStyle(document.querySelector('#scard')).display") == "none", "a phone's card is away while it plays")
    cb = page.evaluate("(() => { const r = document.querySelector('#s3canvas').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
    page.touchscreen.tap(cb[0] + cb[2] / 2, cb[1] + 30)
    page.wait_for_timeout(100)
    ok(page.evaluate("!sc.tm.play && !sc.tm.orbit"), "a tap pauses the clock, and the orbit is the hand's")
    ok(page.evaluate("getComputedStyle(document.querySelector('#scard')).display") != "none" or page.evaluate("sc.sel") < 0,
       "and the card is back")
    page.evaluate("starTimePlay(true)")
    page.click("#sfit")
    ok(page.evaluate("sc.tm.orbit"), "Fit starts the orbit again")
    # AGE: the ramp in depth, off the picture as it was
    page.evaluate("starTime(false); sc.sel = -1; starCard(-1); starDraw()")
    p0 = page.evaluate(PIX)
    page.click("#sage")
    p1 = page.evaluate(PIX)
    ok(page.evaluate("sc.age && document.querySelector('#sage').getAttribute('aria-pressed') === 'true'") and p1 != p0,
       "AGE colours the stars by when they were written")
    if shots:
        page.wait_for_timeout(300)
        page.screenshot(path=str(shots / f"g-{tag}-4-age.png"))
    page.evaluate(VOICE + "('stars by age')")
    ok(not page.evaluate("sc.age") and page.evaluate(PIX) == p0, "\u201cstars by age\u201d again: the constellations' colours, as before")
    # flat: a prefix per group
    page.evaluate("starTime(true)")
    page.click("#sdim button[data-v='2d']")
    page.wait_for_function("!sc.job && sc.lay && !sc.lay.z", timeout=120000)
    ok(page.evaluate("!sc.tm"), "a new chart (here flat) puts the clock down")
    page.keyboard.press("t")
    page.evaluate("starTimePlay(false); starTimeSeek(0); starDraw()")
    ok(page.evaluate("sc.groups.every(g => g.k === 0)"), "flat, at the start every group draws none")
    page.evaluate("starTimeSeek(STAR_T_PLAY / 2); starDraw()")
    half = page.evaluate("[sc.groups.reduce((a, g) => a + g.k, 0), sc.tm.n]")
    ok(half[0] == half[1] > 0, f"halfway the groups' prefixes are the readout's count ({half})")
    page.evaluate("starTimeSeek(STAR_T_PLAY); starDraw()")
    ok(page.evaluate("sc.groups.every(g => g.k === undefined)"), "and at the end the whole chart")
    page.click("#sage")
    ok(page.evaluate("new Set(sc.groups.map(g => g.col)).size === new Set(sc.groups.map(g => g.yr[0])).size"),
       "flat AGE: a group a year, in the ramp's colours")
    page.click("#sage")
    page.click("#sdim button[data-v='3d']")
    page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=60000)
    # Close puts today back
    page.evaluate("starTime(true)")
    page.evaluate("closeOv()")
    page.evaluate("openStars()")
    page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=60000)
    ok(page.evaluate("!sc.tm && document.querySelector('#stbar').hidden"), "Close puts today back: no clock on the next opening")


def clip(p, rows, shots, tag, viewport):
    """A play at 4x, recorded: the report's clip."""
    browser = p.chromium.launch(headless=True, args=ARGS)
    vp = viewport or perf.PHONE
    ctx = browser.new_context(viewport=vp, device_scale_factor=1, record_video_dir=str(shots),
                              record_video_size=vp, has_touch=not viewport, is_mobile=not viewport)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    page = ctx.new_page()
    page.goto(perf.PAGE)
    page.wait_for_function("st.all.length >= %d && !st.loading" % len(rows), timeout=120000)
    page.evaluate("openStars()")
    page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=180000)
    page.evaluate("starTime(true); sc.tm.speed = 4; starTimeChrome()")
    page.wait_for_timeout(9500)
    path = page.video.path()
    ctx.close()
    browser.close()
    pathlib.Path(path).rename(shots / f"g-{tag}-clip.webm")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=int, default=800)
    ap.add_argument("--shots")
    a = ap.parse_args()
    shots = pathlib.Path(a.shots) if a.shots else None
    if shots: shots.mkdir(parents=True, exist_ok=True)
    rows = perf.journal(a.rows)
    with sync_playwright() as p:
        browser, page, errs = boot(p, rows)
        ok(page.evaluate("star3Can()"), "WebGL2 is there (swiftshader)")
        if shots:
            # the flat chart first, for the picture beside the one in depth
            page.evaluate("localStorage.setItem('lcars.stars.mode', '\"2d\"')")
            page.evaluate("openStars()")
            page.wait_for_function("!sc.job && sc.lay && sc.lay.labels.length", timeout=120000)
            page.wait_for_timeout(300)
            page.screenshot(path=str(shots / "1-flat.png"))
            page.evaluate("closeOv()")
            page.evaluate("localStorage.removeItem('lcars.stars.mode'); sc.mode = ''")
        page.evaluate("openStars()")
        ok(page.evaluate("star3Mode()") == "3d", "3D is the default where WebGL2 is")
        ok(page.evaluate("document.querySelector('#sdim button[data-v=\"3d\"]').classList.contains('on')"),
           "the chip says 3D in the frame it opens")
        page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=120000)
        ok(page.evaluate("!!globalThis.lcarsStars3"), "stars3.js loaded on demand")
        ok(page.evaluate("document.querySelector('.gwrap').classList.contains('s3')"), "the view in depth is up")
        n = page.evaluate(LIT)
        ok(n > 200, f"the canvas is drawn ({n} lit pixels)")
        ok(page.evaluate("sc.lay.labels.length > 0 && sc.lay.labels.every(l => typeof l.z === 'number')"),
           "constellations named, clustered in space")
        kept = page.evaluate("""starStore.get('lay3').then(k => k && k.q && [k.q.length, k.ids.length,
                                 k.q.constructor.name, Math.max(...Array.from(k.q).map(Math.abs))])""")
        ok(kept and kept[0] == kept[1] * 3 and kept[2] == "Int16Array" and kept[3] <= 32000,
           f"kept as lay3 in lcars-stars, int16 n*3 ({kept})")
        if shots: page.screenshot(path=str(shots / "2-depth.png"))

        # a tap on a star selects it: the star nearest the middle that is drawn
        box = page.evaluate("(() => { const r = document.querySelector('#s3canvas').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        tgt = page.evaluate("""(() => {
          let best = -1, bd = 1e9, at = null;
          for (let i = 0; i < sc.lay.ids.length; i += 7) {
            const p = sc.v3.project(i); if (!p) continue;
            const d = Math.hypot(p.x - sc.w / 2, p.y - sc.h / 2);
            if (d < bd) { bd = d; best = i; at = p; } }
          return [best, at.x, at.y]; })()""")
        page.touchscreen.tap(box[0] + tgt[1], box[1] + tgt[2])
        page.wait_for_timeout(200)
        sel = page.evaluate("sc.sel")
        d = page.evaluate("i => { const p = sc.v3.project(i), q = sc.v3.project(%d); return Math.hypot(p.x - q.x, p.y - q.y); }" % tgt[0], sel) if sel >= 0 else 99
        ok(sel >= 0 and d <= 22, f"a tap selects the star under the finger (#{sel}, {d:.1f}px from it)")
        ok(page.evaluate("document.querySelector('#scard').classList.contains('on') && !document.querySelector('#sfly').hidden"),
           "the card is up, with Fly")
        if shots: page.screenshot(path=str(shots / "3-card.png"))
        # Fly: the focus on the star, a little off it
        page.click("#sfly")
        page.wait_for_timeout(900)
        f = page.evaluate("""(() => { const i = sc.sel, L = sc.lay, v = sc.v3;
          return [Math.hypot(v.focus.x - L.x[i], v.focus.y - L.y[i], v.focus.z - L.z[i]), v.rig.dist, v.flying]; })()""")
        ok(f[0] < 0.01 and 0 < f[1] < 5 and not f[2], f"Fly ends on the star, a little off it (focus {f[0]:.3f} away, at {f[1]:.2f})")
        # at a phone's size the card covers the chart's lower half: the star
        # flown to is drawn above it (the lift), not at the middle under its edge
        lift = page.evaluate("""(() => { const c = document.querySelector('#scard').getBoundingClientRect(),
          v = document.querySelector('#s3canvas').getBoundingClientRect(), p = sc.v3.project(sc.sel);
          return [p && p.y, c.top - v.top, sc.v3.lift]; })()""")
        ok(lift[0] is not None and lift[0] < lift[1] - 8 and lift[2] > 0,
           f"at a phone's size the star flown to is above its card (at {lift[0]:.0f}px, the card's top {lift[1]:.0f}px, lifted {lift[2]:.0f})")
        if shots: page.screenshot(path=str(shots / "4-flown.png"))
        # a drag orbits
        y0 = page.evaluate("sc.v3.rig.yaw")
        cdp = page.context.new_cdp_session(page)
        # the gestures in the chart's open sky above the card: with the
        # nearest listed on it (slice 4) the card reaches the canvas's middle
        top = page.evaluate("document.querySelector('#scard').getBoundingClientRect().top")
        cx, cy = box[0] + box[2] / 2, box[1] + (min(top, box[1] + box[3]) - box[1]) / 2
        def touch(t, pts):
            cdp.send("Input.dispatchTouchEvent", {"type": t, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(pts)]})
        touch("touchStart", [(cx, cy)])
        for k in range(1, 11): touch("touchMove", [(cx + 8 * k, cy)])
        touch("touchEnd", [])
        page.wait_for_timeout(100)
        ok(abs(page.evaluate("sc.v3.rig.yaw") - y0) > 0.2, "one finger orbits")
        # a pinch outwards comes closer, never through the focus
        d0 = page.evaluate("sc.v3.rig.dist")
        touch("touchStart", [(cx - 20, cy), (cx + 20, cy)])
        for k in range(1, 30): touch("touchMove", [(cx - 20 - 6 * k, cy), (cx + 20 + 6 * k, cy)])
        touch("touchEnd", [])
        d1 = page.evaluate("sc.v3.rig.dist")
        ok(0 < d1 < d0, f"a pinch dollies toward the focus ({d0:.2f} to {d1:.2f})")
        page.evaluate("for (let k = 0; k < 40; k++) sc.v3.dolly(0.5)")
        ok(page.evaluate("sc.v3.rig.dist > 0"), "and never through it")
        page.click("#sfit")
        ok(page.evaluate("sc.v3.rig.dist") > d1, "Fit frames the whole cloud again")
        # the chip back to 2D, the choice kept
        page.click("#sdim button[data-v='2d']")
        ok(page.evaluate("!sc.v3 && !document.querySelector('.gwrap').classList.contains('s3')"),
           "the chip back to 2D takes the view in depth down at once")
        page.wait_for_function("!sc.job && sc.lay && !sc.lay.z", timeout=120000)
        ok(page.evaluate("localStorage.getItem('lcars.stars.mode')") == '"2d"', "and the choice is kept")
        page.click("#sdim button[data-v='3d']")
        page.wait_for_function("sc.v3 && sc.lay && sc.lay.z", timeout=30000)
        ok(page.evaluate("!sc.job"), "3D again reads the kept lay3, nothing laid out")
        slice34(page, shots)
        growth(page, shots)
        page.evaluate("window.__lost = 0; document.querySelector('#s3canvas').addEventListener('webglcontextlost', () => __lost++)")
        page.evaluate("closeOv()")
        ok(page.evaluate("sc.v3 === null"), "closing S disposes the view")
        ok(not errs, "no page errors" + ("" if not errs else ": " + "; ".join(errs[:3])))
        browser.close()

        # a desk: the card sits to the side of the middle, and moves nothing
        browser, page, errs = boot(p, rows, viewport=perf.DESKTOP)
        page.evaluate("openStars()")
        page.wait_for_function("sc.v3 && sc.lay && sc.lay.z && !sc.job", timeout=120000)
        page.evaluate("starSelect(5); star3Fly(5)")
        page.wait_for_timeout(900)
        ok(page.evaluate("document.querySelector('#scard').classList.contains('on') && sc.v3.lift === 0"),
           "at a desk the card lifts nothing: the star flown to is in the middle")
        growth(page, shots, "desk")
        ok(not errs, "no page errors at a desk")
        browser.close()

        # no WebGL2: flat, no chip
        browser, page, errs = boot(p, rows, "delete window.WebGL2RenderingContext;")
        page.evaluate("openStars()")
        page.wait_for_function("!sc.job && sc.lay && sc.lay.labels.length", timeout=120000)
        ok(page.evaluate("!sc.v3 && !sc.lay.z && document.querySelector('#sdim').hidden"),
           "with no WebGL2 the chart is flat and the chip is not offered")
        ok(not errs, "no page errors there either")
        browser.close()
        if shots:
            clip(p, rows, shots, "phone", None)
            clip(p, rows, shots, "desk", perf.DESKTOP)
    print("PASS" if not fails else f"FAIL: {len(fails)}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
