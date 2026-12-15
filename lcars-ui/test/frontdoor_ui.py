#!/usr/bin/env python3
"""The front door's bar (index.html's "the front door" block,
docs/design/front-door.md, slice 2) in headless Chromium at a phone
(393x852, touch) and a desk (1280x800), against perf.py's fake API:

  1. the vendored SDK (vendor/elevenlabs-client-1.36.0.js) loads under the
     page's CSP and offers Conversation.startSession; no CSP violation, no
     page error, nothing fetched from a CDN;
  2. then a stand-in SDK drives the call: the bar up in the tap's frame
     (Z at the desk, the voice order's function on the phone), connecting,
     listening, a tool's line, speaking, End call, the cost after it, a
     failure with Retry; every tool request to the server with
     X-LCARS-Via: front-door; the bar inside the screen, its buttons and
     select 44px tall on the phone, the toast lifted clear of it;
  3. R1 (receptionist-console.md): an entry opened by words, a line and
     done put into it, held unsaved past autosave with the strip over the
     text, entry_save refused before his yes and saved after it, the
     strip's Save tap, entry_close; the strip inside the screen, its Save
     and Undo 44px tall on the phone.
  4. R3, the deck: deck.html?demo served as files, the console in its
     frame given the deck's orders at its load; the tools as the agent
     calls them there (fdoorTools in the frame: the demo has no token for
     a call) - screen_read with the console sheet shut is the deck alone,
     a deck order run by console_order moves the deck, the architect a
     Run button only, go_to raising the console sheet with the month in
     it, screen_read then both; the sheet inside the screen.

    python3 test/frontdoor_ui.py [--shots DIR]

No server, no microphone: what a real call does (WebRTC, the agent, the
voice) is the captain's first call to check.
"""
import functools
import http.server
import json
import re
import threading
import time
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

fails = []


def ok(c, msg):
    print(("  ok   " if c else "  FAIL ") + msg)
    if not c:
        fails.append(msg)


SHOTS = None
if "--shots" in sys.argv:
    SHOTS = pathlib.Path(sys.argv[sys.argv.index("--shots") + 1])
    SHOTS.mkdir(parents=True, exist_ok=True)

SETTINGS = [{"id": 990310, "kind": "settings", "title": "front_door", "deleted": 0,
             "last_modified_at_utc": "2026-03-01 10:00:00",
             "content": json.dumps({"agent_id": "agent_test", "llm": "claude-haiku-5-5",
                                    "backup": ["gemini-3.5-flash-lite"], "language": "ro"})}]
COST = {"conversation_id": "conv_test1", "status": "done", "duration_s": 134, "models": ["claude-haiku-5-5"],
        "overrides": ["claude-haiku-5-5"], "cost_usd": 0.0061, "llm_charge": 12, "call_charge": 268,
        "free_minutes": 2.23, "free_llm_dollars": 0.0}

# The stand-in SDK: startSession waits for the test to let it connect, and
# keeps its options where the test can call the tools.
FAKE = """() => {
  window.__fd = { opts: null, ended: 0, go: null, said: [], told: [], muted: [] };
  window.ElevenLabsClient = { Conversation: { startSession: o => new Promise(ok => {
    window.__fd.opts = o;
    window.__fd.go = () => { ok({ getId: () => 'conv_test1',
      sendUserMessage: t => window.__fd.said.push(t), sendContextualUpdate: t => window.__fd.told.push(t),
      setMicMuted: m => window.__fd.muted.push(m),
      endSession: async () => { window.__fd.ended++; o.onDisconnect({ reason: 'user' }); } });
      setTimeout(() => o.onConnect({ conversationId: 'conv_test1' }), 0); };
  }) } };
}"""
BAR = """() => { const b = document.querySelector('#fdbar'), r = b.getBoundingClientRect();
  const h = s => { const e = document.querySelector(s); return e && !e.hidden ? e.getBoundingClientRect().height : 0; };
  const t = document.querySelector('#toast').getBoundingClientRect();
  return { hidden: b.hidden, state: b.dataset.state, label: document.querySelector('#fdstate').textContent,
           line: document.querySelector('#fdline').textContent, end: document.querySelector('#fdend').textContent,
           go: document.querySelector('#fdgo').hidden ? '' : document.querySelector('#fdgo').textContent,
           llm: document.querySelector('#fdllm').value, back: document.querySelector('#fdback').textContent,
           facts: document.querySelector('#fdfacts').textContent,
           left: r.left, right: r.right, top: r.top, bottom: r.bottom, w: innerWidth, hgt: innerHeight,
           lang: document.querySelector('#fdlang').value, langText: document.querySelector('#fdlang').selectedOptions[0]?.textContent || '',
           langR: document.querySelector('#fdlang').getBoundingClientRect().right, langW: document.querySelector('#fdlang').getBoundingClientRect().width,
           endH: h('#fdend'), goH: h('#fdgo'), selH: h('#fdllm'), langH: h('#fdlang'), toastBottom: t.bottom, fd: document.body.dataset.fd }; }"""


# the crew's roster, as GET /engineer gives it (slice 5)
ROSTER = [{"name": "number-one", "title": "Number One", "status": "idle"},
          {"name": "laforge-c34", "title": "Lieutenant Commander Geordi La Forge", "status": "working", "task": "an example widget"},
          {"name": "obrien-c33", "title": "Chief Miles O'Brien", "status": "off"}]
NEW = {}


def shot(page, name):
    if SHOTS:
        page.screenshot(path=str(SHOTS / f"{name}.png"))


# The strip and the bar, measured: each inside the screen, the strip's
# buttons' heights, what it says
STRIP = """() => { const q = s => document.querySelector(s), r = q('#fdheld').getBoundingClientRect(), b = q('#fdbar').getBoundingClientRect();
  return { hidden: q('#fdheld').hidden, text: q('#fdheld').textContent, top: r.top, bottom: r.bottom, left: r.left, right: r.right,
           w: innerWidth, h: innerHeight, saveH: q('#fdhsave').getBoundingClientRect().height, undoH: q('#fdhundo').getBoundingClientRect().height,
           barTop: b.top, line: q('#fdline').textContent, bad: q('#fdline').classList.contains('bad'), held: st.held,
           content: q('#content').value, done: q('#e_done_bool').value, toast: q('#toast').textContent }; }"""


CHIP = """() => { const q = s => document.querySelector(s), b = q('#fdbar'), r = b.getBoundingClientRect();
  const hit = (a, c) => a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom;
  // every control he can tap (a button, a link, a field) the chip lies over:
  // one on top where it is (hit-tested with the bar out of the way), so a row
  // of the list behind the phone's editor is not counted; the body's text
  // field is, as on a phone, the one it may cover a corner of (it scrolls)
  b.style.visibility = 'hidden';
  const top = e => { const c = e.getBoundingClientRect(), x = Math.min(Math.max(c.left + c.width / 2, r.left + 1), r.right - 1),
                     y = Math.min(Math.max(c.top + c.height / 2, r.top + 1), r.bottom - 1), at = document.elementFromPoint(x, y);
                     return !!at && (at === e || e.contains(at)); };
  const over = [...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, [role=button]')]
    .filter(e => !b.contains(e) && e.id !== 'content' && e.offsetParent && e.getBoundingClientRect().width && hit(r, e.getBoundingClientRect()) && top(e))
    .map(e => e.id || e.textContent.trim().slice(0, 20));
  b.style.visibility = '';
  return { mini: b.dataset.mini, cover: getComputedStyle(q('#fdexpand')).display !== 'none', left: r.left, right: r.right, top: r.top,
           bottom: r.bottom, h: r.height, w: innerWidth, vh: innerHeight, over, hangH: q('#fdhang').getBoundingClientRect().height }; }"""


def r1_run(page, size, mob, seen):
    """R1: the trace of receptionist-console.md B through the stand-in SDK."""
    row = page.evaluate("""() => { const e = st.all.find(e => !e.deleted && !needsBody(e) && fdoorPlain(e) && fdoorMayWrite(e.kind) &&
                                         fdoorMine(e.kind) && e.content && !+e.done_bool);
      return e ? JSON.parse(JSON.stringify(e)) : null; }""")
    ok(row is not None, "R1: a plain entry of his to open")
    if not row:
        return
    seen["r1"] = row
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'open the example entry' })")
    line = page.evaluate("() => { window.__r1 = window.__fd.opts.clientTools.entry_open({ query: 'r1probe' }); return document.querySelector('#fdline').textContent; }")
    ok("opening “r1probe”" in line, f"R1: entry_open's line on the bar in the call's frame ({line!r})")
    j = json.loads(page.evaluate("window.__r1"))
    ok(j.get("opened") == row["id"] and page.evaluate("st.sel && st.sel.id") == row["id"], f"R1: the entry opened on screen ({str(j)[:80]})")
    j = json.loads(page.evaluate("window.__fd.opts.clientTools.text_add({ text: 'The example fitter comes Tuesday.', at: 'line' })"))
    ok(j.get("held"), f"R1: a line added, held ({str(j)[:80]})")
    j = json.loads(page.evaluate("window.__fd.opts.clientTools.field_set({ field: 'done', value: 'true' })"))
    page.wait_for_timeout(500)                       # the phone's editor slid in
    s = page.evaluate(STRIP)
    ok(not s["hidden"] and "Receptionist's changes" in s["text"] and "not saved" in s["text"] and s["held"] == "receptionist",
       f"R1: the strip up over the text ({s['text']!r})")
    ok(s["content"].endswith("\nThe example fitter comes Tuesday.") and s["done"] == "1", "R1: the line and done in the form")
    ok(s["top"] >= 0 and s["bottom"] <= s["h"] and s["left"] >= 0 and s["right"] <= s["w"],
       f"R1: the strip inside the screen ({s['top']}, {s['bottom']}, {s['left']}, {s['right']} in {s['w']}x{s['h']})")
    if mob:
        ok(s["saveH"] >= 44 and s["undoH"] >= 44, f"R1: Save and Undo 44px tall ({s['saveH']}, {s['undoH']})")
    # the bar folded to its chip by the edit (R1's addendum): in the corner,
    # inside the screen, over nothing he needs (New, the editor's Save chip
    # and its toolbar's buttons, the strip's own Save and Undo)
    c = page.evaluate(CHIP)
    ok(c["mini"] == "1" and c["cover"] and c["h"] < 110, f"R1: the bar is a chip while the entry is edited ({c['mini']}, {c['h']}px)")
    ok(c["left"] >= 0 and c["right"] <= c["w"] and c["top"] >= 0 and c["bottom"] <= c["vh"] and c["right"] >= c["w"] - 40,
       f"R1: the chip in the bottom-right corner, inside the screen ({c})")
    ok(not c["over"], f"R1: the chip covers no button of the editor's or the list's ({c['over']})")
    if mob:
        ok(c["hangH"] >= 44 and c["h"] >= 44, f"R1: the chip and its ✕ 44px tall ({c['h']}, {c['hangH']})")
    shot(page, f"{size}-6-held")
    page.wait_for_timeout(3600)                      # past autosave's three seconds
    ok(not seen["r1puts"], f"R1: past autosave, nothing saved ({seen['r1puts']})")
    j = json.loads(page.evaluate("window.__fd.opts.clientTools.entry_save({})"))
    s = page.evaluate(STRIP)
    ok("only on his spoken yes" in j.get("error", "") and s["bad"] and not seen["r1puts"], f"R1: entry_save before his yes refused, in red ({s['line']!r})")
    shot(page, f"{size}-6a-refused")
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'yes, save it' })")
    j = json.loads(page.evaluate("window.__fd.opts.clientTools.entry_save({})"))
    page.wait_for_timeout(600)
    s = page.evaluate(STRIP)
    ok(j.get("ok") and len(seen["r1puts"]) == 1 and seen["r1puts"][0][1].get("done_bool") == 1
       and "fitter comes Tuesday" in seen["r1puts"][0][1].get("content", ""), f"R1: after his yes, saved: one write ({seen['r1puts'][:1]})")
    ok(s["hidden"] and not s["held"] and ("saved #%d" % row["id"]) in s["toast"], f"R1: the strip gone, the toast says saved ({s['toast']!r})")
    shot(page, f"{size}-6b-saved")
    if mob:
        page.tap("#fdexpand")
    else:
        page.click("#fdexpand")
    page.wait_for_timeout(300)
    c = page.evaluate(CHIP)
    ok(c["mini"] == "0" and not c["cover"] and page.evaluate("lsGet(FDOOR_MINI, null)") is False, f"R1: a tap on the chip opens the bar, kept ({c['mini']})")
    shot(page, f"{size}-6c-opened")
    page.click("#fdmin")
    page.wait_for_timeout(300)
    ok(page.evaluate(CHIP)["mini"] == "1", "R1: the chevron folds it again")
    page.evaluate("window.__fd.opts.clientTools.field_set({ field: 'title', value: 'Example title, changed' })")
    if mob:
        page.tap("#fdhsave")
    else:
        page.click("#fdhsave")
    page.wait_for_function("!st.held && !document.body.classList.contains('dirty')", timeout=5000)
    ok(len(seen["r1puts"]) == 2 and seen["r1puts"][1][1].get("title") == "Example title, changed", "R1: the strip's Save tap saves, no yes needed")
    j = json.loads(page.evaluate("window.__fd.opts.clientTools.entry_close({})"))
    ok(j.get("ok") and page.evaluate("!st.sel"), "R1: entry_close closes it")
    seen["r1"] = None
    page.evaluate("lsDel(FDOOR_MINI); fdoor.auto = ''; fdoorPaint()")
    page.wait_for_timeout(3200)                      # its toast gone


def r2_run(page, size, mob, seen):
    """R2: console_order in Chromium - edit orders held and listed on the
    strip readably at a phone's width, the desk's one-row chip clear of the
    editor's media bar, and the bar's Run button for a "no" order and an
    "ask" one, opened from the chip, 44px on a phone, run on his tap."""
    row = page.evaluate("""() => { const e = st.all.find(e => !e.deleted && !needsBody(e) && fdoorPlain(e) && fdoorMayWrite(e.kind) &&
                                         fdoorMine(e.kind) && e.content && !+e.done_bool);
      return e ? JSON.parse(JSON.stringify(e)) : null; }""")
    ok(row is not None, "R2: a plain entry of his to open")
    if not row:
        return
    seen["r1"] = row
    co = lambda ph: json.loads(page.evaluate("ph => window.__fd.opts.clientTools.console_order({ phrase: ph })", ph))
    json.loads(page.evaluate("id => window.__fd.opts.clientTools.entry_open({ id })", row["id"]))
    page.wait_for_timeout(300)
    for ph in ("mark it done", "set value to 7", "tag this entry with example"):
        j = co(ph)
        ok(j.get("ran") and j.get("held") and j.get("class") == "edit", f"R2: “{ph}” run, held ({str(j)[:90]})")
    page.wait_for_timeout(500)
    s = page.evaluate("""() => { const w = document.querySelector('#fdheld .fdhw'), r = w.getBoundingClientRect();
      return { text: w.textContent, cut: w.scrollHeight > w.clientHeight + 1 || w.scrollWidth > w.clientWidth + 1, w: r.width, right: r.right, vw: innerWidth }; }""")
    ok("mark it done" in s["text"] and "set value to 7" in s["text"] and "tag this entry with example" in s["text"] and not s["cut"] and s["right"] <= s["vw"],
       f"R2: the strip lists every change, none cut ({s})")
    c = page.evaluate(CHIP)
    ok(c["mini"] == "1" and not c["over"], f"R2: the chip covers no button of the editor's ({c['over']})")
    if not mob:
        ok(c["h"] < 60, f"R2: a desk's chip is one row ({c['h']}px)")
    shot(page, f"{size}-7-orders-held")
    ok(not seen["r1puts"] or len(seen["r1puts"]) == seen.get("r1n", 0), "R2: nothing saved")
    page.evaluate("fdoorHeldSaid(true)")
    # a no order: the bar opens with its Run button; his tap runs it
    page.evaluate("""() => { window.__r2 = []; for (const s of ['answer question {n} {*}', 'mark all read']) {
      const c = VCMDS.find(x => x.say === s); c.__fn = c.fn; c.fn = a => { window.__r2.push(s + '|' + (a.text || '')); }; } }""")
    j = co("answer question 2 yes")
    ok(not j.get("ran") and j.get("class") == "no", f"R2: a no order not run ({str(j)[:80]})")
    page.wait_for_timeout(300)
    r = page.evaluate("""() => { const b = document.querySelector('#fdruns [data-act=run]'), r = b && b.getBoundingClientRect(), bar = document.querySelector('#fdbar').getBoundingClientRect();
      return { mini: document.querySelector('#fdbar').dataset.mini, text: document.querySelector('#fdruns').textContent, h: r ? r.height : 0,
               inside: !!r && r.top >= 0 && r.bottom <= innerHeight && r.right <= innerWidth && bar.left >= 0 }; }""")
    ok(r["mini"] == "0" and "For your tap" in r["text"] and "answer question 2 yes" in r["text"] and r["inside"],
       f"R2: the bar opened, its Run button for his tap, inside the screen ({r})")
    if mob:
        ok(r["h"] >= 44, f"R2: Run 44px tall ({r['h']})")
    j = co("mark all read")
    ok(not j.get("ran") and j.get("class") == "ask", "R2: an ask order waits for his yes")
    page.wait_for_timeout(200)
    shot(page, f"{size}-7b-run")
    if mob:
        page.tap("#fdruns .fdr:first-child [data-act=run]")
    else:
        page.click("#fdruns .fdr:first-child [data-act=run]")
    page.wait_for_timeout(300)
    ok(page.evaluate("window.__r2") == ["answer question {n} {*}|yes"], f"R2: his tap ran it ({page.evaluate('window.__r2')})")
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'yes' })")
    j = co("mark all read")
    ok(j.get("ran") and page.evaluate("window.__r2.length") == 2 and page.evaluate("fdoor.runs.length") == 0, f"R2: after his yes, run ({str(j)[:80]})")
    page.evaluate("""() => { for (const c of VCMDS) if (c.__fn) { c.fn = c.__fn; delete c.__fn; } }""")
    j = co("bring up the open tasks board")
    ok(any(n.get("say") == "tasks" for n in j.get("near", [])), f"R2: a miss answers the nearest ({[n.get('say') for n in j.get('near', [])]})")
    page.evaluate("closeEditor()")
    seen["r1"] = None
    page.evaluate("lsDel(FDOOR_MINI); fdoor.auto = ''; fdoorPaint()")
    page.wait_for_timeout(3200)


# the drafted routine's sheet, measured: inside the screen, its buttons'
# heights, and whether the bar's chip lies over Approve or Cancel (each hit
# tested where it is, scrolled into view in the dialog first)
RTSHEET = """() => { const q = s => document.querySelector(s), ok = q('#rtOk'), no = q('#rtNo'), bar = q('#fdbar');
  // at the end of the sheet's scroll: the chip over none of the read-back or the foot
  const atEnd = () => { for (let e = ok.parentElement; e; e = e.parentElement) if (e.scrollHeight > e.clientHeight + 1) e.scrollTop = e.scrollHeight;
    const c = bar.getBoundingClientRect(), hit = a => a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom;
    const over = ['#rtRead', '.rtfoot'].filter(s => hit(q('#rtsheet ' + s).getBoundingClientRect()));
    ok.scrollIntoView({ block: 'nearest' });
    return over; };
  ok.scrollIntoView({ block: 'nearest' });
  const r = ok.getBoundingClientRect(), n = no.getBoundingClientRect(), b = bar.getBoundingClientRect();
  const atop = e => { const c = e.getBoundingClientRect(), at = document.elementFromPoint(c.left + c.width / 2, c.top + c.height / 2); return !!at && (at === e || e.contains(at)); };
  return { up: rtSheetUp(), fd: !!(rt.sheet && rt.sheet.fd), head: q('#dlgh').textContent, hint: q('#rtsheet .hint').textContent,
           read: q('#rtRead').textContent, okH: r.height, noH: n.height, okTop: atop(ok), noTop: atop(no), disabled: ok.disabled,
           inside: r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && r.top >= 0, mini: bar.dataset.mini,
           focus: document.activeElement && document.activeElement.id, line: q('#fdline').textContent, end: atEnd() }; }"""

RT_LINES = "\n".join(["name:: Example workshop videos", "rrule:: FREQ=DAILY;BYHOUR=7;BYMINUTE=30",
                       "check:: feed https://feeds.example.org/videos.xml", "if:: new, about: dovetail, mortise",
                       'do:: remind list: videos, title: "{item.title}"'])


def r4_run(page, size, mob, seen):
    """The routine drafted from his words (routines.md 9.1): routine_draft
    fills the save sheet from a call, raised over the screen with the bar
    folded to a chip clear of its buttons, the read-back returned in words;
    a refused line said back; nothing written until his own spoken yes
    after the read-back (never a [ship] one), then the answer says saved."""
    rd = lambda a: json.loads(page.evaluate("a => window.__fd.opts.clientTools.routine_draft(a)", a))
    co = lambda ph: json.loads(page.evaluate("ph => window.__fd.opts.clientTools.console_order({ phrase: ph })", ph))
    heard = lambda t: page.evaluate("t => window.__fd.opts.onMessage({ source: 'user', role: 'user', message: t })", t)
    n0 = len(seen["rtposts"])
    page.evaluate("hideToast()")                     # R1's kept changes' Restore, not this case's
    j = rd({"lines": RT_LINES})
    ok(j.get("drafted") and j.get("saved") is False and not j.get("problems") and "every day at 07:30" in j["read_back"]["when"]
       and "no model" in j["read_back"]["model"] and "videos" in j["read_back"]["do"][0],
       f"routine {size}: drafted, read back in words ({str(j)[:160]})")
    page.wait_for_timeout(700)                       # the dialog's fade in over
    r = page.evaluate(RTSHEET)
    ok(r["up"] and r["fd"] and r["head"] == "Draft routine" and "receptionist" in r["hint"] and "every day at 07:30" in r["read"],
       f"routine {size}: the sheet up, filled, the receptionist's ({r['head']}, {r['hint'][:60]})")
    ok(r["mini"] == "1" and r["okTop"] and r["noTop"] and r["inside"], f"routine {size}: the chip over neither Approve nor Cancel, both in the screen ({r})")
    ok(not r["end"], f"routine {size}: at the end of the sheet the chip over none of the read-back or the foot ({r['end']})")
    ok(r["focus"] == "dlgh", f"routine {size}: the focus on its heading, no keyboard raised ({r['focus']})")
    if mob:
        ok(r["okH"] >= 44 and r["noH"] >= 44, f"routine {size}: Approve and Cancel 44px tall ({r['okH']}, {r['noH']})")
    page.evaluate("(() => { for (let e = document.querySelector('#rtOk').parentElement; e; e = e.parentElement) e.scrollTop = 0; })()")
    page.wait_for_timeout(200)
    shot(page, f"{size}-8-routine-drafted")
    # every field of the sheet, focused: none left under the chip
    under = page.evaluate("""() => { const bar = document.querySelector('#fdbar'), out = [];
      for (const f of document.querySelectorAll('#rtsheet input, #rtsheet select, #rtsheet textarea')) {
        if (!f.offsetParent) continue;
        for (let e = f.parentElement; e; e = e.parentElement) e.scrollTop = 0;
        f.focus();
        const a = f.getBoundingClientRect(), c = bar.getBoundingClientRect();
        if (a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom) out.push(f.id);
      }
      document.querySelector('#dlgh').focus();
      return out; }""")
    ok(not under, f"routine {size}: no field of the sheet, focused, under the chip ({under})")
    page.evaluate("(() => { for (let e = document.querySelector('#rtOk').parentElement; e; e = e.parentElement) e.scrollTop = e.scrollHeight; })()")
    page.wait_for_timeout(200)
    shot(page, f"{size}-8a-routine-read-back")
    j = rd({"lines": RT_LINES.replace("https://feeds.example.org/videos.xml", "http://insecure.example.org/x")})
    ok(any("https" in p for p in j.get("problems", [])), f"routine {size}: a refused line said back ({j.get('problems')})")
    page.wait_for_timeout(300)
    r = page.evaluate(RTSHEET)
    ok(r["disabled"], f"routine {size}: Approve held on the sheet")
    shot(page, f"{size}-8b-routine-refused")
    # a save that fails (the server down): on the sheet's foot, the answer not saved
    seen["rtfail"] = True
    rd({"lines": RT_LINES})
    co("approve the routine")
    heard("yes, try saving it")
    j = co("approve the routine")
    page.wait_for_timeout(300)
    r = page.evaluate("() => ({ why: document.querySelector('#rtWhy').textContent, shown: !document.querySelector('#rtWhy').hidden, up: rtSheetUp() })")
    ok(j.get("ran") and j.get("saved") is False and "not saved" in j.get("result", "") and r["shown"] and "not saved" in r["why"] and r["up"],
       f"routine {size}: a failed save on the sheet's foot, the sheet kept, the answer not saved ({j.get('result')}, {r})")
    page.evaluate("(() => { for (let e = document.querySelector('#rtOk').parentElement; e; e = e.parentElement) e.scrollTop = e.scrollHeight; })()")
    page.wait_for_timeout(200)
    shot(page, f"{size}-8c-routine-save-failed")
    seen["rtfail"] = False
    rd({"lines": RT_LINES})
    j = co("approve the routine")
    ok(not j.get("ran") and j.get("class") == "ask", f"routine {size}: approve waits for his yes ({str(j)[:80]})")
    page.evaluate("fdoorSend('[ship] yes, approve it')")
    heard("[ship] yes, approve it")
    j = co("approve the routine")
    ok(not j.get("ran") and len(seen["rtposts"]) == n0, f"routine {size}: a [ship] yes saves nothing")
    heard("yes, save the routine")
    j = co("approve the routine")
    page.wait_for_timeout(300)
    ok(j.get("ran") and j.get("saved") is True and "is saved" in j.get("result", "") and len(seen["rtposts"]) == n0 + 1
       and seen["rtposts"][-1].get("kind") == "routine" and "approved::" in seen["rtposts"][-1].get("content", ""),
       f"routine {size}: his yes after the read-back, saved, and the answer says so ({str(j)[:120]})")
    page.evaluate("closeOv()")
    page.evaluate("lsDel(FDOOR_MINI); fdoor.auto = ''; fdoorPaint()")
    page.wait_for_timeout(3200)                      # its toast gone


# the type row measured: the field, Send and Mute, their font and heights,
# the bar's state word and line, the chip's
TYPE = """() => { const q = s => document.querySelector(s), f = q('#fdtext'), r = f.getBoundingClientRect(), b = q('#fdbar').getBoundingClientRect();
  const h = s => { const e = q(s); return e && !e.hidden && e.offsetParent ? e.getBoundingClientRect().height : 0; };
  return { shown: !!f.offsetParent, font: parseFloat(getComputedStyle(f).fontSize), fieldH: r.height, sendH: h('#fdsend'), muteH: h('#fdmute'),
           mute: q('#fdmute').hidden ? '' : q('#fdmute').textContent + (q('#fdmute').getAttribute('aria-pressed') === 'true' ? ' (pressed)' : ''), value: f.value, focus: document.activeElement === f,
           label: q('#fdstate').textContent, line: q('#fdline').textContent, bad: q('#fdline').classList.contains('bad'),
           muted: q('#fdbar').dataset.muted, state: q('#fdbar').dataset.state, mini: q('#fdbar').dataset.mini,
           inside: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth,
           said: window.__fd.said.slice(), mutes: window.__fd.muted.slice(), heard: fdoor.heard, yes: fdoor.yes }; }"""


def say(page, phrase):
    """A spoken order as the console's microphone runs it: matched whole
    (vMatch, as heard), then its function."""
    return page.evaluate("""p => { const w = vWords(p), h = vMatch(w, 0);
      if (!h || h.end !== w.length) throw new Error('no order matches ' + p);
      return !!h.cmd.fn(h.arg); }""", phrase)


def type_line(page, mob, text):
    """His typing: the field filled, then Send tapped (the phone) or Enter (the desk)."""
    page.fill("#fdtext", text)
    if mob:
        page.tap("#fdsend")
    else:
        page.press("#fdtext", "Enter")


def t_run(page, size, mob, seen):
    """Typed to her and Mute (front-door.md 5a): the field in the call's bar,
    16px, his line sent with sendUserMessage and heard as his; a typed yes
    after a read-back sends the message, where a page-sent echo of a yes
    does not; the echo of his typed line not heard twice; her answer on the
    bar's line; Mute calling setMicMuted, "muted" on the bar and the chip,
    by his tap, his words said in the call and his typed line."""
    heard = lambda t: page.evaluate("t => window.__fd.opts.onMessage({ source: 'user', role: 'user', message: t })", t)
    page.evaluate("lsDel(FDOOR_MINI); fdoor.auto = ''; fdoorPaint()")
    t = page.evaluate(TYPE)
    ok(t["shown"] and t["font"] >= 16 and t["inside"] and t["mute"] == "Mute", f"type {size}: the field in the call's bar, 16px, inside the screen, Mute beside it ({t})")
    if mob:
        ok(t["fieldH"] >= 44 and t["sendH"] >= 44 and t["muteH"] >= 44, f"type {size}: the field, Send and Mute 44px tall ({t['fieldH']}, {t['sendH']}, {t['muteH']})")
    n0 = len(t["said"])
    type_line(page, mob, "What is on the list for today?")
    t = page.evaluate(TYPE)
    ok(t["said"][n0:] == ["What is on the list for today?"] and t["value"] == "" and t["line"] == "You: What is on the list for today?",
       f"type {size}: his line sent with sendUserMessage, shown on the bar's line in the same frame, the field emptied ({t['said'][n0:]}, {t['line']!r})")
    h0 = t["heard"]
    heard("What is on the list for today?")            # the agent's echo of it, if it sends one
    ok(page.evaluate("fdoor.heard") == h0, "type: the echo of a typed line is not heard a second time")
    page.evaluate("window.__fd.opts.onMessage({ source: 'ai', role: 'agent', message: 'Two tasks: the example invoice and the lamp oil.' })")
    t = page.evaluate(TYPE)
    ok(t["line"] == "Two tasks: the example invoice and the lamp oil.", f"type {size}: her answer on the bar's line ({t['line']!r})")
    shot(page, f"{size}-9a-typed")
    # a typed yes after a read-back is his yes; the page's own echo of a yes is not
    order = "Check the example backlog."
    nsent = len(seen["no1"])
    page.evaluate("o => window.__fd.opts.clientTools.message_draft({ message: o })", order)
    page.evaluate("fdoorSend('yes, send it')")
    heard("yes, send it")
    held = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok("hasn't said yes" in held and len(seen["no1"]) == nsent, f"type {size}: a page-sent yes, echoed back, is not his ({held[:60]})")
    heard("[ship] yes, send it")
    held = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok("hasn't said yes" in held and len(seen["no1"]) == nsent, "type: a [ship] yes is not his")
    type_line(page, mob, "[ship] yes, send it")
    t = page.evaluate(TYPE)
    ok(t["said"][-1] == "yes, send it", f"type: a [ship] he types goes without the mark ({t['said'][-1]!r})")
    page.evaluate("o => window.__fd.opts.clientTools.message_draft({ message: o })", order)
    type_line(page, mob, "yes, send it")
    sent = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok('"ok":true' in sent and len(seen["no1"]) == nsent + 1 and seen["no1"][-1][0].get("message") == "[receptionist] " + order,
       f"type {size}: his typed yes after the read-back sends it ({sent[:60]})")
    page.wait_for_timeout(300)
    # Mute: his tap
    if mob:
        page.tap("#fdmute")
    else:
        page.click("#fdmute")
    t = page.evaluate(TYPE)
    ok(t["mutes"] == [True] and t["muted"] == "1" and t["label"] == "muted" and t["mute"] == "Mute (pressed)" and "cannot hear you" in t["line"],
       f"type {size}: Mute calls setMicMuted(true), the bar says muted in the same frame, Mute pressed ({t['mutes']}, {t['label']!r}, {t['line']!r})")
    page.evaluate("window.__fd.opts.onMessage({ source: 'ai', role: 'agent', message: 'Still here, Captain.' })")
    ok(page.evaluate(TYPE)["line"] == "Still here, Captain.", "type: muted, her answer on the bar's line")
    page.wait_for_timeout(400)                       # the button's own transition over
    shot(page, f"{size}-9b-muted")
    page.evaluate("fdoorMini(true, 'tap')")
    page.wait_for_timeout(300)
    t = page.evaluate(TYPE)
    ok(t["mini"] == "1" and t["label"] == "muted" and not t["shown"], f"type {size}: the chip says muted, the field folded away ({t['label']!r})")
    shot(page, f"{size}-9c-chip-muted")
    # "type to the receptionist" opens the bar with the field focused
    say(page, "type to the receptionist")
    t = page.evaluate(TYPE)
    ok(t["mini"] == "0" and t["focus"], f"type {size}: “type to the receptionist” opens the bar, the field focused ({t['mini']}, {t['focus']})")
    page.evaluate("document.activeElement.blur()")
    # his typed "unmute the receptionist": the bar's order, from his line
    type_line(page, mob, "unmute the receptionist")
    t = page.evaluate(TYPE)
    ok(t["mutes"] == [True, False] and not t["muted"] and t["mute"] == "Mute", f"type {size}: his typed “unmute the receptionist” unmutes ({t['mutes']})")
    heard("computer, mute the receptionist")
    t = page.evaluate(TYPE)
    ok(t["mutes"][-1] is True and t["label"] == "muted", f"type {size}: “computer, mute the receptionist” said in the call mutes ({t['mutes']})")
    say(page, "unmute the receptionist")
    ok(page.evaluate(TYPE)["mutes"][-1] is False, "type: the console's “unmute the receptionist” unmutes")
    co = json.loads(page.evaluate("window.__fd.opts.clientTools.console_order({ phrase: 'mute the receptionist' })"))
    ok(not co.get("ran") and co.get("class") == "no" and page.evaluate(TYPE)["mutes"][-1] is False,
       f"type {size}: she cannot mute him on her own (console_order: no) ({str(co)[:80]})")
    page.evaluate("fdoorRunDrop(0)")
    # muted, she cannot unmute him on her own either: a Run for his tap
    say(page, "mute the receptionist")
    co = json.loads(page.evaluate("window.__fd.opts.clientTools.console_order({ phrase: 'unmute the receptionist' })"))
    page.wait_for_timeout(200)
    r = page.evaluate("""() => ({ muted: fdoor.muted, last: window.__fd.muted.slice(-1)[0], runs: document.querySelector('#fdruns').textContent,
                                  run: !!document.querySelector('#fdruns [data-act=run]') })""")
    ok(not co.get("ran") and co.get("class") == "no" and r["muted"] and r["last"] is True and r["run"] and "unmute the receptionist" in r["runs"],
       f"type {size}: muted, her own unmute refused: still muted, a Run on the bar for his tap ({str(co)[:80]}, {r})")
    page.evaluate("fdoorRunDrop(0); fdoorMute(false)")
    page.evaluate("lsDel(FDOOR_MINI); fdoor.auto = ''; fdoorPaint()")


def t_nocall(page, size, mob, seen):
    """With no call up: “type to the receptionist” shows the bar with the
    field, Send starts the call, and the line goes once it connects; a call
    that fails gives the line back to the field."""
    say(page, "type to the receptionist")
    t = page.evaluate(TYPE)
    ok(t["shown"] and t["focus"] and t["label"].lower() == "receptionist" and not t["mute"] and t["state"] == "ended",
       f"no call {size}: the bar up with the field focused, no Mute ({t['label']!r}, {t['state']})")
    go = page.evaluate("document.querySelector('#fdgo').hidden ? '' : document.querySelector('#fdgo').textContent")
    ok(go == "Call", f"no call {size}: its button says Call ({go!r})")
    page.evaluate("document.activeElement.blur()")
    page.wait_for_timeout(400)                       # the bar's morph over
    shot(page, f"{size}-9d-no-call")
    tok = seen["token"]
    page.evaluate("window.__fd.opts = null")
    type_line(page, mob, "Read me the newest entry.")
    t = page.evaluate(TYPE)
    ok(t["state"] == "connecting" and "Read me the newest entry." in t["line"] and t["value"] == "",
       f"no call {size}: Send starts the call, the line waiting on the bar in the same frame ({t['state']}, {t['line']!r})")
    page.wait_for_function("window.__fd.opts", timeout=10000)
    ok(seen["token"] == tok + 1 and not (page.evaluate("window.__fd.opts.overrides.conversation") or {}).get("textOnly"),
       "no call: a voice call (no text-only override passed)")
    n0 = len(page.evaluate("window.__fd.said"))
    page.evaluate("window.__fd.go()")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'listening'", timeout=5000)
    page.wait_for_function(f"window.__fd.said.length > {n0}", timeout=5000)
    t = page.evaluate(TYPE)
    ok(t["said"][n0:] == ["Read me the newest entry."] and t["heard"] >= 1 and t["mute"] == "Mute",
       f"no call {size}: once connected the line is sent and heard as his, Mute up ({t['said'][n0:]})")
    shot(page, f"{size}-9e-no-call-sent")
    page.evaluate("fdoorClose()")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'ended'", timeout=5000)
    page.evaluate("fdoorClose()")


def run(b, size, vp, mob):
    print(f"-- {size} --")
    rows = perf.journal(200)
    ctx = b.new_context(viewport=vp, has_touch=mob, is_mobile=mob)
    seen = {"via": [], "cdn": [], "token": 0, "token_code": 200, "writes": [], "no1": [], "evs": [], "next": 10, "status": "idle",
            "eng": [], "eevs": [], "enext": 20, "r1": None, "r1puts": [], "rtposts": []}
    NEW.update({"id": 990900, "kind": "personal_log", "title": "Buy lamp oil", "content": "Two litres.", "deleted": 0,
                "done_bool": 0, "created_at_utc": "2026-03-20 10:00:00", "last_modified_at_utc": "2026-03-20 10:00:01"})
    serve = perf.serve(rows)

    def handle(route):
        url, req = route.request.url, route.request
        # R1's entry: kept here, so the console's own save lands and reads back
        r1 = seen["r1"]
        if r1 and re.search(r"/entries/%d(\?|$)" % r1["id"], url):
            if req.method in ("PUT", "PATCH"):
                b = json.loads(req.post_data or "{}")
                b.pop("if_modified", None)
                seen["r1puts"].append((req.method, b, req.headers.get("x-lcars-via")))
                r1.update(b)
                r1["last_modified_at_utc"] = "2026-03-21 10:00:%02d" % len(seen["r1puts"])
                return route.fulfill(json={"ok": True})
            return route.fulfill(json=r1)
        if r1 and req.headers.get("x-lcars-via") and "/entries?" in url and "q=r1probe" in url:
            seen["via"].append(url)
            return route.fulfill(json=[r1])
        # the routine the sheet saves (his page's own write, no X-LCARS-Via)
        if req.method == "POST" and url.endswith("/entries") and not req.headers.get("x-lcars-via"):
            body = json.loads(req.post_data or "{}")
            if body.get("kind") == "routine" and seen.get("rtfail"):
                return route.fulfill(status=503, json={"error": "the journal is restarting"})
            if body.get("kind") == "routine":
                seen["rtposts"].append(body)
                seen["rtrow"] = dict(body, id=990950, deleted=0, done_bool=0, created_at_utc="2026-03-21 07:00:00",
                                     last_modified_at_utc="2026-03-21 07:00:00")
                return route.fulfill(json={"id": 990950})
        if seen.get("rtrow") and re.search(r"/entries/990950(\?|$)", url):
            return route.fulfill(json=seen["rtrow"])
        if "/front-door/token" in url:
            seen["token"] += 1
            if seen["token_code"] != 200:
                return route.fulfill(status=seen["token_code"],
                                     json={"error": "no agent yet: no front_door settings entry (scripts/frontdoor.py push)"})
            return route.fulfill(json={"token": "tok_" + "a" * 30, "agent_id": "agent_test"})
        if "/front-door/call/" in url:
            return route.fulfill(json=COST)
        if "/entries?" in url and "kind=settings" in url:
            return route.fulfill(json=SETTINGS)
        if req.headers.get("x-lcars-via"):
            seen["via"].append(url)
            # slice 4: Number One's poll and its say (a stand-in: nothing reaches a real one)
            if "/engineer/number-one/say" in url:
                seen["no1"].append((json.loads(req.post_data or "{}"), dict(req.headers)))
                return route.fulfill(json={"ok": True})
            # slice 5: the roster, and an engineer's poll and say
            if url.endswith("/engineer"):
                return route.fulfill(json={"engineers": ROSTER})
            if "/engineer/laforge-c34/say" in url:
                seen["eng"].append((json.loads(req.post_data or "{}"), dict(req.headers)))
                return route.fulfill(json={"ok": True})
            if "/engineer/laforge-c34?off=" in url:
                off = int(url.split("off=")[1].split("&")[0])
                evs = [] if off < 0 else [e for e in seen["eevs"] if e["_o"] >= off]
                return route.fulfill(json={"events": evs, "next": seen["enext"], "status": "idle"})
            if "/engineer/number-one?off=" in url:
                off = int(url.split("off=")[1].split("&")[0])
                evs = [] if off < 0 else [e for e in seen["evs"] if e["_o"] >= off]
                return route.fulfill(json={"events": evs, "next": seen["next"], "status": seen["status"]})
            # slice 3's writes: a create, its row, the Undo's DELETE
            if req.method == "POST" and url.endswith("/entries"):
                seen["writes"].append(("POST", json.loads(req.post_data or "{}")))
                return route.fulfill(json={"id": NEW["id"]})
            if url.endswith("/entries/%d" % NEW["id"]):
                if req.method == "DELETE":
                    seen["writes"].append(("DELETE", json.loads(req.post_data or "{}")))
                    NEW["deleted"] = 1
                    return route.fulfill(json={})
                return route.fulfill(json=NEW)
        return serve(route)
    ctx.route(perf.BASE + "/**", handle)
    ctx.route(lambda u: "jsdelivr" in u or "unpkg" in u, lambda r: (seen["cdn"].append(r.request.url), r.abort()))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    page = ctx.new_page()
    errs, csp = [], []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: csp.append(m.text) if "Content Security Policy" in m.text else None)
    page.goto(perf.PAGE)
    page.wait_for_function("st.all.length >= 200 && !st.loading", timeout=120000)

    got = page.evaluate("fdoorLib().then(C => typeof C.startSession, e => 'failed: ' + e.message)")
    ok(got == "function", f"the vendored SDK loads and offers startSession ({got})")
    ok(not csp and not errs, f"no CSP violation, no page error (csp {csp[:2]}, errors {errs[:2]})")

    page.evaluate(FAKE)
    # the chats' Front door pill, beside + at the top of the list: the
    # phone's one tap (Z and the palette need a keyboard)
    page.evaluate("chatsUp()")
    page.wait_for_selector("#chfdoor", timeout=5000)
    pill = page.evaluate("""() => { const r = document.querySelector('#chfdoor').getBoundingClientRect(),
      n = document.querySelector('#chnew').getBoundingClientRect();
      return { h: r.height, w: r.width, right: r.right, vw: innerWidth, top: r.top, ntop: n.top, nleft: n.left }; }""")
    ok(pill["h"] >= 44 and pill["right"] <= pill["nleft"] and pill["right"] <= pill["vw"],
       f"the Receptionist pill 44px tall, beside +, inside the screen ({pill})")
    page.wait_for_timeout(700)                       # the dialog's fade in over
    shot(page, f"{size}-0-chats")
    if mob:
        s = page.evaluate("() => { document.querySelector('#chfdoor').click(); return (" + BAR + ")(); }")
    else:
        page.click("#chfdoor")
        s = page.evaluate(BAR)
    ok(not s["hidden"] and s["state"] == "connecting", f"the bar up, connecting, in the same frame ({s['state']})")
    page.wait_for_function("window.__fd.opts", timeout=10000)
    opts = page.evaluate("(({conversationToken, connectionType, libsampleratePath, overrides, dynamicVariables}) => "
                         "({conversationToken, connectionType, libsampleratePath, overrides, dynamicVariables}))(window.__fd.opts)")
    kinds = (opts.get("dynamicVariables") or {}).get("kinds", "")
    ok(list(opts.get("dynamicVariables") or {}) == ["kinds"] and ": " in kinds,
       f"startSession given the kinds he writes, name: slug ({kinds[:80]!r})")
    ok(opts["connectionType"] == "webrtc" and opts["libsampleratePath"] == "vendor/libsamplerate-2.1.2.worklet.js"
       and opts["overrides"]["agent"]["prompt"]["llm"] == "claude-haiku-5-5"
       and opts["overrides"]["agent"].get("language") == "ro",
       f"startSession given WebRTC, the vendored worklet, the model, the entry's language ({opts})")
    shot(page, f"{size}-1-connecting")
    page.evaluate("window.__fd.go()")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'listening'", timeout=5000)
    word = rows[5]["title"].split()[0] if rows[5].get("title") else "the"
    page.evaluate("q => window.__fd.opts.clientTools.journal_search({ q })", word)
    page.wait_for_timeout(2200)
    s = page.evaluate(BAR)
    ok(s["state"] == "listening" and s["label"].lower() == "listening", f"listening ({s['label']})")
    ok(s["line"].startswith("found") or s["line"] == "found nothing", f"the tool's line ({s['line']!r})")
    ok(s["llm"] == "claude-haiku-5-5" and "Gemini 3.5 Flash-Lite" in s["back"], f"the model and its backup ({s['llm']}, {s['back']!r})")
    ok(any("q=" in u for u in seen["via"]), f"the search went to the server with X-LCARS-Via ({len(seen['via'])} requests)")
    ok(s["left"] >= 0 and s["right"] <= s["w"] and s["bottom"] <= s["hgt"], "the bar inside the screen")
    if mob:
        ok(s["endH"] >= 44 and s["selH"] >= 44 and s["langH"] >= 44,
           f"End call, the model and the language 44px tall ({s['endH']}, {s['selH']}, {s['langH']})")
    ok(s["lang"] == "ro" and s["langText"] == "Română" and s["langW"] > 40 and s["langR"] <= s["right"] and s["langW"] < 200,
       f"the Language picker: the entry's, in its own words, inside the bar ({s['lang']}, {s['langText']!r}, {s['langW']}, {s['langR']})")
    shot(page, f"{size}-2-listening")
    # slice 6: manual_search - the line at once, while the manual is on its
    # way (the built manual, held back here: the file:// page cannot fetch
    # it), then the real manual's sections through the page's own ranking
    page.evaluate("""m => { const f = window.fetch;
      window.__manReal = f; window.__manGo = null;
      window.fetch = (u, o) => /manual\\//.test(String(u))
        ? new Promise(res => { window.__manGo = () => res(new Response(m, { status: 200 })); }) : f(u, o); }""",
                  (perf.HERE.parent / "manual" / "index.html").read_text())
    page.evaluate("() => { window.__manP = window.__fd.opts.clientTools.manual_search({ q: 'add a task by voice' }); }")
    s = page.evaluate(BAR)
    ok("looking in the manual for" in s["line"] and "add a task by voice" in s["line"], f"manual: the bar says it at once ({s['line']!r})")
    ok(s["left"] >= 0 and s["right"] <= s["w"], "manual: the bar inside the screen")
    shot(page, f"{size}-2a-manual")
    page.wait_for_function("typeof window.__manGo === 'function'", timeout=3000)
    page.evaluate("window.__manGo()")
    ans = json.loads(page.evaluate("window.__manP"))
    ok(ans.get("sections") and ans["sections"][0]["heading"] == "Write a task"
       and ans.get("say", [""])[0].startswith("“computer, new task”"), f"manual: the real manual's Write a task, its spoken order first ({str(ans)[:200]})")
    s = page.evaluate(BAR)
    # the facts are spans (factsHtml), their gaps drawn by the CSS
    ok(s["line"].startswith("found in the manual") and "“Write a task”" in s["line"], f"manual: the bar names what it found ({s['line']!r})")
    shot(page, f"{size}-2a-manual-found")
    page.evaluate("() => { window.fetch = window.__manReal; }")
    # slice 3: straight after the search a write is held; after his spoken
    # yes it goes, its line on the bar with Undo
    held = page.evaluate("window.__fd.opts.clientTools.journal_create({ title: 'Buy lamp oil' })")
    ok("ask the captain first" in held and not seen["writes"], f"a write straight after a read: held ({held[:60]})")
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'yes, write it' })")
    made = page.evaluate("window.__fd.opts.clientTools.journal_create({ title: 'Buy lamp oil', content: 'Two litres.' })")
    w = page.evaluate("""() => { const u = document.querySelector('#fdwrites .fdundo');
      return { text: document.querySelector('#fdwrites').textContent, undoH: u ? u.getBoundingClientRect().height : 0,
               listed: st.byId.has(990900) }; }""")
    ok('"ok":true' in made and seen["writes"] and seen["writes"][0][1].get("title") == "Buy lamp oil",
       f"after his yes the entry is written through X-LCARS-Via ({made[:60]})")
    ok("wrote #990900" in w["text"] and w["listed"], f"its line on the bar, the row in the page ({w})")
    if mob:
        ok(w["undoH"] >= 44, f"Undo 44px tall ({w['undoH']})")
    page.wait_for_timeout(600)                       # the toast's rise over
    s = page.evaluate(BAR)
    ok(s["left"] >= 0 and s["right"] <= s["w"] and s["top"] >= 0, "the bar with its write inside the screen")
    ok(s["toastBottom"] <= s["top"] + 1, f"the write's toast clear of the taller bar ({s['toastBottom']} over {s['top']})")
    shot(page, f"{size}-2b-written")
    page.click("#fdwrites .fdundo")
    page.wait_for_function("/taken back/.test(document.querySelector('#fdwrites').textContent)", timeout=5000)
    ok(seen["writes"][-1][0] == "DELETE" and seen["writes"][-1][1].get("if_modified"),
       f"the bar's Undo deletes it, guarded ({seen['writes'][-1]})")
    shot(page, f"{size}-2c-undone")
    # slice 4: an order to Number One - drafted on the bar, held for his yes,
    # sent on it, the answer on the bar and said into the call
    page.evaluate("lsSet('lcars.deck.engkey', 'k'.repeat(40))")
    order = "Tidy the example backlog and report by noon."
    page.evaluate("o => window.__fd.opts.clientTools.message_draft({ message: o })", order)
    d = page.evaluate("""() => { const q = s => document.querySelector(s), r = q('#fdbar').getBoundingClientRect();
      const bs = [...document.querySelectorAll('#fdorders button')].map(b => ({ t: b.textContent, h: b.getBoundingClientRect().height }));
      const t = q('#toast'), tr = t.getBoundingClientRect();
      return { text: q('#fdorders').textContent, bs, top: r.top, w: innerWidth, right: r.right,
               toastBottom: t.classList.contains('on') ? tr.bottom : 0 }; }""")
    ok(order in d["text"] and [x["t"] for x in d["bs"]] == ["Send", "Cancel"], f"the draft on the bar word for word, Send and Cancel ({d['text'][:80]!r})")
    ok(d["top"] >= 0 and d["right"] <= d["w"], f"the bar with its draft inside the screen ({d['top']})")
    ok(d["toastBottom"] <= d["top"] + 1, f"a toast already up moves clear of the bar as the draft grows it ({d['toastBottom']} over {d['top']})")
    if mob:
        ok(all(x["h"] >= 44 for x in d["bs"]), f"Send and Cancel 44px tall ({d['bs']})")
    shot(page, f"{size}-2d-draft")
    held = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok("hasn't said yes" in held and not seen["no1"], f"send before his yes: refused, nothing sent ({held[:60]})")
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'yes, send it' })")
    sent = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok('"ok":true' in sent and len(seen["no1"]) == 1 and seen["no1"][0][0].get("message") == "[receptionist] " + order
       and seen["no1"][0][1].get("x-lcars-via") == "front-door", f"on his yes: sent, marked [receptionist], with X-LCARS-Via ({seen['no1'][:1]})")
    page.wait_for_function("/waiting for Number One/.test(document.querySelector('#fdorders').textContent)", timeout=5000)
    shot(page, f"{size}-2e-sent")
    seen["evs"].append({"r": "them", "t": "Done, Captain: the example backlog is tidy, three items closed.", "at": time.time(), "_o": 10})
    seen["next"] = 11
    page.wait_for_function("/Number One answered/.test(document.querySelector('#fdorders').textContent)", timeout=10000)
    page.wait_for_function("window.__fd.said.some(t => /^\\[ship\\] Number One's answer is in/.test(t))", timeout=10000)
    a = page.evaluate("""() => { const r = document.querySelector('#fdbar').getBoundingClientRect(), b = document.querySelector('#fdorders [data-act=open]');
      return { told: window.__fd.told.some(t => /Number One answered/.test(t)), top: r.top, openH: b ? b.getBoundingClientRect().height : 0 }; }""")
    ok(a["told"], "the answer told the agent at once (a contextual update), and said at a quiet moment ([ship])")
    ok(a["top"] >= 0, f"the bar with the answer inside the screen ({a['top']})")
    if mob:
        ok(a["openH"] >= 44, f"Open the room 44px tall ({a['openH']})")
    shot(page, f"{size}-2f-answered")
    # a long answer (a story he asked to hear, 2,000 characters): never cut,
    # said in parts, each once the agent has said the one before
    story, n = "", 0
    while len(story) < 2000:
        n += 1
        story += f"Sentence {n} of the example story, where a lamp is lit on a quiet hill. "
    story = story[:2000].rsplit(" ", 1)[0] + "."
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'speaking' })")    # the first answer said
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'listening' })")
    seen["evs"].append({"r": "them", "t": story, "at": time.time(), "_o": 11})
    seen["next"] = 12
    page.wait_for_function("window.__fd.said.some(t => /^\\[ship\\] Number One's answer is in, a long one/.test(t))", timeout=10000)
    page.wait_for_timeout(2000)                      # quiet, and the agent has not spoken yet
    ok(not page.evaluate("window.__fd.said.some(t => /^\\[ship\\] Part 2/.test(t))"), "long answer: part two waits for the agent to say part one")
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'speaking' })")
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'listening' })")
    page.wait_for_function("window.__fd.said.some(t => /^\\[ship\\] Part 2 of 2/.test(t))", timeout=10000)
    lg = page.evaluate("""s => ({ said: window.__fd.said.filter(t => /^\\[ship\\] (Number One's answer is in, a long|Part 2 of 2)/.test(t)),
      told: window.__fd.told.some(t => t.includes(s)), bar: document.querySelector('#fdorders').textContent.includes(s) })""", story)
    parts = [t.split("all of it: ", 1)[1] if "all of it: " in t else t.split("): ", 1)[1] for t in lg["said"]]
    ok(" ".join(parts) == story and all(len(p) <= 1200 for p in parts),
       f"long answer: all 2,000 characters reach the agent in order, in {len(parts)} parts, none cut")
    ok("word for word" in lg["said"][0] and "briefly, in your own words" in lg["said"][0],
       "long answer: a text he asked for read word for word, a short answer still brief")
    ok(lg["told"] and lg["bar"], "long answer: whole in the contextual update and on the bar")
    # slice 5: a message to an engineer by surname - who and their state on
    # the bar, held for his yes, sent into their room, the answer said
    msg = "Check the example widget before lunch."
    page.evaluate("o => window.__fd.opts.clientTools.message_draft({ message: o, to: 'La Forge' })", msg)
    d = page.evaluate("""() => { const q = s => document.querySelector(s), r = q('#fdbar').getBoundingClientRect();
      const bs = [...document.querySelectorAll('#fdorders [data-st=draft] button')].map(b => b.getBoundingClientRect().height);
      return { text: q('#fdorders [data-st=draft]').textContent, bs, top: r.top, right: r.right, w: innerWidth }; }""")
    ok("To Lieutenant Commander Geordi La Forge, working on an example widget" in d["text"] and msg in d["text"],
       f"the draft names him, his state and task ({d['text'][:100]!r})")
    ok(d["top"] >= 0 and d["right"] <= d["w"], f"the bar with the engineer's draft inside the screen ({d['top']})")
    if mob:
        ok(all(h >= 44 for h in d["bs"]), f"its Send and Cancel 44px tall ({d['bs']})")
    shot(page, f"{size}-2g-draft-engineer")
    held = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok("hasn't said yes" in held and not seen["eng"], f"to him before his yes: refused ({held[:60]})")
    page.evaluate("window.__fd.opts.onMessage({ source: 'user', role: 'user', message: 'yes, send it' })")
    sent = page.evaluate("window.__fd.opts.clientTools.message_send({})")
    ok('"ok":true' in sent and len(seen["eng"]) == 1 and seen["eng"][0][0].get("message", "").startswith("[receptionist] The captain, by voice: " + msg)
       and not seen["eng"][0][0].get("thread") and seen["eng"][0][1].get("x-lcars-via") == "front-door",
       f"on his yes: sent to /engineer/laforge-c34/say, marked, no thread ({seen['eng'][:1]})")
    seen["eevs"].append({"r": "them", "t": "Done, Captain: the example widget is checked.", "at": time.time(), "_o": 20})
    seen["enext"] = 21
    page.wait_for_function("/Geordi La Forge answered/.test(document.querySelector('#fdorders').textContent)", timeout=10000)
    page.wait_for_function("window.__fd.said.some(t => /^\\[ship\\] Lieutenant Commander Geordi La Forge's answer is in/.test(t))", timeout=10000)
    ok(True, "his answer on the bar and said in the call")
    shot(page, f"{size}-2h-engineer-answered")
    r1_run(page, size, mob, seen)
    seen["r1n"] = len(seen["r1puts"])
    r2_run(page, size, mob, seen)
    r4_run(page, size, mob, seen)
    t_run(page, size, mob, seen)
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'speaking' })")
    ok(page.evaluate(BAR)["state"] == "speaking", "speaking")
    page.evaluate("toast('a toast while the bar is up')")
    page.wait_for_timeout(500)                       # its rise over
    s = page.evaluate(BAR)
    ok(s["toastBottom"] <= s["top"] + 1, f"the toast lifted clear of the bar ({s['toastBottom']} over {s['top']})")
    shot(page, f"{size}-3-speaking")
    # a tape playing over a call: the deck rides above the bar, never on it
    tape = page.evaluate("""() => { const d = document.createElement('div'); d.id = 'tdeck';
      d.innerHTML = '<div class="tdhead">a recording</div>'; d.style.height = '60px'; document.body.appendChild(d);
      document.body.dataset.tape = 'on';
      const t = d.getBoundingClientRect(), b = document.querySelector('#fdbar').getBoundingClientRect();
      const r = { tb: t.bottom, bt: b.top }; d.remove(); delete document.body.dataset.tape; return r; }""")
    ok(tape["tb"] <= tape["bt"], f"a tape deck playing during the call sits above the bar ({tape})")
    page.evaluate("window.__fd.opts.onModeChange({ mode: 'listening' })")
    page.wait_for_timeout(3500)                      # the toast gone
    if mob:
        page.tap("#fdend")
    else:
        page.click("#fdend")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'ended'", timeout=5000)
    page.wait_for_function("/answered by/.test(document.querySelector('#fdline').textContent)", timeout=10000)
    s = page.evaluate(BAR)
    ok("Claude Haiku 5.5" in s["line"] and "$0.0061" in s["line"] and s["end"] == "Close" and s["go"] == "Call again",
       f"after the call: the model, the cost, Close and Call again ({s['line']!r})")
    if mob:
        ok(s["goH"] >= 44, f"Call again 44px tall ({s['goH']})")
    shot(page, f"{size}-4-ended")
    # the language picked after the call: said at once, for the next call
    page.select_option("#fdlang", "en")
    s = page.evaluate(BAR)
    ok("English speaks the next call" in s["line"] and s["lang"] == "en", f"a language picked: the bar says so at once ({s['line']!r})")
    shot(page, f"{size}-4a-language")
    page.click("#fdend")
    ok(page.evaluate(BAR)["hidden"], "Close puts the bar away")
    t_nocall(page, size, mob, seen)

    seen["token_code"] = 503
    page.evaluate("fdoorOpen()")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'failed'", timeout=5000)
    s = page.evaluate(BAR)
    ok("not set up" in s["line"] and s["go"] == "Retry", f"a failure on the bar, with Retry ({s['line']!r})")
    shot(page, f"{size}-5-failed")
    page.evaluate("fdoorClose()")
    # a line typed with no call, the call failing: the line back in the field
    say(page, "type to the receptionist")
    type_line(page, mob, "Is the example parcel here?")
    page.wait_for_function("document.querySelector('#fdbar').dataset.state === 'failed'", timeout=5000)
    t = page.evaluate(TYPE)
    ok(t["value"] == "Is the example parcel here?" and "not set up" in t["line"], f"no call {size}: the call failed, his line back in the field ({t['value']!r})")
    page.evaluate("fdoorClose()")
    ok(not seen["cdn"], f"nothing asked of a CDN ({seen['cdn']})")
    ok(not errs, f"no page error ({errs[:2]})")
    ctx.close()


# R3: the deck, its files served as they are (the demo: no server, no rows)
class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def deck_run(b, size, vp, mob, base):
    ctx = b.new_context(viewport=vp, is_mobile=mob, has_touch=mob, device_scale_factor=1)
    ctx.add_init_script("""localStorage.setItem("lcars.deck.gfx", JSON.stringify("low"));
      localStorage.setItem("lcars.deck.sound", JSON.stringify("off"));""")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(base + "/deck.html?demo", wait_until="domcontentloaded", timeout=120000)
    pg.wait_for_timeout(4000)

    def wait(js, timeout=60000):
        # polled from here, as deckvoice.py does (the deck starves an in-page poller)
        end = time.time() + timeout / 1000
        while time.time() < end:
            try:
                if pg.evaluate(js):
                    return True
            except Exception:
                pass
            pg.wait_for_timeout(200)
        return False

    if not wait("window.__deck && window.__deck.rows.size > 0", 120000):
        ok(False, f"R3 {size}: the deck booted")
        ctx.close()
        return
    # no picture is looked at until the last: the drawing taken out (a frame
    # of the ship in software WebGL is seconds), the frame loop's logic kept
    pg.evaluate("""(() => { const D = window.__deck; D.__draw = [D.renderer.render, D.composer && D.composer.render];
      D.renderer.render = (sc, cam) => { sc.updateMatrixWorld(); if (!cam.parent) cam.updateMatrixWorld(); };
      if (D.composer) D.composer.render = () => {}; })()""")
    F = "document.querySelector('#cframe').contentWindow"
    pg.evaluate("window.__deck.openConsole()")
    got = wait(f"{F}.eval('typeof fdDeck === \"object\" && !!fdDeck.cmds')", 60000)
    n = pg.evaluate(f"() => [{F}.eval('fdDeck.cmds.length'), window.__deck.DVCMDS.length]") if got else [0, 0]
    ok(got and n[0] == n[1] > 0, f"R3 {size}: the console in the deck's frame has the deck's orders from its load ({n})")
    if not got:
        ctx.close()
        return
    pg.evaluate("window.lcarsDeckBack()")
    tool = lambda name, a: json.loads(pg.evaluate(f"async ([n, a]) => await {F}.eval('window.__T ||= fdoorTools()')[n](a)", [name, a]))
    j = tool("screen_read", {})
    ok(j.get("surface") == "deck" and j.get("deck", {}).get("deck") and "entry" not in j and "view" not in j,
       f"R3 {size}: screen_read with the console sheet shut, the deck alone ({j})")
    j = tool("console_order", {"phrase": "map view"})
    ok(j.get("ran") and j.get("class") == "go" and wait("window.__deck.top", 5000), f"R3 {size}: a deck order run by console_order (the map) ({str(j)[:80]})")
    j = tool("console_order", {"phrase": "walking view"})
    ok(j.get("ran") and wait("!window.__deck.top", 5000), f"R3 {size}: and back to walking")
    j = tool("console_order", {"phrase": "architect"})
    ok(not j.get("ran") and j.get("class") == "no" and pg.evaluate("document.querySelector('#talk').classList.contains('hidden')"),
       f"R3 {size}: the architect is the captain's: not opened, a Run button ({str(j)[:80]})")
    pg.evaluate(f"{F}.eval('fdoorRunDrop(0)')")
    j = tool("go_to", {"view": "month"})
    up = wait("!document.querySelector('#console').classList.contains('hidden')", 5000)
    ok(j.get("ok") and up, f"R3 {size}: go_to with the sheet shut raises the console sheet ({j})")
    ok(wait(f"{F}.document.querySelector('#ov').classList.contains('on')", 5000), f"R3 {size}: the month open in it")
    j = tool("screen_read", {})
    ok(j.get("surface") == "deck" and j.get("deck", {}).get("sheet") == "console" and j.get("view") == "calendar",
       f"R3 {size}: screen_read with it up, the console's view and the deck's ({j})")
    r = pg.evaluate("""() => { const r = document.querySelector('#cframe').getBoundingClientRect();
      return { l: r.left, t: r.top, r: r.right, b: r.bottom, w: innerWidth, h: innerHeight }; }""")
    ok(r["l"] >= 0 and r["t"] >= 0 and r["r"] <= r["w"] + 1 and r["b"] <= r["h"] + 1 and r["r"] - r["l"] > 200,
       f"R3 {size}: the raised sheet inside the screen ({r})")
    if SHOTS:
        # a few frames of the ship drawn, then the drawing out again: the
        # canvas keeps the last, and the screenshot is not held up by the next
        pg.evaluate("(() => { const D = window.__deck; D.__stub = [D.renderer.render, D.composer && D.composer.render]; D.renderer.render = D.__draw[0]; if (D.composer) D.composer.render = D.__draw[1]; })()")
        pg.wait_for_timeout(6000)
        pg.evaluate("(() => { const D = window.__deck; D.renderer.render = D.__stub[0]; if (D.composer) D.composer.render = D.__stub[1]; })()")
        pg.wait_for_timeout(500)
    shot(pg, f"deck-{size}-console-raised")
    # a routine drafted with the console sheet shut: the sheet raised, the draft on it
    pg.evaluate(f"{F}.eval('closeOv()')")
    pg.evaluate("window.lcarsDeckBack()")
    wait("document.querySelector('#console').classList.contains('hidden')", 5000)
    j = tool("routine_draft", {"lines": RT_LINES})
    up = wait("!document.querySelector('#console').classList.contains('hidden')", 5000)
    ok(j.get("drafted") and up and wait(f"{F}.eval('rtSheetUp() && rt.sheet.fd')", 5000),
       f"routine {size}: drafted in the deck, the console sheet raised with the draft on it ({str(j)[:100]})")
    ok(not errs, f"R3 {size}: no page error ({errs[:2]})")
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    for size, vp, mob in (("phone", {"width": 393, "height": 852}, True), ("desk", {"width": 1280, "height": 800}, False)):
        run(b, size, vp, mob)
    b.close()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(pathlib.Path(__file__).resolve().parent.parent)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b = p.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for size, vp, mob in (("phone", {"width": 393, "height": 852}, True), ("desk", {"width": 1280, "height": 800}, False)):
        deck_run(b, size, vp, mob, f"http://127.0.0.1:{srv.server_address[1]}")
    b.close()
    srv.shutdown()
print("\nfrontdoor_ui: " + ("all passed" if not fails else f"{len(fails)} failed:\n  " + "\n  ".join(fails)))
sys.exit(1 if fails else 0)
