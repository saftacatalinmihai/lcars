#!/usr/bin/env python3
# test/targets.py (~20s, no server): the phone's tap targets (UI review
# slice 2, docs/design/ui-rules.md "Targets") in headless Chromium at an
# iPhone's size with touch, against perf.py's fake API. On the list, the
# reader, the editor, the ⋯ sheet, the filters drawer and the month, every visible
# control is probed where a finger lands: out from its middle, left, right,
# up and down, a pixel at a time, for as long as the points still hit the
# control itself (through its ::before hit area when it has one). The runs
# must reach 44px each way (a round 44px button passes), so a target short
# of 44 fails, and so does one cut short by a neighbour (named): two hit
# areas never overlap.
# A few are allowed less, each with its reason in SHORT. And the header's
# pills are 44px tall. On the same screens the rendered rules
# (docs/design/ui-rules.md): what is uppercase is Antonio (rule:uppercase),
# no key hint on a touch screen (rule:hints), and at 320px wide no sideways
# scroll (rule:reflow). And the list's rows two lines, 44 to 64px tall, at
# 390 and at 320 wide (rule:listrow). Antonio uppercase (rule:casing) and no
# middle-dot string (rule:dots) on those screens and the desk's.
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import perf
import code_fake
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

fails = []
def ok(c, msg):
    print(("ok   " if c else "FAIL ") + msg)
    if not c: fails.append(msg)

def xok(c, msg, until=None):
    """ok(), or for a rule a later slice fixes (ui-rules.md, "Every rule
    ships with its check"): failing is expected, passing fails (XPASS)."""
    if not until:
        return ok(c, msg)
    if c:
        ok(False, msg + f" - XPASS: it holds now, drop its UNTIL entry ({until})")
    else:
        print("xfail " + msg + f" (expected to fail until {until})")

# (rule, screen) -> the slice that makes it pass: checks failing today
UNTIL = {
    # the desk's day grid under a finger: a block's height is its time (half
    # an hour is 22px), so a finger's needs the grid's own scale, a slice of
    # its own (TODO.md); the phone's day is the agenda, whose rows pass
    ("targets", "the desk under a finger: the day"): "the desk's day grid under a finger",
    ("targets", "the desk under a finger: the day's agenda"): "the desk's day grid under a finger",
}

# left out of rule:uppercase, each with why
UPPER_SKIP = {
    # the classified block is not to be touched by these slices (Number
    # One's order of 24 Oct 2026); its face is for a slice that may
    "#edcls": "the editor's Classified chip, in the sans",
}

# rule:uppercase - every visible element whose own text is uppercased by CSS
UPPER = r"""(skip) => {
  const out = [];
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join('').trim();
    if (!/[a-z]/i.test(own)) continue;
    if (skip.some(q => el.closest(q))) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
    const cs = getComputedStyle(el);
    if (cs.textTransform !== 'uppercase' || cs.visibility === 'hidden') continue;
    if (/Antonio/.test(cs.fontFamily)) continue;
    out.push({ el: el.id ? '#' + el.id : el.tagName.toLowerCase() + '.' + el.className, text: own.slice(0, 24),
               face: cs.fontFamily.split(',')[0] });
  }
  return out;
}"""

# rule:casing - Antonio's one casing, computed: a visible text in the display
# face that is not uppercased, outside the captain's own words and the
# numerals rules.py's CASE_OK names (and a text with no lowercase letter);
# rule:dots - a visible text joined by middle dots, outside an entry's text
# CASE_SKIP is rules.py's CASE_OK, read from its source so the two never drift
import ast, re
CASE_SKIP = list(ast.literal_eval(re.search(r"^CASE_OK = (\{.*?^\})", (pathlib.Path(__file__).resolve().parent
    / "rules.py").read_text(), re.S | re.M).group(1))) + [".md"]
CASEDOTS = r"""(skip) => {
  const out = { casing: [], dots: [] };
  for (const el of document.querySelectorAll('body *')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join('').trim();
    if (!own) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || r.bottom < 0 || r.top > innerHeight || r.right < 0 || r.left > innerWidth) continue;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden') continue;
    const nm = (el.id ? '#' + el.id : el.tagName.toLowerCase() + '.' + el.className) + ' ' + own.slice(0, 30);
    if (/[a-z]/.test(own) && /Antonio/.test(cs.fontFamily) && cs.textTransform !== 'uppercase'
        && !skip.some(q => el.closest(q))) out.casing.push(nm);
    if (/\u00b7/.test(own) && !el.closest('.md')) out.dots.push(nm);
  }
  return out;
}"""

# Connected apps (openApps) with one app planted at the list's end (perf.py's
# fake journal has none), dated 2000 so no refresh lists it first: the
# later views read st.all[0] and st.view[0]
# a value's box (docs/design/variables.md): an entry reading a global, an
# undefined name and an error, its first value tapped; rows of low ids, so
# the planner's newest 48 are not among them
# a computer's thread whose turn failed, and one whose message never went
FAILED_JS = ("(() => { const t = chatNewThread(); t.msgs.push({ role: 'user', text: 'summarize last week' },"
             " { role: 'asst', parts: [{ t: 'text', s: 'Reading the week' }], err: 'claude exited with 1' },"
             " { role: 'user', text: 'try again', state: 'failed', why: 'offline' }); chatsOpen(t.id); })()")
# an engineer's thread with orders waiting for the seat: Number One's and his own
QUEUED_JS = (f"(() => {{ {code_fake.READY} const at = new Date(Date.now() - 180000).toISOString().slice(0, 19).replace('T', ' ');"
             " for (const [n, title, c] of [[1, 'No.1: [No.1] fix the valve', '[No.1] fix the valve'], [2, 'captain: check the boiler', 'check the boiler']]) {"
             f" const r = {{ id: 990000 + n, kind: 'crew_inbox', title: '{code_fake.NAME} ← ' + title, content: c, created_at_utc: at,"
             " last_modified_at_utc: at, deleted: 0, done_bool: 0, content_length: c.length }; st.all.unshift(r); st.byId.set(r.id, r); }"
             f" engInboxFollow(); chatsOpen(engThread('{code_fake.NAME}', 'Lt. Fake').id); }})()")
VAR_JS = "(async () => { const t = \"2000-01-02 09:00:00\"; if (!st.byId.has(4)) { const b = { created_at_utc: t, last_modified_at_utc: t, done_bool: 0, deleted: 0, value_int: 0, value_float: 0 }; const v = Object.assign({ id: 3, kind: kindOf(\"vars\"), title: \"Vars\", content: \"client:: Acme Ltd\\n\" }, b); const e = Object.assign({}, b, { id: 4, kind: \"personal_log\", title: \"Order\", content: \"Ordered {=value} each for {=client}. {=zzq} {=1/0}\\n\\n\" + \"A line of the entry\\u0027s own text, long enough to wrap on a phone and hold the box over words alone.\\n\\n\".repeat(6), value_float: 79.4 }); st.all.push(e, v); st.byId.set(3, v); st.byId.set(4, e); st.bodyGen++; } closeOv(); select(4); setRead(true); await new Promise(r => setTimeout(r, 300)); document.querySelector(\"#rd_content button.var\").click(); })()"
APPS_JS = "(() => { const t = \"2000-01-01 09:00:00\"; if (!st.byId.has(990001)) { const r = { id: 990001, kind: \"mcp_client\", title: \"Claude (claude.ai)\", content: \"redirect:: claude.ai\\nscopes:: journal.read\\nfirst signed in 2026-11-08 09:00\\n\", created_at_utc: t, last_modified_at_utc: t, done_bool: 0, deleted: 0 }; st.all.push(r); st.byId.set(r.id, r); } openApps(); })()"

# rule:hints - a key named on a touch screen: a visible <kbd>. (A line ending
# in "· K", the pickers' old hint, went with the dots, 0.408.13: no visible
# text holds a dot, [dots] below, so it could not be met.)
KEYHINT = r"""() => {
  const out = [];
  // on screen and on top: a drawer slid out of view, or a sheet over it, is not shown
  const shown = el => { const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    const x = Math.min(innerWidth - 1, Math.max(0, r.left + r.width / 2)), y = Math.min(innerHeight - 1, Math.max(0, r.top + r.height / 2));
    const h = document.elementFromPoint(x, y);
    return !!h && (h === el || el.contains(h) || h.contains(el)); };
  // the voice orders' list (.vsays) sets the phrases to say in <kbd>, HTML's
  // "user input", voice included: words, never a key
  for (const k of document.querySelectorAll('kbd'))
    if (!k.closest('.vsays') && shown(k)) out.push({ kbd: k.textContent.slice(0, 12) });
  return out;
}"""

# selector -> [width, height] its hit area must reach instead of 44x44, and why
# the planner's blocks, given to the newest 48 rows of perf.py's journal (it has
# none): spans of 3 to 27 days from a month back to three months ahead
STAR3_JS = "(async () => { sc.mode = '3d'; openStars(); for (let k = 0; k < 300 && !(sc.v3 && !sc.job); k++) await new Promise(r => setTimeout(r, 100)); starSelect(0); })()"
# Details' Start pane (entry-time-nudge AC-7): the editor's picker, its
# steps, now and clear both under a finger, scrolled into the editor's own
# scroller (scrollIntoView would also scroll the phone's panes sideways)
DET_JS = ("(() => { select(st.view[0].id); editKey(); $('#eddet').open = true; detPane('sd'); const b = $('#edbody');"
          " b.scrollTop += $('.dpane[data-dp=sd]').getBoundingClientRect().top - b.getBoundingClientRect().top - 60; })()")
# the time sheet (entry-time-nudge AC-2): the newest row given 09:10-10:00 on
# its written day, read, the sheet up on Start
TIMES_JS = ("(() => { closeOv(); closeEditor(); const r = st.view[0], d = parseUtc(r.created_at_utc); d.setHours(9, 10, 0, 0);"
            " r.start_date = fmtUtc(d); d.setHours(10, 0); r.end_date = fmtUtc(d); select(r.id); setRead(true); openTimes(r); })()")
PLAN_JS = "(() => { const td = calToday(); st.all.slice(0, 48).forEach((e, i) => { const a = calShiftDays(td, (i * 11) % 120 - 30); e.start_date = fmtUtc(calDate(a)); e.end_date = fmtUtc(new Date(calDate(calShiftDays(a, 2 + i % 25)).getTime() + 86399e3)); }); openPlanner(); })()"

SHORT = {
    # a block's width is its time (a day in a quarter is 4px): its height is the
    # 44px target, and its row in the Ahead list under the chart is its full twin
    ".plb": [4, 44],
    # an outline's lines are 24.5px apart: 44 across, as tall as the gap allows
    ".md button.task": [44, 24],
    ".fbtn": [44, 24],
    # kind chips wrap in rows 6px apart, each taking half the gap: 40 tall
    ".kc": [44, 40],
}

PROBE = r"""(short) => {
  const sel = 'button,a[href],[role=button],select,input[type=checkbox],input[type=radio],summary';
  const out = [];
  const name = el => el.id ? '#' + el.id
    : el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
      ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const shown = el => {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.pointerEvents !== 'none';
  };
  // a checkbox's or a radio's <label> is its hit area: a tap on it toggles
  // the box (HTML's activation behaviour); a select's is not (a tap on its
  // label only focuses it, the picker does not open)
  const mine = (el, x, y) => { const h = document.elementFromPoint(x, y);
    return h && (h === el || el.contains(h)
      || (/^(checkbox|radio)$/.test(el.type) && [...(el.labels || [])].some(l => l.contains(h)))); };
  for (const el of document.querySelectorAll(sel)) {
    // a row is a target of its own, far taller than 44; the play button and
    // the day's Read are the controls a list row holds
    if (el.matches('.item') || (el.closest('.item') && !el.matches('.tplay'))) continue;
    // a link in prose, an entry's or Statistics' sentences: WCAG 2.5.8's inline exception
    // and a value worked out in a sentence ({=...}): the same inline text
    if (el.matches('.md a, .md a *, .md button.var, .sins a')) continue;
    if (!shown(el)) continue;
    let r = el.getBoundingClientRect();
    let cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    if (cx < 0 || cy < 0 || cx >= innerWidth || cy >= innerHeight) continue;
    // under a sheet, a fixed bar or off its scroller: not a target on this screen
    if (!mine(el, cx, cy)) continue;
    let w = 44, h = 44;
    for (const k in short) if (el.matches(k)) [w, h] = short[k];
    // the run of points that hit it, out from its middle along each axis: a
    // hit area need not be centred (the fold caret's reaches into the margin)
    const run = (dx, dy) => {
      let n = 0, by = null;
      while (n < 60) {
        const x = cx + dx * (n + 1), y = cy + dy * (n + 1);
        if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return [n, 'edge'];
        if (!mine(el, x, y)) { const t = document.elementFromPoint(x, y); by = t && t.closest(sel); break; }
        n++;
      }
      return [n, by];
    };
    const measure = () => {
      const l = run(-1, 0), rr = run(1, 0), u = run(0, -1), d = run(0, 1);
      // a run cut by the screen's edge counts to the edge: a finger cannot go past it
      const fw = l[0] + rr[0] + 1, fh = u[0] + d[0] + 1;
      const edge = [l, rr, u, d].some(x => x[1] === 'edge');
      const by = [l, rr, u, d].map(x => x[1]).find(x => x && x !== 'edge' && x !== el);
      return { fw, fh, ok: edge ? (fw >= w - 1 || l[1] === 'edge' || rr[1] === 'edge') && (fh >= h - 1 || u[1] === 'edge' || d[1] === 'edge')
                               : fw >= w - 1 && fh >= h - 1, by };
    };
    let m = measure();
    if (!m.ok) {
      // half under the bottom bar or off its scroller: looked at again in the
      // middle of its scroller, where a finger would take it
      el.scrollIntoView({ block: 'center', inline: 'nearest' });
      r = el.getBoundingClientRect(); cx = r.left + r.width / 2; cy = r.top + r.height / 2;
      m = measure();
    }
    if (m.ok) continue;
    out.push({ el: name(el), text: (el.getAttribute('aria-label') || el.textContent || '').trim().slice(0, 24),
               box: Math.round(r.width) + 'x' + Math.round(r.height), hit: m.fw + 'x' + m.fh, need: w + 'x' + h,
               under: m.by ? name(m.by) : '' });
  }
  return out;
}"""

# rule:listrow (ui-rules.md, "The phone's list row"): every list row on
# screen two lines, 44 to 64px tall, its title on one line
LISTROW = r"""() => {
  const L = document.querySelector('#list').getBoundingClientRect(), out = [];
  for (const it of document.querySelectorAll('#list .item')) {
    const r = it.getBoundingClientRect();
    if (r.height < 1 || r.bottom < L.top || r.top > innerHeight) continue;
    const t = it.querySelector('.t'), th = t.getBoundingClientRect().height;
    const lh = parseFloat(getComputedStyle(t).lineHeight);
    out.push({ id: it.dataset.id, h: Math.round(r.height), titleLines: Math.round(th / lh) });
  }
  return out;
}"""

# the row with a long kind name, a reading and done (rows[1], below): the
# kind's name gives way, so its last flag ends inside the kind's line with
# nothing clipped, and the text keeps a third of the text column (at 390;
# at 320 the flags only). perf.py's own kinds are short and hid this.
LONGKIND = r"""(id) => {
  const it = document.querySelector(`#list .item[data-id="${id}"]`);
  if (!it) return null;
  const m = it.querySelector('.m'), last = m.lastElementChild, sn = it.querySelector('.sn');
  return { lastIn: last.getBoundingClientRect().right <= m.getBoundingClientRect().right + 0.5,
           last: last.textContent, clipped: m.scrollWidth > m.clientWidth + 1,
           sn: Math.round(sn.getBoundingClientRect().width), col: Math.round(it.querySelector('.t').getBoundingClientRect().width) };
}"""

# a search typed: each row's text is an excerpt of one line, and its first
# highlight must show inside the text's box, not past the ellipsis: its first
# letters (20px of it, or all of a shorter one) clear of the ellipsis's 12px
SEARCHHIT = r"""() => {
  const L = document.querySelector('#list').getBoundingClientRect(), out = [];
  for (const it of document.querySelectorAll('#list .item')) {
    const r = it.getBoundingClientRect(), sn = it.querySelector('.sn'), mk = sn && sn.querySelector('mark');
    if (r.height < 1 || r.top < L.top || r.bottom > innerHeight || !mk) continue;
    const b = sn.getBoundingClientRect(), m = mk.getBoundingClientRect();
    out.push({ id: it.dataset.id, raw: /\]\(|https?:|[\[\]]/.test(sn.textContent), inside: m.left >= b.left - 0.5 && m.left + Math.min(20, m.width) <= b.right - 12, text: sn.textContent.slice(0, 30), sn: Math.round(b.width), at: Math.round(m.left - b.left), meta: it.querySelector('.m').textContent });
  }
  return out;
}"""

def listrow(pg, width):
    rs = pg.evaluate(LISTROW)
    bad = [x for x in rs if not (44 <= x["h"] <= 64) or x["titleLines"] != 1]
    for x in bad[:6]:
        print("       " + json.dumps(x))
    ok(len(rs) >= 6 and not bad, f"rule:listrow at {width}: every list row on screen 44-64px, its title one line "
       f"({len(rs)} rows, {sorted(set(x['h'] for x in rs))}px)")
    lk = pg.evaluate(LONGKIND, rows[1]["id"])
    ok(lk and lk["lastIn"] and not lk["clipped"] and lk["last"] == "done",
       f"rule:listrow at {width}: a long kind name gives way, its reading and done whole on line 2 ({lk})")
    pg.fill("#q", "plants")
    pg.wait_for_timeout(700)
    hits = pg.evaluate(SEARCHHIT)
    out = [x for x in hits if not x["inside"] or x["raw"]]
    for x in out[:4]:
        print("       " + json.dumps(x))
    ok(len(hits) >= 3 and not out, f"rule:listrow at {width}: a search's hit shows on each row's one line, "
       f"no link markup in it ({len(hits) - len(out)} of {len(hits)} rows)")
    ok(any(x["id"] == str(rows[2]["id"]) for x in hits),
       f"rule:listrow at {width}: the row whose hit is inside a link's text is among them")
    pg.fill("#q", "")
    pg.wait_for_timeout(700)
    if width >= 390:
        ok(lk and lk["sn"] * 3 >= lk["col"], f"rule:listrow at {width}: after a long kind name the text keeps a third "
           f"of the text column ({lk and lk['sn']} of {lk and lk['col']}px)")

# a made-up walk template and a use() button for it in the reader's entry
# (template-calls.md 8.2): its pill measured and checked like any control
WALK = {"id": 990011, "kind": "template", "title": "Walk", "value_int": 0, "value_float": 0, "done_bool": 0, "deleted": 0,
        "created_at_utc": "2000-01-01 09:00:00", "last_modified_at_utc": "2000-01-01 09:00:00", "start_date": "", "end_date": "",
        "content": "input:: k choice(walk|bo_walk) \"Kind\" = walk\ninput:: when time \"When\" = now\nkind:: {=k}\nstart:: {=when}\n\n{=when}\n"}
WALK["content_length"] = len(WALK["content"])
USE_LINE = '{=use([[Walk]] as "Bo walk starts", k: bo_walk)}\n\n'
# a made-up template that changes another entry (template-writes.md): its
# check sheet, a change row, a made row and a none-open row with Pick...
CHG = dict(WALK, id=990012, title="Close and note")
rows = perf.journal(300) + [WALK, CHG]
CHG["content"] = ("kind:: note\ntitle:: Handover\nchange:: #%d, done: yes, end: 07:00\n"
                  "change:: latest(kind: zz_none, open: yes, days: 2), end: 07:00\n\nHandover.\n") % rows[3]["id"]
CHG["content_length"] = len(CHG["content"])
CHG_JS = "closeEditor(); useTemplate(st.byId.get(990012))"
# a made-up template made once per project ticked (template-writes.md 2):
# its sheet's choices toggles, two lit
EACH = dict(WALK, id=990013, title="Review per project",
            content="input:: proj choices(alpha|beta|gamma) \"Projects\" = alpha, beta\neach:: proj\nkind:: task\ntitle:: Review {=proj}\n\nx\n")
EACH["content_length"] = len(EACH["content"])
rows.append(EACH)
EACH_JS = "closeOv(); closeEditor(); useTemplate(st.byId.get(990013))"
# an entry with an outline: TODO and DONE toggles, a branch's fold caret,
# and a running stopwatch in the reader's meta line
rows[0]["content"] = ("- TODO water the plants\n- a branch\n  - its leaf\n  - another\n"
                      "- DONE the other\n\n" + USE_LINE + rows[0]["content"])
rows[0]["content_length"] = len(rows[0]["content"].encode())
rows[0]["start_date"] = "2026-09-25 09:00:00"
# rule:listrow's hard rows: a long kind name, a reading and done; and a
# search's hit inside a link's text (the excerpt cut must not split the link)
rows[2]["content"] = "I read [the article on plants](https://example.com/plants-article) today, then slept."
rows[2]["content_length"] = len(rows[2]["content"].encode())
rows[1].update(kind="a_rather_long_kind_name_here", value_float=6.5, value_int=0, done_bool=1, deleted=0, start_date="")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport=perf.PHONE, has_touch=True, is_mobile=True, device_scale_factor=2)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.route(perf.BASE + "/engineer**", code_fake.serve)
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    ok(pg.evaluate("matchMedia('(pointer:coarse)').matches"), "the page sees a finger (pointer:coarse)")

    def screen(name, rules=True):
        bad = pg.evaluate(PROBE, SHORT)
        for x in bad:
            print("       " + json.dumps(x))
        # rule:targets (ui-rules.md, "Targets")
        xok(not bad, f"{name}: every control's hit area is 44px (or SHORT's), none under a neighbour's",
            UNTIL.get(("targets", name)))
        if rules:
            rendered(name)

    def rendered(name):
        # rule:uppercase: what is shouted is Antonio's, computed
        up = pg.evaluate(UPPER, list(UPPER_SKIP))
        for x in up[:6]:
            print("       " + json.dumps(x))
        xok(not up, f"{name}: every visible uppercase text is in Antonio ({len(up)} not)",
            UNTIL.get(("uppercase", name)))
        # rule:hints: a touch screen shows no key hint
        kh = pg.evaluate(KEYHINT)
        for x in kh[:6]:
            print("       " + json.dumps(x))
        xok(not kh, f"{name}: no key hint shown on a touch screen ({len(kh)})",
            UNTIL.get(("hints", name)))
        casedots(name)

    def casedots(name):
        cd = pg.evaluate(CASEDOTS, CASE_SKIP)
        ok(not cd["casing"], f"rule:casing on {name}: what is in Antonio is uppercase ({cd['casing'][:4]})")
        until = UNTIL.get(("dots", name))
        # the expected failure covers the palette's notes alone: any other dot there fails now
        left = [d for d in cd["dots"] if until and d.startswith("span.pkl ")]
        ok(len(left) == len(cd["dots"]), f"rule:dots on {name}: none but UNTIL's "
           f"({[d for d in cd['dots'] if d not in left][:4]})")
        xok(not left, f"rule:dots on {name}: no middle-dot string ({cd['dots'][:4]})", until)

    # the views past the six screens: (name, how its button opens it, ms to
    # settle, what the screen's middle must be inside once it is up)
    VIEWS = (("a new entry", "newEntry()", 700, "#editpane"), ("Tasks", "showAs('tasks')", 900, "#tkrows"),
             ("Statistics", "openStats()", 1200, "#dlg"), ("the chats", "chatsOpen()", 900, "#chrows"),
             ("the help", "helpDoor()", 700, "#v_gest"), ("the palette", "openPalette()", 500, "#dlg"),
             ("Reports", "openReports()", 900, "#rprows"),
             ("Connected apps", APPS_JS, 900, "#caprows"), ("the graph", "openGraph()", 1500, "#gcanvas"),
             ("the Day view", "openDay(dayKey(st.view[0].created_at_utc))", 900, "#dayout"),
             # the code view (code-pairing.md): each step, by what its controls call
             ("the code's list", code_fake.LIST, 900, "#codrows"),
             ("the code's diff", code_fake.DIFF_JS, 900, "#codcode"),
             ("the code's lines picked", code_fake.PICKED, 900, "#codfoot"),
             ("the code's file", code_fake.FILE_JS, 900, "#codcode"),
             ("the code following", code_fake.FOLLOW, 900, ".codjust"),
             ("the review band", code_fake.REVIEW, 900, "#codrevb"),
             ("the code pinned", code_fake.PINNED, 900, "#codrevb"),
             ("the code paused", code_fake.PAUSED, 900, "#codfollow"),
             ("the code's sheet", code_fake.SHEET, 900, "#codscrim .chsheet"),
             ("the code's commits", code_fake.COMMITS, 900, "#codrows"),
             ("a commit's files", code_fake.COMMIT, 900, "#codrows"),
             ("the code's tour", code_fake.TOUR, 900, "#codrows"),
             ("a stop of the tour", code_fake.STOP, 900, "#codstop"),
             # Number One's question by data (no1-questions-in-chat, AC-2): its card over the box
             ("a question by data", code_fake.QUESTION, 900, ".chqcard"),
             ("an approval by data", code_fake.APPROVAL, 900, ".chqcard"),
             # a failed turn's Retry and a queued order's Open (chat-rebuild.md 5.3, CO-9 and F)
             ("a failed turn", FAILED_JS, 900, ".chth .chlog"),
             ("a queued order", QUEUED_JS, 900, ".chth .chlog"),
             ("a value's box", VAR_JS, 900, "#varpop"),
             ("the check sheet", CHG_JS, 700, "#tplRows"),
             ("the choices sheet", EACH_JS, 700, "#dlg .tplchs"),
             ("a Details pane", DET_JS, 700, ".dpane[data-dp=sd] .dtpick"),
             ("the time sheet", TIMES_JS, 700, "#dlg.times .dtpick[data-pick=rs]"),
             ("a failed time write", TIMES_JS.replace("openTimes(r);", 'openTimes(r); ts.state = "fail"; tsPaint();'), 700, "#ts_st .mini"),
             # the planner, over blocks given to the newest rows here (perf.py's journal has
             # none): last (below), since the rows keep their dates for the views after it
             # the list pane's no-link and first-run states (console-polish, AC-8),
             # drawn by the page's own functions over a long host and an empty
             # journal lent for the paint; the planner's step redraws the list
             # and the header before it gives the rows their dates
             ("the no-link pane", perf.PANE_DOWN, 400, "#bRetry"),
             ("the first-run pane", perf.PANE_NEW, 400, "#bNewFirst"),
             ("the planner", "refresh(); paintHeadStat(st.all[0].created_at_utc); " + PLAN_JS, 900, "#plbody"))

    # a view is up when its element has a size and the screen's point at its
    # top middle is inside it (nothing over it)
    UP = """q => { const e = document.querySelector(q), r = e && e.getBoundingClientRect();
      return !!r && r.width > 0 && r.height > 0 && !!document.elementFromPoint(r.left + r.width / 2,
        Math.min(innerHeight - 1, r.top + 2))?.closest(q); }"""

    # the agenda under the month, the week and the day; the desk's calendar
    # (the desk under a finger) is columns, with no agenda to scroll to
    MAG = "(() => { const m = document.querySelector('.mag'); if (m) m.scrollIntoView(); })()"

    # Uhura's "1px borders" (chat-rebuild.md 5.5, point 0): a chip's, +'s,
    # the unlit Send's and the toast's ANSWER edge is the fill's own on the
    # black field; a border that draws (a width and a colour not clear) fails
    INKED = r"""sel => { const es = [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length);
      return es.length ? es.flatMap(e => { const cs = getComputedStyle(e);
        return ['top', 'right', 'bottom', 'left'].filter(k => parseFloat(cs['border-' + k + '-width']) > 0 &&
          !/rgba\([^)]*,\s*0\)|transparent/.test(cs['border-' + k + '-color'])).map(k => sel + ' ' + k + ' ' + cs['border-' + k + '-color']); })
        : [sel + ' not on screen']; }"""

    def inked(name, sels):
        found = [x for sel in sels for x in pg.evaluate(INKED, sel)]
        ok(not found, f"{name} at {pg.viewport_size['width']}px: each of {', '.join(sels)} on screen, no border drawn ({found})")

    def asked(name):
        """An ask's card drawn from the data (its choices, never the screen's
        chips), the page no wider than the screen, the message box on it."""
        a = pg.evaluate("""() => { const c = [...document.querySelectorAll('.chqcard')].find(x => !x.hidden);
          const m = c ? c.closest('.chth') || c.parentElement : document, b = m.querySelector('.chbox').getBoundingClientRect();
          return { n: m.querySelectorAll('.chqcard .oqc[data-l]').length, chips: m.querySelectorAll('.chqcard .chqopt').length,
                   wide: document.scrollingElement.scrollWidth - innerWidth,
                   box: b.height > 0 && b.top >= 0 && b.bottom <= innerHeight && b.left >= 0 && b.right <= innerWidth }; }""")
        ok(a["n"] == (2 if "question" in name else 3) and not a["chips"] and a["wide"] <= 0 and a["box"],
           f"{name} at {pg.viewport_size['width']}px: the card's choices from the data, no wider than the screen, the box on it ({a})")
        inked(name, [".chqcard .oqc"])

    def foot(name):
        """The thread's foot (chat-rebuild.md 5.4): the toast clear of the
        composer and the last message (ruling 2), ‹ one fill on a phone and
        none beside the list (ID-6, LA-2), the box a fill alone (CO-1)."""
        pg.evaluate("toast('Number One is waiting on your answer', false, { label: 'Answer', fn() {} })")
        pg.wait_for_timeout(700)
        inked(name, ["#dlg .chth .chplus", "#dlg .chth .chsend:not(.lit)", "#toast .tact"])
        f = pg.evaluate(r"""() => { const R = e => e && e.getBoundingClientRect(), th = document.querySelector('#dlg .chth');
          const meet = (a, b) => !!a && !!b && a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
          const ms = th.querySelectorAll('.chlog .chm'), t = R(document.getElementById('toast')), bk = th.querySelector('.chhdr .chback');
          const bs = getComputedStyle(bk), xs = getComputedStyle(th.querySelector('.chbox'));
          return { comp: meet(t, R(th.querySelector('.chcomp'))), last: meet(t, R(ms[ms.length - 1])),
                   back: bs.display === 'none' ? 'hidden' : /rgba\(0, 0, 0, 0\)|transparent/.test(bs.backgroundColor) ? 'none' : 'fill',
                   box: xs.boxShadow + '|' + xs.resize }; }""")
        pg.evaluate("hideToast()")
        w = pg.viewport_size["width"]
        ok(not f["comp"] and not f["last"], f"{name} at {w}px: the toast meets neither the composer nor the last message ({f})")
        ok(f["back"] == ("hidden" if w >= 600 else "fill"), f"{name} at {w}px: ‹ a fill on a phone, none beside the list ({f})")
        ok(f["box"] == "none|none", f"{name} at {w}px: the box a fill alone, no shadow, no grip ({f})")

    def timestoast(name):
        """The time sheet's Undo toast (entry-time-nudge, visual review 3):
        up after a write, it meets none of the sheet's buttons, so a second
        nudge straight after lands on its step."""
        pg.evaluate("toast('Workshop notes 08:55–10:00, 1h 5m', false, { label: 'Undo', fn() {} })")
        pg.wait_for_timeout(700)
        hit = pg.evaluate(r"""() => { const R = e => e.getBoundingClientRect(), t = R(document.getElementById('toast'));
          return [...document.querySelectorAll('#dlg.times button')].filter(b => b.getClientRects().length).filter(b => { const r = R(b);
            return r.left < t.right && r.right > t.left && r.top < t.bottom && r.bottom > t.top; }).map(b => b.textContent); }""")
        pg.evaluate("hideToast()")
        ok(not hit, f"{name} at {pg.viewport_size['width']}px: an Undo toast up covers none of its buttons ({hit})")

    # console-polish, AC-12: where quick capture's actions are drawn (under the
    # kinds and the tags, inside the dialog) and whether its key hint shows
    QCAP = """() => { const R = s => document.querySelector(s).getBoundingClientRect(), d = R('#dlg');
      const below = Math.max(R('#qc_kinds').bottom, R('#qc_tags').bottom), bs = ['#qc_full', '#qc_cancel', '#qc_ok'].map(R);
      const h = document.querySelector('#dlg .hint .kbonly');
      return { under: bs.every(r => r.height > 0 && r.top >= below - 0.5),
               inside: bs.every(r => r.left >= d.left - 0.5 && r.right <= d.right + 0.5 && r.bottom <= Math.min(d.bottom, innerHeight) + 0.5),
               hint: !!h && h.getClientRects().length > 0 }; }"""

    # console-polish, AC-8: the pane's no-link and first-run states as drawn -
    # the page no wider than the screen, the state's buttons 44px each way
    # under a finger, the words by the cause and by the device
    PANE = """() => { const e = document.querySelector('#list .empty');
      return { wide: document.scrollingElement.scrollWidth - innerWidth, text: e ? e.innerText : '',
               inside: !!e && e.getBoundingClientRect().right <= innerWidth + 0.5,
               btns: e ? [...e.querySelectorAll('button')].map(b => { const r = b.getBoundingClientRect();
                 return [b.textContent.trim(), Math.round(r.width), Math.round(r.height), r.left >= 0 && r.right <= innerWidth]; }) : [] }; }"""

    def pane(name):
        w = pg.viewport_size["width"]
        finger = pg.evaluate("matchMedia('(pointer:coarse)').matches")
        s = pg.evaluate(PANE)
        want = ["Retry", "Settings"] if "no-link" in name else ["Write the first entry"]
        ok(s["wide"] <= 0 and s["inside"], f"AC-8: {name} at {w}px is no wider than the screen ({s['wide']}px over)")
        ok([b[0] for b in s["btns"]] == want and all(b[3] and (not finger or (b[1] >= 44 and b[2] >= 44)) for b in s["btns"]),
           f"AC-8: {name} at {w}px: its buttons on the screen{', 44px each way under a finger' if finger else ''}: {s['btns']}")
        if "no-link" in name:
            ok("journal.a-rather-long-subdomain.example did not answer" in s["text"],
               f"AC-8: {name} at {w}px names the long host in its sentence: {s['text']!r}")
        else:
            line = ("Press n, or the button, to begin." if not pg.evaluate("matchMedia('(hover:none)').matches")
                    else "Tap the button to begin." if pg.evaluate("deskLay()") else "Tap New below to begin.")
            ok(line in s["text"], f"AC-5: {name} at {w}px says how to begin by this device ({line!r}): {s['text']!r}")

    def walk(each):
        """The six screens, then VIEWS, each handed to `each` once it is up."""
        pg.evaluate("closeOv(); closeEditor(); closeDrawer()")
        pg.wait_for_timeout(300)
        each("the list")
        pg.evaluate("select(st.view[0].id)")
        pg.wait_for_timeout(700)
        each("the reader")
        ok(pg.locator("#rd_content button.varcall").count() == 1, "the reader shows the use() button among its controls")
        # the yeoman's title by the title: a proposal planted in the page, the
        # open row's title lent for the look and given back
        lent = pg.evaluate("""() => { const t = st.sel.title, id = st.sel.id;
          const rep = { id: 9999999, kind: "crew_yeoman", title: "Title for #" + id, deleted: 0, last_modified_at_utc: "2026-11-05 08:00:00",
            created_at_utc: "2026-11-05 08:00:00", content: "x\\n\\ntitle " + id + " to a walk round the lake with the dog\\n" };
          st.all.unshift(rep); st.byId.set(rep.id, rep); st.sel.title = ""; ytPaint(); return t; }""")
        pg.wait_for_timeout(200)
        ok(pg.locator("#rd_yt [data-yt=dismiss]").count() == 1, "the reader shows the yeoman's strip")
        each("the yeoman's title")
        pg.evaluate("""t => { st.sel.title = t; st.byId.delete(9999999); st.all.shift(); ytPaint(); }""", lent)
        pg.click("#rwmode button[data-v=edit]")
        pg.wait_for_timeout(500)
        each("the editor")
        # the receptionist's held changes (receptionist-console.md C): the
        # strip over the text, its Save and Undo; dropped unsaved after
        pg.evaluate("fdoorHold(); markDirty(false); fdoorHeldNote('text added', null)")
        pg.wait_for_timeout(200)
        ok(pg.evaluate("!document.querySelector('#fdheld').hidden"), "the editor shows the receptionist's strip")
        each("the receptionist's strip")
        # and its bar minimised to the chip over the editor (R1's addendum)
        # the editor from its top: a screen above may have scrolled a control
        # into the middle of its scroller, where the chip floats over it
        pg.evaluate("$('#edbody').scrollTop = 0")
        pg.evaluate("fdoor.state = 'listening'; fdoor.line = 'adding a line to the entry'; fdoor.auto = 'mini'; fdoorPaint()")
        pg.wait_for_timeout(300)
        ok(pg.evaluate("getComputedStyle(document.querySelector('#fdexpand')).display !== 'none'"), "the receptionist's chip is up")
        each("the receptionist's chip")
        pg.evaluate("fdoor.state = 'off'; fdoor.auto = ''; fdoor.line = ''; fdoorPaint()")
        pg.evaluate("fdoorHeldDrop(); setForm(st.sel); setClean()")
        pg.evaluate("closeEditor()")
        pg.wait_for_timeout(400)
        pg.click("#bMore")
        pg.wait_for_timeout(500)
        each("the ⋯ sheet")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(400)
        # the desk's filters are a column, on every screen above: no drawer
        if not pg.evaluate("deskLay()"):
            pg.click("#bFilters")
            pg.wait_for_timeout(500)
            each("the filters drawer")
        # the month (UI review slice 4, rule:month): the dot grid's days, the
        # arrows, the scales, and the chosen day's agenda under the grid with its rows
        pg.evaluate("closeDrawer()")
        pg.wait_for_timeout(300)
        pg.evaluate("calOpen('month', dayKey(st.all[0].created_at_utc))")
        pg.wait_for_timeout(500)
        each("the month")
        pg.evaluate(MAG)
        pg.wait_for_timeout(300)
        each("the month's agenda")
        # the week and the day (the design pass's slice 4, rule:weekday): the
        # month's strip for seven days, the chosen day's agenda, the day's free rows
        pg.evaluate("calOpen('week', dayKey(st.all[0].created_at_utc))")
        pg.wait_for_timeout(500)
        each("the week")
        pg.evaluate(MAG)
        pg.wait_for_timeout(300)
        each("the week's agenda")
        pg.evaluate("calOpen('day', dayKey(st.all[0].created_at_utc))")
        pg.wait_for_timeout(500)
        each("the day")
        pg.evaluate(MAG)
        pg.wait_for_timeout(300)
        each("the day's agenda")
        # the day's free runs opened into an hour a row (calDayUnfold), every
        # one of them a target, on a day ahead with nothing in it
        pg.evaluate("""() => { let d = calShiftDays(calToday(), 9);
            while ((calIndex().get(d) || []).length || (calSchedIndex().get(d) || []).length) d = calShiftDays(d, 1);
            calOpen('day', d); calDayUnfold(0, 24); const m = document.querySelector('.mag'); if (m) m.scrollIntoView(); }""")
        pg.wait_for_timeout(400)
        each("the day's hours")
        pg.evaluate("closeOv()")
        pg.wait_for_timeout(300)
        # select mode (the design pass's slice 5, rule:select): the bar's
        # All, Done and Recipe, and the other actions in the list's foot
        pg.evaluate("pickMode(true); pickToggle(st.view[0].id); pickToggle(st.view[1].id)")
        pg.wait_for_timeout(400)
        each("select mode")
        pg.evaluate("pickMode(false)")
        pg.wait_for_timeout(300)
        # the rest of the views, as axe.py walks them on the desk (slice G):
        # each opened by the function its button calls, at the phone's size
        for name, js, ms, up in VIEWS:
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(200)
            pg.evaluate("closeOv(); closeEditor(); closeDrawer()")
            pg.wait_for_timeout(300)
            pg.evaluate(js)
            pg.wait_for_timeout(ms)
            # `ms` is the floor, not the verdict: run.sh's screens stage runs
            # this beside axe.py's and duo.py's Chromiums, and on a loaded box
            # a sheet was still not on top after its fixed wait (a different
            # one each run, on main too: TODO's 2026-12-11 item). So poll for
            # it, bounded, and give one that came late a moment to settle
            # before its controls are measured.
            if not pg.evaluate(UP, up):
                try:
                    pg.wait_for_function(UP, arg=up, polling=100, timeout=8000)
                    pg.wait_for_timeout(300)
                except PlaywrightTimeout:
                    pass
            ok(pg.evaluate(UP, up), f"{name} is up at {pg.viewport_size['width']}px ({up} shown, on top)")
            if name in ("the no-link pane", "the first-run pane"):
                pane(name)
            if name == "a new entry":
                # console-polish, AC-10: the heading's one line holds its letters
                # whole (no descender shaved), and a long one is cut with an ellipsis
                hd = pg.evaluate("""() => { const h = $('#e_head'), v = h.value; h.value = 'Typography gy';
                  const r = [h.scrollHeight, h.clientHeight, getComputedStyle(h).textOverflow]; h.value = v; return r; }""")
                ok(hd[0] <= hd[1] and hd[2] == "ellipsis", f"AC-10: the editor's heading is drawn whole at {pg.viewport_size['width']}px: {hd}")
            if name == "Tasks":
                # the design pass's slice 2: every row's tick a 44px target of
                # its own, the row's open button beside it never under it
                tk = pg.evaluate("""() => [...document.querySelectorAll('#tkrows .tktick')].slice(0, 12).map(b => {
                    const r = b.getBoundingClientRect(), o = b.closest('.tkrow').querySelector('.tkopen').getBoundingClientRect();
                    return [Math.round(r.width), Math.round(r.height), r.right <= o.left + 0.5]; })""")
                ok(tk and all(w >= 44 and h >= 44 and apart for w, h, apart in tk),
                   f"Tasks: each row's tick is 44px each way, apart from the row's open button ({tk[:3]})")
                # rule:layouts, the pane's switch (views-as-layouts.md 4.6): at rest a
                # phone upright draws its lit tab alone, a pill 44px each way that
                # says it is a fold; opened, five segments, each 44px tall, the
                # whole row inside the screen, Tasks lit
                SW = """() => [...document.querySelectorAll('#laysw button')].filter(b => b.getClientRects().length).map(b => {
                    const r = b.getBoundingClientRect();
                    return [b.dataset.v, Math.round(r.width), Math.round(r.height), r.left >= 0 && r.right <= innerWidth,
                            b.getAttribute('aria-pressed'), b.scrollWidth <= b.clientWidth + 1, b.getAttribute('aria-expanded')]; })"""
                sw = pg.evaluate(SW)
                if pg.evaluate("swPill()"):
                    ok(len(sw) == 1 and sw[0][0] == "tasks" and sw[0][1] >= 44 and sw[0][2] >= 44 and sw[0][3] and sw[0][5] and sw[0][6] == "false",
                       f"the switch at rest: the lit tab alone, a pill 44px each way, a fold that says closed ({sw})")
                    pg.evaluate("swOpen(true)")
                    pg.wait_for_timeout(200)
                    sw = pg.evaluate(SW)
                    ok([x[6] for x in sw] == [None, "true", None, None, None], f"the switch open: the lit tab says so, alone ({sw})")
                sw = [x[:6] for x in sw]
                ok(len(sw) == 5 and all(h >= 44 and w >= 44 and inside and fits for _, w, h, inside, _, fits in sw),
                   f"the switch: five segments, each 44px or more each way, inside the screen, no label cut ({sw})")
                ok([v for v, _, _, _, on, _ in sw if on == "true"] == ["tasks"], f"the switch: Tasks pressed, alone ({sw})")
                pg.evaluate("swOpen(false)")
            if name.endswith("by data"):
                asked(name)
            if name == "a queued order":
                foot(name)
            if name == "the time sheet":
                timestoast(name)
            if name == "a failed time write":
                # AC-4: "not saved" in red, never the hint's grey (.hint.err)
                red = pg.evaluate("""() => { const s = getComputedStyle(document.getElementById('ts_st')).color, p = document.createElement('i');
                  p.style.color = 'var(--red)'; document.body.appendChild(p); const r = getComputedStyle(p).color; p.remove(); return [s, r]; }""")
                ok(red[0] == red[1], f"{name}: not saved is red ({red})")
            each(name)
        pg.evaluate("closeOv(); closeEditor(); showAs('list', { quiet: true })")
        pg.wait_for_timeout(300)

    pills = pg.evaluate("""() => [...document.querySelectorAll('header .pill')]
        .filter(b => b.getBoundingClientRect().width > 0).map(b => [b.id, b.getBoundingClientRect().height])""")
    ok(pills and all(h >= 44 for _, h in pills), f"the header's pills are 44px tall: {pills}")

    # beside the clock at 390 and 375: an alert's "2 overdue" whole, the
    # counts given way, and with the outbox's capsule up ⋯ still on the
    # screen (short 23: "84 LIV" and "2…"; the capsule pushed ⋯ off it)
    for w in (390, 375):
        pg.set_viewport_size({"width": w, "height": 852})
        for name, js in (("an alert", "a.hidden = false; a.dataset.level = 'red'; a.textContent = '2 overdue'"),
                         ("the outbox and a yellow alert", "a.hidden = false; a.dataset.level = 'yellow'; a.textContent = '2 waiting';"
                          " q.hidden = false; q.innerHTML = '<span>no link</span><span>2 waiting</span>'"),
                         # console-polish, BUG-3: the red alert that says the link alone gives way to the capsule
                         ("the outbox and the link's own red alert", "a.hidden = false; a.dataset.level = 'red'; a.dataset.echo = '1';"
                          " a.textContent = 'no link'; q.hidden = false; q.innerHTML = '<span>no link</span><span>2 waiting</span>'")):
            hd = pg.evaluate("""js => { const a = $('#halert'), q = $('#hq'); eval(js);
              const cut = el => el.getClientRects().length > 0 && el.scrollWidth > el.clientWidth + 1;
              const r = { cut: [a, q].filter(cut).map(el => el.id), stat: $('#hstat').getClientRects().length > 0,
                out: [...document.querySelectorAll('header button, header .brand')]
                  .filter(el => el.getClientRects().length && el.getBoundingClientRect().right > innerWidth + 0.5).map(el => el.id) };
              r.both = a.getClientRects().length > 0 && q.getClientRects().length > 0 && a.textContent === q.firstChild.textContent;
              a.hidden = q.hidden = true; delete a.dataset.echo; return r; }""", js)
            ok(not hd["cut"] and not hd["stat"] and not hd["out"] and not hd["both"],
               f"the header at {w}px with {name}: none cut, the counts given way, nothing past the edge, the link said once ({hd})")
    # a chat's talk row, Speaker up (short 15: cut to "Spea" at the edge),
    # at rest and in a conversation: every button whole and on the screen
    pg.evaluate("chatsOpen(chatNewThread().id)")
    pg.wait_for_timeout(600)
    for w in (390, 375, 320):
        pg.set_viewport_size({"width": w, "height": 852})
        for name, js in (("at rest", ""), ("in a conversation", "t.classList.add('conv'); $('#convl').textContent = 'End conversation';"
                          " $('#convst').textContent = 'listening'; $('#talkout').textContent = 'Earpiece';")):
            tk = pg.evaluate("""js => { const t = $('#chtalk'); t.hidden = false; $('#talkout').hidden = false; eval(js);
              const bs = [...t.querySelectorAll('button')].filter(el => el.getClientRects().length);
              const r = { n: bs.length, cut: bs.filter(el => el.scrollWidth > el.clientWidth + 1).map(el => el.id),
                out: bs.filter(el => el.getBoundingClientRect().right > innerWidth + 0.5).map(el => el.id) };
              t.classList.remove('conv'); convPaint(); return r; }""", js)
            ok(tk["n"] >= 2 and not tk["cut"] and not tk["out"], f"a chat's talk row at {w}px {name}: every button whole, on the screen ({tk})")
    pg.evaluate("$('#chtalk').hidden = true; $('#talkout').hidden = true; convPaint(); closeOv()")
    # the chats list's foot and head (Uhura's 5c re-score, items 1-3): a
    # toast up pads #chrows so no row's preview or mark is under it at the
    # list's end, the + sheet's whole box (its heading too) clear of it, the
    # status line's count whole at 320 with the seat's fact after it, cut if
    # it must be; at a desk the "Not here" pane has no ‹ beside the list's
    pg.evaluate("""() => { for (let i = 0; i < 16; i++) { const t = chatNewThread(); t.at = Date.now() - i * 60000;
        t.msgs.push({ role: 'user', text: 'a made-up question ' + i, at: t.at }); } chatsList(); }""")
    LFOOT = r"""() => { const R = e => e.getBoundingClientRect(), t = R(document.getElementById('toast')), rows = document.getElementById('chrows');
      const meet = (a, b) => a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
      return { n: rows.querySelectorAll('.chrow').length,
               hit: [...rows.children].filter(e => e.getClientRects().length && meet(R(e), t)).map(e => e.textContent.slice(0, 24)) }; }"""
    LSHEET = r"""() => { const R = e => e.getBoundingClientRect(), t = R(document.getElementById('toast')), s = R(document.querySelector('#chnewsc .chsheet'));
      return { sheet: s.height > 0, meet: t.left < s.right && t.right > s.left && t.top < s.bottom && t.bottom > s.top }; }"""
    LSTAT = r"""() => { const l = document.getElementById('chlstat'); l.hidden = false;
      l.innerHTML = '<span>12 waiting</span><span>working: Lieutenant Harry Kim</span>';
      const L = l.getBoundingClientRect(), c = l.children[0].getBoundingClientRect(), p = document.getElementById('chnew').getBoundingClientRect();
      const r = { whole: c.left >= L.left - 0.5 && c.right <= L.right + 0.5, inside: L.top >= p.bottom - 0.5 && L.right <= document.querySelector('.chlistp .chhdr').getBoundingClientRect().right + 0.5 && l.scrollWidth <= l.clientWidth,
                  first: l.children[0].textContent, wide: document.scrollingElement.scrollWidth - innerWidth };
      chatListPaint(); return r; }"""
    for w in (393, 320):
        pg.set_viewport_size({"width": w, "height": 852})
        pg.wait_for_timeout(300)
        # at the list's end before the toast, kept at its end under it (as the log is)
        pg.evaluate("(r => { r.scrollTop = r.scrollHeight; })(document.getElementById('chrows'))")
        pg.evaluate("toast('Number One is waiting on your answer', false, { label: 'Answer', fn() {} })")
        pg.wait_for_timeout(700)
        lf = pg.evaluate(LFOOT)
        ok(lf["n"] >= 12 and not lf["hit"], f"the chats list at {w}px: a toast up, nothing of the list under it at its end ({lf})")
        # rooms polish 6 (6b's b11): the journal's foot under the overlay is
        # no reason to climb - the toast lifted by it sat on a row mid-list
        up = pg.evaluate("document.getElementById('toast').style.bottom")
        ok(not up, f"the chats list at {w}px: the toast at its own foot, never lifted by the page under the chats ({up!r})")
        pg.evaluate("chatNewSheet(true)")
        pg.wait_for_timeout(700)
        sh = pg.evaluate(LSHEET)
        ok(sh["sheet"] and not sh["meet"], f"the + sheet at {w}px: the toast clear of its whole box, its heading too ({sh})")
        pg.evaluate("chatNewSheet(false); hideToast()")
        pg.wait_for_timeout(300)
        pad = pg.evaluate("document.getElementById('chrows').style.paddingBottom")
        ok(not pad, f"the chats list at {w}px: the toast gone, its padding gone with it ({pad!r})")
        ls = pg.evaluate(LSTAT)
        ok(ls["whole"] and ls["inside"] and ls["first"] == "12 waiting" and ls["wide"] <= 0,
           f"the chats' status line at {w}px: the count first and whole, a row of its own under the buttons, never cut (8c, {ls})")
    # beside a thread (the split, the desk): the list's pane is 272-340px, its line a row of its own there too (8c)
    for w in (669, 1280):
        pg.set_viewport_size({"width": w, "height": 800})
        pg.wait_for_timeout(300)
        ls = pg.evaluate(LSTAT)
        ok(ls["whole"] and ls["inside"] and ls["wide"] <= 0, f"the chats' status line at {w}px, the list's pane: a row of its own, never cut (8c, {ls})")
    pg.set_viewport_size({"width": 1280, "height": 800})
    pg.wait_for_timeout(300)
    pg.evaluate("chatsShow('sid-gone-targets')")
    pg.wait_for_timeout(300)
    gb = pg.evaluate("""() => ({ gone: getComputedStyle(document.querySelector('.chgone')).display,
      back: getComputedStyle(document.getElementById('chgoneb')).display, list: getComputedStyle(document.querySelector('.chlistp')).display })""")
    ok(gb["gone"] != "none" and gb["list"] != "none" and gb["back"] == "none",
       f"Not here at 1280px: beside the list, no ‹ of its own (LA-2, as a thread's) ({gb})")
    pg.evaluate("closeOv()")
    pg.set_viewport_size(perf.PHONE)

    def phone(name):
        if name == "the list":
            listrow(pg, 390)
        if name == "the reader":
            ok(pg.locator("#rd_content button.task").count() >= 3 and pg.locator("#rd_content .fbtn").count() >= 1,
               "the reader shows the outline's toggles and a fold caret")
            # AC-3's header (entry-time-nudge T3): the 09:10-10:00 fixture on
            # its written day, the written time and the span in .rdwhen, the
            # whole meta line one line high, its targets measured as any
            pg.evaluate("""id => { const r = st.byId.get(id), d = parseUtc(r.created_at_utc);
              d.setHours(9, 10, 0, 0); r.start_date = fmtUtc(d); d.setHours(10, 0); r.end_date = fmtUtc(d); select(id); }""",
                        rows[4]["id"])
            pg.wait_for_timeout(500)
            m = pg.evaluate("""() => { const w = document.querySelector('#rd_meta .rdwhen'), ks = [...document.querySelector('#rd_meta').children];
              const r = ks.map(x => x.getBoundingClientRect());
              return { txt: w.textContent, h: w.getBoundingClientRect().height,
                       hit: parseFloat(getComputedStyle(w, '::before').height),
                       row: r.every(x => x.top < r[0].bottom && x.bottom > r[0].top) }; }""")
            ok(m["txt"].endswith("09:10–10:00") and m["hit"] >= 44 and m["row"],
               f"the reader at 393: .rdwhen reads the span, 44px to a finger, #rd_meta one line ({m})")
            screen("the reader, a span")
            pg.evaluate("select(st.view[0].id)")
            pg.wait_for_timeout(500)
        if name == "the week":
            ok(pg.locator(".calstrip .mcd[data-d]").count() == 7 and pg.locator(".calstrip .mcd.sel").count() == 1
               and pg.locator(".calwk").count() == 0,
               "the week is the strip of seven days, the chosen one lit, no columns")
        if name == "the day's agenda":
            ok(pg.locator(".mag .magfree").count() >= 1 and pg.locator(".calday").count() == 0,
               "the day folds its empty hours into free rows, no hour slots")
        if name == "the day's hours":
            ok(pg.locator(".mag .magfree:not(.fold)").count() == 24,
               "a whole free day opened is 24 rows, an hour each")
        if name == "the month":
            ok(pg.locator(".mag .magr").count() >= 1 and pg.locator(".mcd.sel").count() == 1,
               "the month shows the chosen day lit and its agenda's rows")
        screen(name)
    # console-polish's everyday criteria on the phone, as laid out, before the walk (its
    # planner gives the rows dates a later redraw would show): a row's
    # tags (AC-9), the reader's and a tap on one (AC-11), the header's count
    # and a picker's heading (AC-14). A row is lent three tags for it: a
    # plain one, its line holding its kind whole and nothing else drawn (a row
    # of flags has no room for a tag, and cuts its kind with none: rows[0],
    # whose kind is 49 of 78px before any tag)
    tid = pg.evaluate("""() => { closeOv(); closeEditor();
      const it = [...document.querySelectorAll('#list .item')].find(i => { const k = i.querySelector('.kchip');
        return i.querySelector('.m').children.length === 2 && k.scrollWidth <= k.clientWidth + 1; });
      st.byId.get(+it.dataset.id).tags = 'garden,diy,health'; refresh(); return +it.dataset.id; }""")
    pg.wait_for_timeout(400)
    rt = pg.evaluate("""() => { const t = document.querySelector('#list .item .rtags'); if (!t) return null;
      const a = t.querySelector('.rt1'), n = t.querySelector('.rtn'), x = t.querySelector('.rtx');
      return [a.textContent, a.scrollWidth <= a.clientWidth + 1, n.textContent, n.getBoundingClientRect().width > 0, x.getBoundingClientRect().width]; }""")
    ok(rt and rt[0] == "garden" and rt[1] and rt[2] == "+2" and rt[3] and rt[4] == 0,
       f"AC-9: a row's first tag whole, the rest a count, at {pg.viewport_size['width']}px: {rt}")
    # and the row's kind beside them is still whole, as it is on a row with no
    # tag: the tags take what is left of the line, not the kind's letters
    rk = pg.evaluate("""() => { const k = document.querySelector('#list .item .rtags').parentNode.querySelector('.kchip');
      return [k.textContent, k.scrollWidth, k.clientWidth]; }""")
    ok(rk[1] <= rk[2] + 1, f"AC-9: the row's kind is whole beside its tags at {pg.viewport_size['width']}px, never cut for them: {rk}")
    hs = pg.evaluate("() => { const h = $('#hstat'); return [h.scrollWidth, h.clientWidth, h.innerText]; }")
    ok(hs[0] <= hs[1] + 1, f"AC-14: the header's count is whole, with no cut fact after it: {hs}")
    pg.evaluate("id => select(id)", tid)
    pg.wait_for_timeout(700)
    chips = pg.locator("#rd_meta [data-t]")
    ok(chips.count() == 3, f"AC-11: the reader's header shows the entry's three tags ({chips.count()})")
    phone("the reader, an entry with tags")
    chips.first.tap()
    pg.wait_for_timeout(600)
    tapd = pg.evaluate("() => [document.body.dataset.pane, st.tags.join(), $('#toast').textContent]")
    ok(tapd[0] == "list" and tapd[1] == "garden" and "1 entry tagged garden" in tapd[2],
       f"AC-11: a tap leaves the reader for the list narrowed to the tag, and says how many: {tapd}")
    # AC-13: with that filter on, the drawer's Clear filters, measured like any control
    pg.evaluate("hideToast()")
    pg.click("#bFilters")
    pg.wait_for_timeout(500)
    ok(pg.evaluate("!$('#bFiltersClear').hidden"), "AC-13: with a filter on the drawer shows Clear filters")
    phone("the filters drawer, a filter on")
    pg.evaluate("closeDrawer()")
    pg.wait_for_timeout(300)
    pg.evaluate("clearFilters(); hideToast(); st.all.forEach(e => { if (e.tags === 'garden,diy,health') delete e.tags; }); refresh()")
    # AC-12, as laid out: quick capture's three actions under the kinds and the
    # tags, inside the dialog, and no key hint drawn under a finger
    pg.evaluate("openCapture()")
    pg.wait_for_timeout(500)
    qc = pg.evaluate(QCAP)
    ok(qc["under"] and qc["inside"] and not qc["hint"], f"AC-12: quick capture's actions in its foot, no key hint under a finger: {qc}")
    pg.evaluate("closeOv()")
    pg.wait_for_timeout(300)
    pg.evaluate("openPalette()")
    pg.wait_for_timeout(400)
    ph = pg.evaluate("""() => { const h = document.createElement('div'); h.className = 'pkh'; h.textContent = 'Every tag';
      $('#pkrows').prepend(h); const a = getComputedStyle(h), b = getComputedStyle($('#pkrows .pkr'));
      const r = [parseFloat(a.fontSize), parseFloat(b.fontSize), a.textTransform, parseFloat(a.paddingLeft)]; h.remove(); return r; }""")
    ok(ph[0] < ph[1] and ph[2] == "uppercase" and ph[3] > 0, f"AC-14: a picker's heading is the heading face, smaller than its rows: {ph}")
    pg.evaluate("closeOv()")
    pg.wait_for_timeout(300)

    walk(phone)

    # rule:reflow (ui-rules.md, "Reflow at 320px", WCAG 1.4.10): the same
    # screens at 320 CSS px, the page never wider than the screen
    pg.set_viewport_size({"width": 320, "height": 640})
    pg.wait_for_timeout(500)

    def reflow(name):
        if name == "the list":
            listrow(pg, 320)
        if name == "select mode":
            # rule "Select mode": the bar is one line, Recipe in it. With no
            # pick it is hidden here, for the count at its longest; with
            # picks, the longest count the bar can say
            def oneline(say):
                return pg.evaluate("""() => { const b = document.querySelector('#pickbar').getBoundingClientRect();
                    const k = ['#pkcount', '#pkrcp', '#pkall', '#pkdone'].map(s => document.querySelector(s)).filter(x => x.offsetWidth);
                    const r = k.map(x => x.getBoundingClientRect());
                    return { n: k.length, right: Math.max(...r.map(x => x.right)) <= b.right + 1,
                             row: r.every(x => x.top < r[0].bottom && x.bottom > r[0].top), sizes: r.map(x => Math.round(x.width)) }; }""")
            pg.evaluate("pickClear()")
            pg.wait_for_timeout(200)
            o = oneline("none")
            ok(o["n"] == 3 and o["right"] and o["row"], f"select mode at 320px, nothing picked: the bar on one line ({o})")
            pg.evaluate("pickToggle(st.view[0].id); pickToggle(st.view[1].id)")
            pg.wait_for_timeout(200)
            pg.evaluate("document.querySelector('#pkcount').textContent = '200 picked'")
            o = oneline("many")
            ok(o["n"] == 4 and o["right"] and o["row"], f"select mode at 320px, 200 picked: the bar on one line, Recipe in it ({o})")
        w = pg.evaluate("""() => { const e = document.scrollingElement;
            const wide = [...document.querySelectorAll('body *')].filter(x => {
              const r = x.getBoundingClientRect(); return r.width > 0 && r.right > innerWidth + 1
                && getComputedStyle(x).position !== 'fixed' && !x.closest('[style*="display: none"]'); })
              .slice(0, 3).map(x => (x.id ? '#' + x.id : x.tagName.toLowerCase() + '.' + x.className).slice(0, 40));
            return [e.scrollWidth, innerWidth, wide]; }""")
        ok(w[0] <= w[1], f"{name} at 320px: no sideways scroll (page {w[0]}px wide{', past the edge: ' + ', '.join(w[2]) if w[0] > w[1] else ''})")
    walk(reflow)
    ok(not errs, f"no page errors: {errs}")

    # rule:casing and rule:dots at every width: the desk's list, reader,
    # editor and month, with the filters column beside them
    dctx = b.new_context(viewport={"width": 1280, "height": 800})
    dctx.route(perf.BASE + "/**", perf.serve(rows))
    dctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = dctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    casedots("the desk's list")
    # console-polish with a mouse at 1280: the pane's two states no wider than
    # the screen (AC-8), the first-run line the key's (AC-5), and quick
    # capture's foot with its key hint shown (AC-12)
    for nm, js in (("the no-link pane", perf.PANE_DOWN), ("the first-run pane", perf.PANE_NEW)):
        pg.evaluate(js)
        pg.wait_for_timeout(400)
        pane("the desk's: " + nm)
    pg.evaluate("refresh(); paintHeadStat(st.all[0].created_at_utc); openCapture()")
    pg.wait_for_timeout(500)
    qc = pg.evaluate(QCAP)
    ok(qc["under"] and qc["inside"] and qc["hint"], f"AC-12: on the desk quick capture's actions in its foot, the key hint shown: {qc}")
    pg.evaluate("closeOv()")
    pg.wait_for_timeout(300)
    pg.evaluate("select(st.view[0].id)")
    pg.wait_for_timeout(700)
    casedots("the desk's reader")
    pg.click("#rwmode button[data-v=edit]")
    pg.wait_for_timeout(500)
    casedots("the desk's editor")
    # the classification chip keeps its width from Unclassified to Secret, so
    # the finger that tapped its middle is still on it (short 5)
    cw = pg.evaluate("""() => { const c = $('#edcls'), w = () => Math.round(c.getBoundingClientRect().width);
      const a = w(); c.dataset.s = 'on'; c.textContent = '▮ Secret'; const b = w(); clsChipPaint(); return [a, b]; }""")
    ok(cw[0] > 0 and cw[0] == cw[1], f"the editor's Unclassified chip is as wide as its Secret ({cw})")
    pg.evaluate("closeEditor(); calOpen('month', dayKey(st.all[0].created_at_utc))")
    pg.wait_for_timeout(500)
    casedots("the desk's month")
    # rule:dots past the views: a toast, the voice's read-out, a computer's
    # thread with its meta line, the chats' crew rows (the queue's preview),
    # each written the way the page writes them (a " · " between facts) and
    # drawn apart (factsSet, factsHtml)
    pg.evaluate("closeOv(); toast('saved · #12 · 3 more', false, { label: 'Undo', fn() {} })")
    pg.wait_for_timeout(300)
    tf = pg.evaluate("[...document.querySelectorAll('#toast .tmsg > span')].map(s => s.textContent)")
    ok(tf == ["saved", "#12", "3 more"], f"rule:dots: a toast's facts each their own span ({tf})")
    casedots("a toast")
    pg.evaluate("hideToast(); vx.on = true; vNote('only idea · 12 shown'); vPaint()")
    pg.wait_for_timeout(200)
    casedots("the voice's read-out")
    pg.evaluate("vx.on = false; vNote(''); vPaint()")
    pg.evaluate("""() => {
      localStorage.setItem('lcars.deck.engkey', JSON.stringify('k'));
      if (typeof feat !== 'undefined' && feat.map) feat.map.set('engineers', { on: true, needs: [] });
      const t = chatNewThread();
      t.msgs.push({ role: 'user', text: 'what did I log?' });
      t.msgs.push({ role: 'asst', parts: [{ t: 'text', s: 'Three entries.' }], meta: 'claude-sonnet-5 · 4.2s · $0.012' });
      t.title = 'A question'; t.at = Date.now();
      eng.seat = { holder: 'perf-a1b', queue: [{ name: 'perf-b2c' }], jobs: { running: [], queue: [] } };
      chatsOpen(t.id); }""")
    pg.wait_for_timeout(600)
    mt = pg.evaluate("[...document.querySelectorAll('.cmeta.facts > span')].map(s => s.textContent)")
    # the turn's footer (chat.md 2.13): how long first, then the model and the cost
    ok(mt[-3:] == ["Worked 4.2s", "claude-sonnet-5", "$0.012"], f"rule:dots: a reply's meta line, facts apart ({mt[-3:]})")
    casedots("a computer's thread")
    pg.evaluate("chatsOpen()")
    pg.wait_for_timeout(600)
    casedots("the chats, the crew's rows")
    pg.evaluate("closeOv()")
    # a narrow window's header (the tablet's below 1100, the desk's at it):
    # every control on the screen, ⋯ last of them (short 30, at 840x1212: ⋯
    # ran 20px past the edge), with the lock and an alert shown as well
    pg.evaluate("closeOv()")
    for w, extra in ((600, False), (669, False), (669, True), (840, True), (951, True), (1099, True), (1100, True)):
        pg.set_viewport_size({"width": w, "height": 1212})
        if extra:
            pg.evaluate("() => { $('#bCls').hidden = false; const a = $('#halert'); a.hidden = false; a.textContent = 'RED ALERT'; }")
        pg.wait_for_timeout(150)
        out = pg.evaluate("""() => [...document.querySelectorAll('header button, header .brand')]
          .filter(el => el.getClientRects().length && el.getBoundingClientRect().right > innerWidth + 0.5)
          .map(el => el.id || el.className)""")
        ok(not out, f"the header at {w}px{' (lock and alert up)' if extra else ''}: nothing past the edge ({out})")
    pg.evaluate("() => { $('#bCls').hidden = true; $('#halert').hidden = true; }")
    pg.set_viewport_size({"width": 1280, "height": 800})
    ok(not errs, f"no page errors on the desk: {errs}")

    # rule:targets is a finger's at every width (C3, iphone-duo.md 8): the
    # desk's three columns at 1280x800 under a finger (an iPad's window, the
    # open Duo's at a large one), the same walk, and the column grips are
    # 44px buttons: a tap steps the width, a double tap resets it (gripStep)
    tctx = b.new_context(viewport={"width": 1280, "height": 800}, has_touch=True)
    tctx.route(perf.BASE + "/**", perf.serve(rows))
    tctx.route(perf.BASE + "/engineer**", code_fake.serve)
    tctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = tctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    ok(pg.evaluate("matchMedia('(pointer:coarse)').matches && deskLay()"), "the desk at 1280 sees a finger (pointer:coarse, the desk's layout)")
    # a grip is a zero-width line; its button's square is found along the
    # line's middle height (it may stand on either side of the line)
    GRIP = r"""(id) => { const g = document.getElementById(id), r = g.getBoundingClientRect();
      const cy = r.top + r.height / 2, hit = (x, y) => document.elementFromPoint(x, y) === g;
      const xs = []; for (let x = r.left - 60; x <= r.left + 60; x++) if (hit(x, cy)) xs.push(x);
      const cx = xs.length ? (xs[0] + xs[xs.length - 1]) / 2 : r.left;
      let l = 0, rr = 0, u = 0, d = 0;
      while (l < 60 && hit(cx - l - 1, cy)) l++;
      while (rr < 60 && hit(cx + rr + 1, cy)) rr++;
      while (u < 60 && hit(cx, cy - u - 1)) u++;
      while (d < 60 && hit(cx, cy + d + 1)) d++;
      return { w: l + rr + 1, h: u + d + 1, x: cx, y: cy,
               v: getComputedStyle(document.documentElement).getPropertyValue(g._grip.prop).trim() }; }"""
    for gid in ("sidegrip", "listgrip"):
        g = pg.evaluate(GRIP, gid)
        ok(g["w"] >= 43 and g["h"] >= 43, f"rule:targets: the desk's #{gid} is a finger's button, 44px each way ({g['w']}x{g['h']})")
        seen = [g["v"]]
        for _ in range(3):
            # the grip rides the column's edge: found again before each tap
            g = pg.evaluate(GRIP, gid)
            pg.touchscreen.tap(g["x"], g["y"])
            pg.wait_for_timeout(500)
            seen.append(pg.evaluate(GRIP, gid)["v"])
        g = pg.evaluate(GRIP, gid)
        px = [int(v.rstrip("px")) for v in seen]
        ok(len(set(px)) == 3 and px[3] == px[0] and px[1] > px[0] and px[2] < px[0],
           f"#{gid}: a tap steps the column default, wide, narrow, default ({seen})")
        pg.touchscreen.tap(g["x"], g["y"])
        pg.wait_for_timeout(80)
        pg.touchscreen.tap(g["x"], g["y"])
        pg.wait_for_timeout(300)
        rs = pg.evaluate("id => [document.documentElement.style.getPropertyValue(document.getElementById(id)._grip.prop), localStorage.getItem(document.getElementById(id)._grip.key)]", gid)
        ok(rs == ["", None], f"#{gid}: a double tap resets the column to its default ({rs})")
    def desk_touch(name):
        # the targets and the key hints are the pointer's; the casing, the
        # dots and the uppercase face are every pointer's, and the desk's
        # mouse walk above holds them
        name = "the desk under a finger: " + name
        screen(name, rules=False)
        kh = pg.evaluate(KEYHINT)
        ok(not kh, f"{name}: no key hint shown on a touch screen ({len(kh)})")
    walk(desk_touch)
    ok(not errs, f"no page errors on the desk under a finger: {errs}")
    b.close()

    # the star chart in 3D, a star picked (the card's Open, Fly, Back, Next,
    # the 2D / 3D chip): in a browser of its own, started with perf.ARGS3D -
    # three.js is a module, which Chromium refuses from file:// without them,
    # and WebGL is software here, which slows every view under the screens
    # stage's load, so the walk above runs without them
    b = p.chromium.launch(args=perf.ARGS3D)
    ctx = b.new_context(viewport=perf.PHONE, has_touch=True, is_mobile=True, device_scale_factor=2)
    ctx.route(perf.BASE + "/**", perf.serve(rows))
    ctx.add_init_script("localStorage.setItem('lcars.cfg', JSON.stringify({base:'%s',user:'u',pass:'p'}));" % perf.BASE)
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(perf.PAGE)
    pg.wait_for_selector("#list .item")
    pg.wait_for_timeout(1000)
    pg.evaluate(STAR3_JS)
    pg.wait_for_timeout(300)
    ok(pg.evaluate("!!sc.v3 && document.querySelector('#scard').classList.contains('on')"),
       "the star chart in 3D is up, a star picked")
    screen("the star chart in 3D")
    ok(not errs, f"no page errors in the star chart: {errs}")
    b.close()

print(f"targets: {len(fails)} failures")
sys.exit(1 if fails else 0)
