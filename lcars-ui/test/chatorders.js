/* The chat's spoken orders and its doors (docs/design/chat-rebuild.md 5.5,
   points 2, 3 and 6), appended after tests.js by gen.py and called from its
   last phase. Written on 0.430.1's page before stage 5b moved anything, and
   held unchanged across it: CHAT_ORDERS (chatorders.json) is every VCMDS row
   whose fn reached a chat function then, each phrase with the row it
   resolved to and the function it called; its guards are the fifteen
   wrappers' refusals, word for word, and what each reaches in its context.
   The doors are every way into a thread, each to the thread it opened. The
   engineers are made up (two "Ana"s for the finder's refusal). */
async function chatOrdersDom() {
  console.log("\n-- the chat's orders and doors (chat-rebuild 5.5: chatorders.json) --");
  closeOv(); hideToast(); runTimers(); await settle(2);
  var keyWas = lsGet("lcars.deck.engkey", ""), listWas = eng.list, atWas = eng.at, selWas = st.sel, chatWas = chat;
  var spies = [];
  // a function by name, swapped for a recorder (`pass` runs the real one
  // too): the binding itself, as the suite's stubs are (`api = ...`), by a
  // direct eval in this scope; a const's cannot be, and is not spied
  var SPY_FN = null;
  var get = function (n) { try { return eval(n); } catch (e) { return undefined; } };
  var put = function (n, f) { SPY_FN = f; try { eval(n + " = SPY_FN"); } catch (e) {} return get(n) === f; };
  var spy = function (name, pass) {
    var was = get(name), s = { calls: [], was: was };
    s.on = put(name, function () { s.calls.push([].slice.call(arguments)); return pass ? was.apply(this, arguments) : undefined; });
    s.done = function () { if (s.on && get(name) !== was) put(name, was); };
    spies.push(s);
    return s;
  };
  var spyable = function (n) {
    var f = get(n), probe = function () {};
    if (typeof f !== "function" || !put(n, probe)) return false;
    put(n, f);
    return true;
  };
  // nothing here reaches the engineer routes, the chat's server or the list's fetch
  var net = [spy("engApi"), spy("chatSend"), spy("engListFetch"), spy("engPoll")];
  put("engApi", function () { net[0].calls.push([].slice.call(arguments)); return Promise.resolve({}); });
  var said = [], tst = spy("toast", true);
  lsSet("lcars.deck.engkey", "k");
  var LIST = function () {
    return [{ name: NO1, title: "Number One", status: "idle", active: 1 }, { name: "reyes-x1", title: "Ana Reyes", status: "idle", active: 1 },
            { name: "brandt-k2", title: "Ana Brandt", status: "idle", active: 1 }, { name: "kim-q3", title: "Harry Kim", status: "idle", active: 1 }];
  };
  eng.list = LIST();
  eng.at = Date.now() + 1e9;
  var made = [];          // threads made here, taken off the list at the end
  var thread = function (name, title) {
    var had = !!chatFind("eng-" + name), t = engThread(name, title);
    if (!had) made.push(t.id);
    return t;
  };
  // "none": the list last shown, the chats closed (closeOv keeps the mount,
  // so a thread shown before it would still be chatShown()'s)
  var ctx = async function (c) {
    chatsList(); closeOv(); hideToast(); await settle(1);
    st.sel = null;
    chat = chatComputer();
    chat.busy = false;
    if (c === "busy") chat.busy = true;
    if (c === "computer") chatsOpen(chat.id);
    if (c === "eng") {
      var t = thread("kim-q3", "Harry Kim");
      t.eng.st = { status: "idle", past: [{ session: "s-old", name: "the old one" }] };
      chatsOpen(t.id);
    }
    if (c === "crew") st.sel = { id: 0, kind: "crew_yeoman", title: "a report", content: "" };
    await settle(1);
    tst.calls.length = 0;
  };
  var run = async function (words) {
    var hit = vMatch(vWords(words), 0);
    if (!hit) return null;
    try { await hit.cmd.fn(hit.arg); } catch (e) { said.push("threw: " + e.message); }
    await settle(2);
    return hit;
  };
  var fill = function (p) { return p.replace(/\{\*\}/g, "kim").replace(/\{n\}/g, "2"); };
  try {
    // every phrase to its row
    var lost = [], unreached = [];
    CHAT_ORDERS.orders.forEach(function (r) {
      r.phrases.forEach(function (p) {
        var h = vMatch(vWords(p[0]), 0);
        if ((h ? h.cmd.say : null) !== p[1]) lost.push(p[0] + " -> " + (h ? h.cmd.say : "nothing") + ", was " + p[1]);
      });
    });
    eq(lost.join("; "), "", "each of the chat's " + CHAT_ORDERS.orders.length + " orders' phrases still reaches its row");
    // and its function: the row run with no chat open, the function a recorder
    for (var i = 0; i < CHAT_ORDERS.orders.length; i++) {
      var r = CHAT_ORDERS.orders[i];
      if (!r.fn || !spyable(r.fn)) continue;
      await ctx("none");
      var s = spy(r.fn), h = vMatch(vWords(fill(r.say)), 0);
      if (h && h.cmd.say === r.say) {
        try { await h.cmd.fn(h.arg); } catch (e) {}
        await settle(2);
      }
      s.done();
      if (!!s.calls.length !== (r.reach !== false)) unreached.push(r.say + " (" + r.fn + ")");
    }
    eq(unreached.join("; "), "", "each order still calls the function it called");
    // the guarded rows: the refusal said, word for word, or what each reaches
    for (var g = 0; g < CHAT_ORDERS.guards.length; g++) {
      var c = CHAT_ORDERS.guards[g];
      await ctx(c.ctx);
      if (c.refuse) {
        var hit = await run(c.said);
        ok(hit, "\"" + c.said + "\" is an order");
        var words = tst.calls.map(function (a) { return a[0]; });
        ok(words.indexOf(c.refuse) >= 0, "\"" + c.said + "\" " + (c.ctx === "none" ? "with no chat open" : "in " + c.ctx) +
           " refuses: " + c.refuse + (words.indexOf(c.refuse) < 0 ? " (said: " + JSON.stringify(words) + ")" : ""));
      } else {
        var sp = spy(c.reach), not = c.not ? spy(c.not) : null;
        await run(c.said);
        sp.done(); if (not) not.done();
        ok(sp.calls.length > 0, "\"" + c.said + "\" " + (c.ctx === "none" ? "" : "in " + c.ctx + " ") + "reaches " + c.reach);
        if (c.args) eq(JSON.stringify(sp.calls[0] || null), JSON.stringify(c.args), "\"" + c.said + "\": " + c.reach + " given " + JSON.stringify(c.args));
        if (not) eq(not.calls.length, 0, "\"" + c.said + "\" never reaches " + c.not);
        if (c.shown) eq((chatShown() || {}).id, c.shown, "\"" + c.said + "\" opens " + c.shown);
      }
    }
    eq(said.join("; "), "", "no order threw");

    // ---- the doors: each to the thread it opened on 0.430.1 ----
    await ctx("none");
    var comp = chatComputer();
    eq((chatsOpen(comp.id) || {}).id, comp.id, "chatsOpen(id): the thread, returned");
    eq((chatShown() || {}).id, comp.id, "and on screen");
    eq(st.route && st.route.v, "chats", "at the chats' url");
    var nav = chatThread({ id: "navtest-1", kind: "computer", at: 1 });
    nav.nav = { id: 1 };
    chats.list.push(nav); made.push(nav.id);
    var nv = spy("navOpen");
    chatsOpen(nav.id);
    nv.done();
    eq(nv.calls.length && nv.calls[0][0], nav.nav, "a navigator's thread opens its course");
    // a cold deep link: the thread, the list under it
    await ctx("none");
    var lastWas = lastUrl;
    lastUrl = null;
    chatsRoute(["eng-kim-q3"]);
    lastUrl = lastWas;
    await settle(1);
    eq((chatShown() || {}).id, "eng-kim-q3", "a cold link to an engineer's thread opens it");
    // openChat(ask): the computer's thread, the words sent
    await ctx("none");
    net[1].calls.length = 0;
    openChat("how far did I ride");
    await settle(1);
    eq((chatShown() || {}).kind, "computer", "openChat: the computer's thread");
    eq(net[1].calls.length && net[1].calls[0][0], "how far did I ride", "and the words sent in it");
    // Number One: started when off, the order put in his thread
    await ctx("none");
    eng.list = LIST(); eng.list[0].status = "off";
    net[0].calls.length = 0; net[1].calls.length = 0;
    await engNo1("look at the build");
    await settle(2);
    eq((chatShown() || {}).id, "eng-" + NO1, "engNo1: his thread");
    ok(net[0].calls.some(function (a) { return a[0] === "/" + NO1 + "/start"; }), "started, being off");
    eq(net[1].calls.length && net[1].calls[0][0], "look at the build", "the order sent");
    ok(net[1].calls[0] && net[1].calls[0][1].t === chatFind("eng-" + NO1) && net[1].calls[0][1].aside, "in his thread, as his words");
    eng.list = LIST();
    // a crew entry: whoever wrote it
    await ctx("none");
    var n1 = spy("engNo1");
    await crewChat({ id: 0, kind: "no1_log", title: "a log" });
    n1.done();
    eq(n1.calls.length, 1, "crewChat on Number One's entry: his thread");
    await ctx("none");
    await crewChat({ id: 77, kind: "crew_inbox", title: "kim-q3 ← no1: a message", content: "x" });
    await settle(1);
    eq((chatShown() || {}).id, "eng-kim-q3", "crewChat on an inbox slip: the engineer's thread");
    has((chatEl("box") || {}).value || "", "(#77)", "the box begun about the message");
    if (chatEl("box")) chatEl("box").value = "";
    await ctx("none");
    var rc = spy("crewRoleChat");
    await crewChat({ id: 0, kind: "crew_yeoman", title: "" });
    rc.done();
    eq(rc.calls.length, 1, "crewChat on a role's report: the computer as the role");
    // the deck's: a person, the architect, an engineer by title
    await ctx("none");
    ok(window.lcarsDeckChat("person-test-1", { person: { name: "Ana", key: "ana-test" }, prompt: "a made-up crew member" }), "the deck opens a person's thread");
    made.push("person-test-1");
    eq((chatShown() || {}).id, "person-test-1", "on screen");
    eq(chatFind("person-test-1").person.name, "Ana", "theirs");
    $("#dlg").classList.remove("solo");
    await ctx("none");
    var ar = spy("archThread");
    window.lcarsDeckChat(ARCH_ID, {});
    ar.done();
    eq(ar.calls.length, 1, "the deck's architect: its thread");
    $("#dlg").classList.remove("solo");
    await ctx("none");
    window.lcarsDeckChat("eng-kim-q3", { title: "Harry Kim" });
    eq((chatShown() || {}).id, "eng-kim-q3", "the deck's engineer by the name it knows them by");
    eq(chatFind("eng-kim-q3").eng.title, "Harry Kim", "titled so");
    $("#dlg").classList.remove("solo");
    // a url's slug the list does not have yet is opened as it is (a cold link)
    await ctx("none");
    lastWas = lastUrl;
    lastUrl = null;
    chatsRoute(["eng-kim-new"]);
    lastUrl = lastWas;
    await settle(1);
    if (chatFind("eng-kim-new")) made.push("eng-kim-new");
    eq((chatShown() || {}).id, "eng-kim-new", "a cold link to a slug not on the list yet opens it as it is");
    if (chatFull()) chatFull().el.classList.remove("embedded");

    // ---- the finder (5b): one rule for every spoken name ----
    if (typeof convFind === "function") {
      await ctx("none");
      var two = convFind("ana", { in: "crew" });
      ok(!two.to && /Ana Reyes/.test(two.why) && /Ana Brandt/.test(two.why), "two engineers a name could be: a refusal naming both (" + two.why + ")");
      var vr = await run("talk to ana");
      ok(vr && tst.calls.some(function (a) { return a[0] === two.why; }), "and said so by \"talk to ana\", nothing opened");
      ok(!chatShown(), "no thread on screen");
      eq((convFind("ana reyes", { in: "crew" }).to || {}).name, "reyes-x1", "every word said: the one");
      eq((convFind("reyes-x1").to || {}).name, "reyes-x1", "a slug");
      eq((convFind("the first officer").to || {}).name, NO1, "Number One by his office");
      eq(convFind("this engineer").why, "open an engineer's conversation first", "\"this engineer\" with none on screen");
      eq(convFind("zork").why, "no engineer called zork", "nobody: an engineer's refusal");
      eq(convFind("zork", { in: "crew" }).why, "no crew member called zork", "or the crew's");
      eq(convFind("it", { in: "eng", whole: true }).why, "no engineer called it", "whole words only: \"it\" is nobody (dismiss it)");
      // a name two engineers share is still the engineers' order: "which
      // one", and nothing else runs (never the entry's pin, never the dialog closed)
      var pinTwo = vMatch(vWords("pin ana"), 0), unpinTwo = vMatch(vWords("unpin ana"), 0);
      eq((pinTwo && pinTwo.cmd.say) + "|" + (unpinTwo && unpinTwo.cmd.say), "pin {*}|unpin {*}", "\"pin ana\", \"unpin ana\": the engineers' rows, two Anas or not");
      tst.calls.length = 0;
      var pinSp = spy("engPin"), entPin = spy("pinSaid"), coSp = spy("closeOv");
      await run("pin ana"); await run("unpin ana"); await run("dismiss ana");
      pinSp.done(); entPin.done(); coSp.done();
      eq(tst.calls.filter(function (a) { return a[0] === two.why; }).length, 3, "each says " + two.why);
      eq(pinSp.calls.length + "/" + entPin.calls.length + "/" + coSp.calls.length, "0/0/0", "no engineer pinned, no entry pinned, the dialog left as it was");
      ok(!eng.list.some(function (x) { return x.dismissed; }), "and nobody dismissed");
      await chatListChecks(ctx, LIST, net, put);
      await ctx("eng");
      eq((convFind("him").to || {}).name, "kim-q3", "\"him\": the engineer on screen");
      await ctx("computer");
      eq(convFind("this engineer").why, "open an engineer's conversation first", "never the computer's thread");
    }
  } finally {
    spies.reverse().forEach(function (s) { s.done(); });
    closeOv(); hideToast();
    $("#dlg").classList.remove("solo");
    chats.list = chats.list.filter(function (t) { return made.indexOf(t.id) < 0; });
    lsSet("lcars.deck.engkey", keyWas); eng.list = listWas; eng.at = atWas; st.sel = selWas;
    chat = chatFind(chatWas.id) || chatComputer(); chat.busy = false;
    chatSave(); runTimers(); await settle(2);
  }
}

/* The list (chat-rebuild.md 5.5, points 1 and 6), written on 0.430.3's page
   before 5c moved anything and held across it: each pair of states on one
   row and the badge it draws (ANSWER first), the Chats count the same sum;
   an engineer first met counted as read; the doors by their data-*, each
   opening its view, with and without the key. Called inside chatOrdersDom,
   its spies and stand-ins up; the list given back as LIST() at the end. */
async function chatListChecks(ctx, LIST, net, put) {
  console.log("    -- the list: badges, the first meeting, the doors --");
  var apiWas = engApi, oneOf = function () { return eng.list.find(function (x) { return x.name === "kim-q3"; }); };
  var row = function (name) { return $("#chrows").querySelector('.chrow[data-eng="' + name + '"]'); };
  var badge = function (b) {
    var p = b && b.querySelector(".chrp"), x = p && p.nextElementSibling;
    if (!x) return "";
    if (x.classList.contains("chdots")) return "dots";
    if (x.getAttribute("aria-label") === "unread") return "dot";
    var w = x.textContent.replace(/\s+/g, " ").trim();
    return /^job /.test(w) ? "job" : w;
  };
  var seen = function (name, v) { var m = engSeenMap(); if (v == null) m[name] = Math.floor(Date.now() / 1000) + 60; else m[name] = v; lsSet(ENG_SEEN_KEY, m); };
  var nowS = Math.floor(Date.now() / 1000);
  try {
    await ctx("none");
    chatsList(); await settle(1);
    eng.seat = { holder: "", queue: ["kim-q3"], waiting: [] };
    // ---- the badges' precedence: one row, two states at once ----
    var CASES = [
      ["ANSWER with unread", { status: "blocked" }, 0, "ANSWER"],
      ["ANSWER with a job", { status: "blocked", job: { state: "queued", place: 2 } }, null, "ANSWER"],
      ["working with unread", { status: "working" }, 0, "dots"],
      ["unread with a job", { status: "idle", job: { state: "queued", place: 1 } }, 0, "dot"],
      ["a job with SEAT", { status: "queued", job: { state: "running", since: nowS - 90 } }, null, "job"],
      ["a job with pinned", { status: "idle", pinned: 5, job: { state: "queued", place: 1 } }, null, "job"],
      ["SEAT with pinned", { status: "queued", pinned: 5 }, null, "#1 SEAT"],
      ["pinned with off", { status: "off", pinned: 5 }, null, "pinned"],
      ["off alone", { status: "off" }, null, "off"],
      ["idle, read", { status: "idle" }, null, ""]
    ];
    var got = [];
    CASES.forEach(function (c) {
      eng.list = LIST();
      var x = oneOf();
      Object.assign(x, c[1], { active: nowS - 30 });
      seen("kim-q3", c[2]);
      chatListPaint();
      var b = badge(row("kim-q3"));
      if (b !== c[3]) got.push(c[0] + ": " + b + ", was " + c[3]);
      var hc = $("#bChat").querySelector(".hcount"), n = chatUnreadTotal() + engAnswerCount();
      if ((hc ? +hc.textContent : 0) !== n) got.push(c[0] + ": the Chats count " + (hc ? hc.textContent : "none") + ", not " + n);
    });
    eq(got.join("; "), "", "each pair of states draws the badge it drew on 0.430.3, the Chats count the same sum");
    // Number One with a question open: ANSWER over working and over SEAT
    eng.list = LIST();
    var q1 = await plant({ kind: kindOf("task") + "_no1", title: "a question for the list's badge", content: "x" });
    try {
      var n1 = eng.list.find(function (x) { return x.name === NO1; });
      [["working", "ANSWER"], ["queued", "ANSWER"]].forEach(function (c) {
        n1.status = c[0]; seen(NO1, 0); chatListPaint();
        eq(badge(row(NO1)), c[1], "Number One asking, " + c[0] + ": " + c[1]);
      });
      ok($("#chrows").querySelector("[data-oqv]"), "Open questions is in the list while one is open");
      var oqB = $("#chrows").querySelector("[data-oqv]");
      ok(oqB.classList.contains("chrow"), "and is a row, as the conversations are");
      has(oqB.innerHTML, "chbadge ans", "its count is an ANSWER badge");
    } finally { unplant(q1); }
    // a computer thread: the dots over a count, a count over the mark
    var ct = chatThread({ id: "badge-c1", at: Date.now() });
    chats.list.push(ct);
    try {
      ct.busy = true; ct.unread = 2; chatListPaint();
      eq(badge($("#chrows").querySelector('.chrow[data-id="badge-c1"]')), "dots", "a thread at work with two unread: the dots");
      ct.busy = false; ct.mark = true; chatListPaint();
      eq(badge($("#chrows").querySelector('.chrow[data-id="badge-c1"]')), "2", "two unread and marked: the count");
      ct.unread = 0; chatListPaint();
      eq(badge($("#chrows").querySelector('.chrow[data-id="badge-c1"]')), "dot", "marked alone: the dot");
    } finally { chats.list = chats.list.filter(function (t) { return t !== ct; }); }

    // ---- an engineer first met counted as read ----
    var fresh = LIST().map(function (x) { return Object.assign(x, { active: nowS - 100, status: "idle" }); });
    put("engApi", function () { return Promise.resolve({ engineers: fresh, deploy: {}, seat: null }); });
    localStorage.removeItem(ENG_SEEN_KEY);
    var fetchReal = net[2].was;
    await fetchReal(true); await settle(1);
    var lit = fresh.filter(function (x) { return engUnread(x); }).map(function (x) { return x.name; });
    eq(lit.join(","), "", "a fresh device, the list fetched: no engineer unread");
    var hc0 = $("#bChat").querySelector(".hcount");
    eq(hc0 ? +hc0.textContent : 0, chatUnreadTotal() + engAnswerCount(), "the Chats count is the computer's unread and the ANSWER rows alone");
    eq(engUnreadCount(), 0, "with no engineer in it");
    fresh = fresh.map(function (x) { return Object.assign({}, x, x.name === "kim-q3" ? { active: nowS + 120 } : {}); });
    await fetchReal(true); await settle(1);
    ok(engUnread(eng.list.find(function (x) { return x.name === "kim-q3"; })), "one active later is then unread");
    put("engApi", apiWas);

    // ---- the doors, by their data-*: each opens its view ----
    eng.list = LIST(); eng.seat = null;
    chatsList(); await settle(1);
    // the rooms are a section of the list since 6b (chat-rebuild.md 5.6), no door
    var doors = [["queue", "openQueue"], ["rtv", "openRoutines", "rtnew", "rtSheet"], ["notes", "openNotes"]];
    var hasNotes = st.all.some(function (e) { return e.kind === "crew_note" && !e.deleted; });
    var pane = function () { return $("#dlg .chlistp"); };
    for (var i = 0; i < doors.length; i++) {
      var d = doors[i], el = pane().querySelector("[data-" + d[0] + "]"), fn = d[1];
      if (!el && d[2]) { el = pane().querySelector("[data-" + d[2] + "]"); fn = d[3]; }
      if (d[0] === "notes" && !el && !hasNotes) continue;
      ok(el, "with the key, a door by data-" + d[0] + (d[2] ? " (or data-" + d[2] + ")" : ""));
      if (!el) continue;
      var sp = (function (n) { var was = eval(n), s = { calls: 0 }; put(n, function () { s.calls++; }); s.done = function () { put(n, was); }; return s; })(fn);
      el.click(); await settle(1);
      sp.done();
      eq(sp.calls, 1, "data-" + (el.dataset[d[0]] != null ? d[0] : d[2]) + " opens " + fn);
      chatsList(); await settle(1);
    }
    lsSet("lcars.deck.engkey", "");
    chatListPaint();
    ok(!pane().querySelector("[data-queue]") && !pane().querySelector("[data-sec=rooms]"), "without the key, no Queue door nor Rooms section");
    ok(pane().querySelector("[data-rtv],[data-rtnew]"), "Routines' door stays");

    // ---- 5c: what he sees after (chat-rebuild.md 5.5, 5) ----
    if (typeof convBadge === "function") {
      var DOORS = ["queue", "rooms", "rtv", "rtnew", "notes"], keyed = [false, true];
      for (var ki = 0; ki < keyed.length; ki++) {
        lsSet("lcars.deck.engkey", keyed[ki] ? "k" : ""); chatListPaint();
        var asRow = DOORS.filter(function (d) { return pane().querySelector(".chrow[data-" + d + "]"); });
        eq(asRow.join(","), "", "ID-3: no door is a chat row (" + (keyed[ki] ? "with" : "without") + " the key)");
        var pills = Array.prototype.filter.call(pane().querySelectorAll(".chdoors .pill"), function (b) { return DOORS.some(function (d) { return b.dataset[d] != null; }); });
        eq(pills.length, keyed[ki] ? 3 : 2, "the strip's pills carry them: Queue with the key, Routines and Notes always (6b: Rooms is a section)");
        ok(pills.every(function (b) { return b.querySelector("svg.ic") && !/k-/.test(b.className); }), "each a drawn icon, no kind colour (ID-1)");
      }
      ok(Array.prototype.every.call(pane().querySelectorAll("#chrows .chav"), function (a) { return /\bk-[a-z0-9]+/.test(a.className); }),
         "ID-1: every avatar on the list carries its row's kind");
      ok(/^Notes( \d+)?$/.test(pane().querySelector(".chdoors [data-notes]").textContent.trim()), "a count is a word beside its label");
      // ID-9: no key, one line and Give the key
      lsSet("lcars.deck.engkey", ""); chatListPaint();
      var kl = pane().querySelector(".chkey");
      ok(kl && /The crew needs the engineer key on this device/.test(kl.textContent), "ID-9: no key, one plain line in Crew");
      var kb = kl && kl.querySelector("button.pill[data-key]");
      eq(kb && kb.textContent, "Give the key", "and a Give the key button");
      ok(pane().innerHTML.indexOf("\u2692") < 0, "no glyph");
      var kAsk = (function () { var was = engKeyAsk, s2 = { calls: 0 }; put("engKeyAsk", function () { s2.calls++; return Promise.resolve(false); }); s2.done = function () { put("engKeyAsk", was); }; return s2; })();
      kb.click(); await settle(1);
      var gk = vMatch(vWords("give the engineer key"), 0);
      eq(gk && gk.cmd.say, "give the engineer key", "\"give the engineer key\" is an order");
      await gk.cmd.fn(gk.arg); await settle(1);
      kAsk.done();
      eq(kAsk.calls, 2, "the button and the order both ask for the key");
      // ID-4: + without the key a computer chat at once; with it a sheet
      ok(!pane().querySelector(".chfoot"), "ID-4: no field or button at the list's foot");
      var before = chats.list.length;
      $("#chnew").click(); await settle(1);
      ok(chats.list.length === before + 1 && chatShown() && !chatShown().eng, "without the key + starts a computer chat at once");
      chats.list = chats.list.filter(function (t) { return t !== chatShown(); });
      lsSet("lcars.deck.engkey", "k");
      chatsList(); await settle(1);
      $("#chnew").click(); await settle(1);
      ok(!$("#chnewsc").hidden, "with the key + opens a sheet");
      eq(Array.prototype.map.call($("#chnewsc").querySelectorAll(".chopt b"), function (b) { return b.textContent; }).join("|"), "Chat|Engineer\u2026|Room\u2026", "its rows: and a room since 6b (chat-rebuild.md 5.6)");
      ok(chatEscape() && $("#chnewsc").hidden, "Escape closes the sheet first");
      $("#chnew").click(); await settle(1);
      var pr = (function () { var was = lcarsPrompt, s3 = { calls: [] }; put("lcarsPrompt", function (o) { s3.calls.push(o); return Promise.resolve(null); }); s3.done = function () { put("lcarsPrompt", was); }; return s3; })();
      $("#chnewsc").querySelector('[data-new="eng"]').click(); await settle(1);
      pr.done();
      eq(pr.calls.length + ":" + (pr.calls[0] || {}).ok, "1:Start", "its Engineer row asks the name, its button Start");
      ok($("#chnewsc").hidden, "the sheet gone");
      // ID-8: the status line only when something waits
      chatsList(); await settle(1);
      var waitN = chatUnreadTotal() + engAnswerCount();
      if (!waitN) ok($("#chlstat").hidden && !$("#chlstat").textContent, "ID-8: nothing waiting, no status line");
      var w8 = chatThread({ id: "wait-c8", at: Date.now() });
      chats.list.push(w8);
      w8.unread = 1; chatListPaint();
      eq($("#chlstat").textContent, (waitN + 1) + " waiting", "one more waiting: \"" + (waitN + 1) + " waiting\"");
      ok(!$("#chlstat").hidden, "shown");
      // "next unread" walks the one list: an ANSWER row first, then the list's order
      eng.list = LIST(); eng.list.find(function (x) { return x.name === "kim-q3"; }).status = "blocked"; chatListPaint();
      var nu = (function () { var was = chatsOpen, s4 = { calls: [] }; put("chatsOpen", function (id) { s4.calls.push(id); }); s4.done = function () { put("chatsOpen", was); }; return s4; })();
      chatNextUnread();
      eq(nu.calls[0], oqCount() ? undefined : "eng-kim-q3", "\"next unread\": an engineer waiting on an answer before an unread chat");
      eng.list = LIST(); chatListPaint();
      nu.calls.length = 0; chatNextUnread();
      var firstUn = chatRows("").computer.filter(function (r) { return r.x.count || r.x.dot; })[0];
      if (!oqCount()) ok(nu.calls.length === 1 && firstUn && nu.calls[0] === firstUn.t.id, "then the first unread row in the list's order");
      nu.done();
      chats.list = chats.list.filter(function (t) { return t !== w8; });
      // #17: a link to a conversation not on this device
      chatsList(); closeOv(); hideToast(); await settle(1);
      var luW = lastUrl; lastUrl = null;
      chatsRoute(["sid-gone"]);
      lastUrl = luW; await settle(1);
      ok($("#dlg").classList.contains("th-gone") && $(".chgone") && /This conversation is not on this device\./.test($(".chgone").textContent), "#17: its pane's empty state");
      ok(!$("#toast").classList.contains("on"), "and no toast");
      var cNew = chats.list.length;
      $("#chgonenew").click(); await settle(1);
      ok(chats.list.length === cNew + 1 && !$("#dlg").classList.contains("th-gone") && chatShown(), "New chat there opens one");
      chats.list = chats.list.filter(function (t) { return t !== chatShown(); });
      chatsRoute(["sid-gone"]); await settle(1);
      ok(chatEscape() && !$("#dlg").classList.contains("th-gone"), "Escape from it is the list");
    }
  } finally {
    put("engApi", apiWas);
    lsSet("lcars.deck.engkey", "k");
    eng.list = LIST(); eng.seat = null; eng.at = Date.now() + 1e9;
    localStorage.removeItem(ENG_SEEN_KEY);
    chatListPaint();
  }
}
