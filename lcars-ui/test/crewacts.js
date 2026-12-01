/* The crew's acts (docs/design/chat-rebuild.md 5.8, 3), appended after
   tests.js by gen.py and called from its last phase. Written on 0.433.0's
   page before stage 8 moved anything, and held unchanged across it:
   CREW_ACTS_PINS (crewacts.json) is the request each act sends - its path,
   method, headers in order and body bytes - through a stand-in fetch under
   apiNet, from every door this block drives (since 8b the Crew view's cards
   and Shipped's Roll back where the thread's ⋯ was); then that rollback,
   deploy, clear, remove and a job's cancel send nothing without their sheet's
   yes, that the yes goes to the
   engineer the sheet was opened for, and engDeployFollow's lines. The
   login, the key and the engineers are made up: the file is public. With
   `"acts": null` the block prints what it recorded (CREWACTS_JSON) and fails. */
async function crewActsDom() {
  console.log("\n-- the crew's acts: their requests and their sheets (chat-rebuild 5.8: crewacts.json) --");
  closeOv(); hideToast(); runTimers(); await settle(2);
  var L = CREW_ACTS_PINS.login;
  var was = { key: lsGet("lcars.deck.engkey", ""), user: cfg.user, pass: cfg.pass, list: eng.list, at: eng.at, chat: chat, sel: st.sel,
              fetch: fetch, rnd: Math.random, qdata: qv.data };
  // a function by name, swapped (chatorders.js's way: a direct eval here)
  var SWAP = null, swapped = [];
  var get = function (n) { try { return eval(n); } catch (e) { return undefined; } };
  var put = function (n, f) { SWAP = f; try { eval(n + " = SWAP"); } catch (e) {} return get(n) === f; };
  var stub = function (n, f) { swapped.push([n, get(n)]); put(n, f); };
  // the poll and the list's read are left out: what they would draw is not
  // what is pinned, and a GET is never an act
  stub("engPoll", function () {});
  stub("engListFetch", function () { return Promise.resolve(); });
  stub("queueFetch", function () { qv.busy = false; queuePaint(); return Promise.resolve(); });
  var REC = [], base = cfg.base.replace(/\/+$/, "");
  fetch = function (url, init) {
    init = init || {};
    var hs = [];
    for (var k in init.headers || {}) hs.push([k, init.headers[k]]);
    if ((init.method || "GET") !== "GET") {
      REC.push({ path: String(url).slice(base.length), method: init.method, headers: hs, body: init.body === undefined ? null : String(init.body) });
    }
    return Promise.resolve({ ok: true, status: 200, statusText: "OK", text: function () { return Promise.resolve("{}"); },
                             json: function () { return Promise.resolve({}); } });
  };
  lsSet("lcars.deck.engkey", L.key);
  cfg.user = L.user; cfg.pass = L.pass;
  Math.random = function () { return 0.5; };      // a new engineer's slug's tail, fixed
  var LIST = function () {
    return [{ name: NO1, title: "Number One", status: "idle", active: 1 }, { name: "reyes-x1", title: "Ana Reyes", status: "idle", active: 1 },
            { name: "brandt-k2", title: "Ana Brandt", status: "idle", active: 1 },
            { name: "kim-q3", title: "Harry Kim", status: "idle", active: 1, remote_name: "made-up remote",
              git: { branch: "eng/kim-q3", ahead: 2, last: "a made-up commit", base: "main" } }];
  };
  var QUEUE = function () {
    return { live: { version: "0.0.2" }, deploys: [{ name: "kim-q3", title: "Harry Kim", ts: 1700000000, verb: "deploy", live: true, versions: [{ v: "0.0.2", head: "a made-up change" }] }], seat: { holder: "", queue: [{ name: "reyes-x1", title: "Ana Reyes" }, { name: "kim-q3", title: "Harry Kim" }],
             jobs: { runs: [], queue: [{ id: "kim-q3-job-1", name: "kim-q3", title: "Harry Kim", label: "a suite", place: 1, t: 1 }] } } };
  };
  var made = [];
  var thread = function (name, title, stv) {
    var had = !!chatFind("eng-" + name), t = engThread(name, title);
    if (!had) made.push(t.id);
    t.eng.st = Object.assign({ status: "idle", git: { branch: "eng/" + name, ahead: 2, last: "a made-up commit", base: "main" } }, stv || {});
    t.eng.done = []; t.eng.deploy = null; t.eng.depKey = undefined;
    return t;
  };
  // the stage of each door: the list as LIST, the chats on Harry Kim's
  // thread (or none), nothing recorded yet
  var ctx = async function (c, stv) {
    chatsList(); closeOv(); hideToast(); await settle(1);
    st.sel = null;
    eng.list = LIST(); eng.at = Date.now() + 1e9; eng.pinning = {};
    qv.data = QUEUE(); qv.confirm = null; qv.jconfirm = null;
    chat = chatComputer(); chat.busy = false;
    var t = null;
    if (c === "eng") { t = thread("kim-q3", "Harry Kim", stv); chatsOpen(t.id); }
    await settle(1);
    REC.length = 0;
    return t;
  };
  var sheet = function () { var m = crewFm(); return m && m.sheet; };
  var up = function () { var m = crewFm(); return !!(m && m.scrim && !m.scrim.hidden); };
  var more = async function (act) {
    chatSheet("more"); await settle(1);
    var b = sheet() && sheet().querySelector('[data-act="' + act + '"]');
    if (!b) return false;
    click(b); await settle(2);
    return true;
  };
  var yesBtn = function () { return sheet() && (sheet().querySelector(".pill.go") || sheet().querySelector(".pill.danger")); };
  var yes = async function () { var b = up() && yesBtn(); if (b) { click(b); await settle(3); } return !!b; };
  var say = async function (words) {
    var h = vMatch(vWords(words), 0);
    if (!h) return false;
    try { await h.cmd.fn(h.arg); } catch (e) { console.log("    threw: " + e.message); }
    await settle(3);
    return true;
  };
  var queueUp = async function () { await openQueue(); await settle(2); qv.data = QUEUE(); queuePaint(); REC.length = 0; };
  // a pill of the Crew view: a card's (data-eng) or Shipped's Roll back
  var card = async function (verb, name) {
    await queueUp();
    var b = $("#qtl").querySelector('[data-verb="' + verb + '"]' + (name ? '[data-eng="' + name + '"]' : ""));
    if (!b || b.disabled) return false;
    click(b); await settle(3);
    return true;
  };
  var rec = {}, lost = [];
  // one door of an act: what it sent, kept (the first door) or compared
  var door = function (act, name) {
    var got = JSON.stringify(REC);
    if (!(act in rec)) rec[act] = REC.slice();
    var want = CREW_ACTS_PINS.acts ? JSON.stringify(CREW_ACTS_PINS.acts[act]) : JSON.stringify(rec[act]);
    if (got !== want) lost.push(act + " by " + name + ": sent " + got.slice(0, 400) + (CREW_ACTS_PINS.acts ? ", pinned " + want.slice(0, 400) : ""));
    REC.length = 0;
  };
  try {
    // ---- the bytes of every act, from each of its doors ----
    await ctx("eng"); await card("deploy", "kim-q3"); await yes(); door("deploy", "the card's Deploy");
    await ctx("eng"); await say("deploy this"); await yes(); door("deploy", "\"deploy this\"");
    await ctx("none"); await say("deploy kim"); await yes(); door("deploy", "\"deploy kim\"");
    await ctx("eng"); await card("rollback"); await yes(); door("rollback", "Shipped's Roll back");
    await ctx("eng"); await say("roll back the deploy"); await yes(); door("rollback", "\"roll back the deploy\"");
    await ctx("none"); await say("roll back the deploy"); await yes(); door("rollback", "\"roll back the deploy\" with no thread");
    var clearDoor = async function (name) {
      var f = $("#chclearhead");
      if (f) f.value = "a made-up heading";
      await yes(); door("clear", name);
    };
    await ctx("eng"); await more("clear"); await clearDoor("⋯ Clear conversation");
    eq(["deploy", "rollback", "refresh", "page", "code", "pin", "unpin", "dismiss"].filter(function (a) { return CHAT_MORE[a]; }).join(","), "",
       "⋯ holds none of the admin: it is the card's");
    await ctx("eng"); await say("clear the conversation"); await clearDoor("\"clear the conversation\"");
    await ctx("eng"); await card("refresh", "kim-q3"); door("refresh", "the card's Refresh");
    await ctx("eng"); await say("refresh this engineer"); door("refresh", "\"refresh this engineer\"");
    await ctx("none"); await say("refresh engineer kim"); door("refresh", "\"refresh engineer kim\"");
    var g = await ctx("eng"), gm = chatMountFor(g);
    if (gm && gm.gauge) { gm.gauge.classList.add("over"); engGaugeTap(g); await settle(1); await yes(); }
    door("refresh", "the amber gauge");
    await ctx("none"); await say("refresh number one"); door("refresh-no1", "\"refresh number one\"");
    await ctx("eng"); await card("pin", "kim-q3"); await yes(); door("pin", "the card's Pin");
    await ctx("none"); await say("pin engineer kim"); door("pin", "\"pin engineer kim\"");
    var pinned = function () { eng.list.forEach(function (x) { if (x.name === "kim-q3") x.pinned = 1; }); };
    await ctx("eng", { pinned: 1 }); pinned(); await card("unpin", "kim-q3"); await yes(); door("unpin", "the card's Unpin");
    await ctx("none"); pinned(); await say("unpin engineer kim"); door("unpin", "\"unpin engineer kim\"");
    await ctx("eng"); await card("dismiss", "kim-q3"); door("dismiss", "the card's Dismiss");
    await ctx("none"); await say("dismiss engineer kim"); door("dismiss", "\"dismiss engineer kim\"");
    await ctx("none"); eng.list.forEach(function (x) { if (x.name === "kim-q3") { x.dismissed = 1; x.status = "off"; } });
    await say("bring back engineer kim"); door("recall", "\"bring back engineer kim\"");
    await ctx("none"); eng.list.forEach(function (x) { if (x.name === "kim-q3") { x.dismissed = 1; x.status = "off"; } });
    await card("recall", "kim-q3"); door("recall", "the dismissed card's Bring back");
    await ctx("none"); await say("new engineer kim"); door("start", "\"new engineer kim\"");
    made.push("eng-kim-i");
    await ctx("none"); await queueUp(); await say("move down ana reyes"); door("move", "\"move down ana reyes\"");
    await ctx("none"); await queueUp();
    var qb = $("#qtl").querySelector('[data-qn="reyes-x1"] [data-qact="down"]');
    if (qb) { click(qb); await settle(2); }
    door("move", "the row's ↓");
    await ctx("none"); await queueUp(); await say("remove from the queue harry kim"); await say("confirm the removal"); door("remove", "\"confirm the removal\"");
    await ctx("none"); await queueUp();
    var rb = $("#qtl").querySelector('[data-qn="kim-q3"] [data-qact="remove"]');
    if (rb) { click(rb); await settle(1); await yes(); }
    door("remove", "the row's remove, then the sheet's Remove");
    await ctx("none"); await say("put back in the queue harry kim"); door("restore", "\"put back in the queue harry kim\"");
    await ctx("none"); await queueUp(); await say("cancel kim job"); await yes();
    door("jobcancel", "\"cancel kim job\", then the sheet's Cancel the job");
    await ctx("none"); await queueUp();
    var jc = $("#qtl").querySelector("[data-qjc]");
    if (jc) { click(jc); await settle(1); await yes(); }
    door("jobcancel", "the job's cancel, then the sheet's Cancel the job");
    if (!CREW_ACTS_PINS.acts) {
      console.log("CREWACTS_JSON " + JSON.stringify(rec));
      eq(lost.join("; "), "", "each act's doors send the same bytes");
      ok(false, "crewacts.json has no acts yet: the block printed what it recorded (CREWACTS_JSON)");
    } else {
      eq(Object.keys(rec).join(","), Object.keys(CREW_ACTS_PINS.acts).join(","), "every pinned act was driven");
      eq(lost.join("; "), "", "each act sends the bytes pinned on 0.433.0, from every door");
    }
    eq(REC.length, 0, "nothing sent outside a door");

    // ---- no rollback, deploy or clear without the sheet's yes ----
    var noYes = [["deploy", function () { return card("deploy", "kim-q3"); }, "the card's Deploy"], ["deploy", function () { return say("deploy this"); }, "\"deploy this\""],
      ["deploy", function () { return say("deploy kim"); }, "\"deploy kim\"", "none"],
      ["rollback", function () { return card("rollback"); }, "Shipped's Roll back"], ["rollback", function () { return say("roll back the deploy"); }, "\"roll back the deploy\""],
      ["rollback", function () { return say("roll back the deploy"); }, "\"roll back the deploy\" with no thread", "none"],
      ["remove", function () { return queueUp().then(function () { return say("remove from the queue harry kim"); }); }, "\"remove from the queue harry kim\"", "none"],
      ["remove", function () { return queueUp().then(function () { var b = $("#qtl").querySelector('[data-qn="kim-q3"] [data-qact="remove"]'); if (b) click(b); return settle(1); }); }, "the row's remove", "none"],
      ["jobcancel", function () { return queueUp().then(function () { return say("cancel kim job"); }); }, "\"cancel kim job\"", "none"],
      ["jobcancel", function () { return queueUp().then(function () { var b = $("#qtl").querySelector("[data-qjc]"); if (b) click(b); return settle(1); }); }, "the job's cancel", "none"],
      ["pin", function () { return card("pin", "kim-q3"); }, "the card's Pin"],
      ["clear", function () { return more("clear"); }, "⋯ Clear"], ["clear", function () { return say("clear the conversation"); }, "\"clear the conversation\""]];
    var leaks = [], unasked = [];
    for (var i = 0; i < noYes.length; i++) {
      var d = noYes[i];
      var ways = [["Cancel", function () { var c = sheet() && sheet().querySelector('[data-act="no"]'); if (c) click(c); }],
                  ["Escape", function () { chatKey({ key: "Escape", preventDefault: function () {}, stopPropagation: function () {} }); }],
                  ["a tap beside it", function () { var m = crewFm(); if (m && m.scrim) chatSheetTap({ target: m.scrim }); }]];
      for (var w = 0; w < ways.length; w++) {
        await ctx(d[3] || "eng");
        await d[1]();
        if (!up() || !yesBtn()) unasked.push(d[2]);
        if (REC.length) leaks.push(d[2] + " sent before its yes");
        ways[w][1](); await settle(3);
        if (up() && yesBtn()) leaks.push(d[2] + ": the sheet still up after " + ways[w][0]);
        if (REC.length) leaks.push(d[2] + " then " + ways[w][0] + " sent " + REC.map(function (r) { return r.path; }).join(","));
      }
    }
    eq(unasked.join("; "), "", "rollback, deploy, clear, remove, a job's cancel and the card's pin each ask in a sheet from every door");
    eq(leaks.join("; "), "", "and send nothing before its yes, nor after Cancel, Escape or a tap beside it");
    // roll back asked with no engineer's thread open (decision 4): nothing
    // goes by the order alone; and a job's cancel has no spoken yes, so
    // "confirm the removal" said after one is asked never stops it
    await ctx("none"); await say("roll back the deploy");
    eq(REC.length, 0, "\"roll back the deploy\" with no thread open sends nothing by itself");
    await ctx("none"); await queueUp(); await say("cancel kim job"); await say("confirm the removal");
    eq(REC.length, 0, "\"cancel kim job\", then \"confirm the removal\": the job is not cancelled by voice");

    // ---- what the sheets name, and where the orders land (8b) ----
    await ctx("none"); await say("roll back the deploy");
    var rbt = (sheet() && sheet().textContent) || "";
    ok(up() && /v0\.0\.2/.test(rbt) && /Harry Kim/.test(rbt), "the rollback's sheet names the last deploy's version and whose it was (said: " + rbt.slice(0, 160) + ")");
    // the record the server marks live is the one cmd_rollback reverts: named
    // though a newer one (not landed, or not live) stands above it
    await ctx("none"); await queueUp();
    qv.data.deploys.unshift({ name: "brandt-k2", title: "Ana Brandt", ts: 1700000600, verb: "deploy", outcome: "done", versions: [{ v: "0.0.3" }] });
    await say("roll back the deploy");
    rbt = (sheet() && sheet().textContent) || "";
    ok(/v0\.0\.2/.test(rbt) && /Harry Kim/.test(rbt) && !/0\.0\.3|Ana Brandt/.test(rbt), "a newer record not marked live: the sheet still names the live one (said: " + rbt.slice(0, 160) + ")");
    await ctx("none"); await queueUp(); qv.data.deploys.forEach(function (d) { d.live = false; }); await say("roll back the deploy");
    ok(up() && /cannot be told/.test((sheet() && sheet().textContent) || ""), "no record marked live: it says it cannot tell");
    eq(REC.length, 0, "and sends nothing");
    await ctx("none"); await queueUp(); qv.data.deploys = []; await say("roll back the deploy");
    ok(up() && /cannot be told/.test((sheet() && sheet().textContent) || ""), "with no deploy on record it says plainly it cannot tell");
    eq(REC.length, 0, "and sends nothing");
    await ctx("none"); await say("deploy kim");
    ok($("#qtl") && up() && (st.route || {}).v === "queue", "\"deploy kim\" lands on the Crew view, its sheet up");
    ok(!!$("#qc-kim-q3"), "with Harry Kim's card on it");
    await ctx("eng"); chat.eng.done = []; await say("deploy this");
    ok($("#qtl") && up(), "\"deploy this\" too, from his thread");
    await ctx("eng"); await more("card"); await settle(2);
    ok($("#qtl") && !!$("#qc-kim-q3"), "⋯'s Crew card › opens the Crew view at his card");

    // ---- the engineer acted on is the one the sheet was opened for ----
    await ctx("eng"); await card("deploy", "kim-q3");
    var b = thread("reyes-x1", "Ana Reyes");
    chatsOpen(b.id); await settle(1);
    await yes();
    ok(REC.every(function (r) { return r.path.indexOf("/reyes-x1/") < 0; }), "a deploy sheet opened for Harry Kim, the thread changed to Ana Reyes: nothing goes to hers" +
       " (sent " + JSON.stringify(REC.map(function (r) { return r.path; })) + ")");
    // the sheet left up while the conversation under it changes (a split's
    // other pane, a patch): its yes is still the act it asked
    await ctx("eng"); await card("deploy", "kim-q3");
    var held = yesBtn();
    chat = thread("reyes-x1", "Ana Reyes");
    if (held) { click(held); await settle(3); }
    ok(REC.length === 1 && REC[0].path === "/engineer/kim-q3/deploy", "the yes of a sheet asked for Harry Kim deploys his work though the thread under it changed" +
       " (sent " + JSON.stringify(REC.map(function (r) { return r.path; })) + ")");
    // a name two engineers share by a part is a refusal, never a guess
    await ctx("none"); await say("pin ana");
    eq(REC.length, 0, "\"pin ana\" with two Anas sends nothing");

    // ---- the deploy's lines in the thread (engDeployFollow) ----
    var t = await ctx("eng"), e = t.eng, last = function () { return e.done[e.done.length - 1] || {}; };
    await card("deploy", "kim-q3"); await yes();
    eq(last().text, "Deploy asked for", "a deploy asked here: its line at once");
    engDeployFollow(t, { started: 1, state: "done", verb: "deploy", name: "kim-q3", msg: "the last one's" });
    eq(last().text, "Deploy asked for", "the state still the last deploy's: the line kept");
    engDeployFollow(t, { started: 2, state: "running", verb: "deploy", name: "kim-q3" });
    ok(last().text === "deploy running" && last().live, "then running, live");
    engDeployFollow(t, { started: 2, state: "done", verb: "deploy", name: "kim-q3", msg: "0.0.2" });
    ok(last().text === "deploy done: 0.0.2" && last().cls === "ok" && !e.deploy, "then done, green, and let go");
    t = await ctx("eng"); e = t.eng;
    var n0 = e.done.length;
    engDeployFollow(t, { started: 5, state: "running", verb: "deploy", name: "kim-q3" });
    eq(e.done.length, n0, "one started elsewhere: nothing told from the first poll");
    engDeployFollow(t, { started: 5, state: "running", verb: "deploy", name: "kim-q3" });
    eq(e.done.length, n0, "nor again while it stands");
    engDeployFollow(t, { started: 5, state: "done", verb: "deploy", name: "kim-q3", msg: "0.0.3" });
    ok(last().text === "Deploy: ✓ 0.0.3" && last().cls === "ok", "from the second poll on: its end told");
    engDeployFollow(t, { started: 6, state: "running", verb: "deploy", name: "reyes-x1" });
    eq(e.done.length, n0 + 1, "another engineer's deploy is not told in his thread");
    engDeployFollow(t, { started: 7, state: "queued", verb: "rollback", name: "reyes-x1" });
    eq(last().text, "Rollback: starting…", "a rollback is told on any thread");
    engDeployFollow(t, { started: 8, state: "failed", verb: "deploy", name: "kim-q3", msg: "the suite failed" });
    ok(last().text === "Deploy: ✗ the suite failed" && last().cls === "bad", "a failure, red");
    t = await ctx("eng"); e = t.eng;
    await card("deploy", "kim-q3"); await yes();
    engDeployFollow(t, { started: 9, state: "running", verb: "deploy", name: "kim-q3" });
    engDeployFollow(t, { started: 9, state: "failed", verb: "deploy", name: "kim-q3", msg: "refused" });
    ok(last().text === "deploy failed: refused" && last().cls === "bad", "one asked here that fails: its line red");
  } finally {
    fetch = was.fetch; Math.random = was.rnd;
    swapped.forEach(function (s) { put(s[0], s[1]); });
    queueStop(); qv.data = was.qdata; qv.confirm = null; qv.jconfirm = null;
    chatsList(); closeOv(); hideToast();
    chats.list = chats.list.filter(function (x) { return made.indexOf(x.id) < 0; });
    lsSet("lcars.deck.engkey", was.key); cfg.user = was.user; cfg.pass = was.pass;
    eng.list = was.list; eng.at = was.at; eng.pinning = {}; chat = was.chat; st.sel = was.sel;
    await settle(2);
  }
}
