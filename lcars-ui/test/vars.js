/* ===================== variables ({=...}, docs/design/variables.md) =====================
   Appended to the behaviour bundle after tests.js (gen.py). The evaluator's
   table runs at load, on entries of its own that the journal does not hold;
   what needs rows in the journal (the globals, the lowest id, a Secret
   global), the reader, the popover, Define and the voice runs later, from
   tests.js's last phase (varsDom). Every name the suite defines starts zz,
   which no entry of the journal's own is likely to: the deploy's suite
   reads the live journal. */
(function () {
  console.log("\n-- variables: the evaluator --");
  var a0 = TEST.asserts;
  var E = { id: 990001, kind: "personal_log", title: "Order", content: "", created_at_utc: "2026-11-08 07:30:00",
            tags: ["office", "monthly"], done_bool: 0, value_float: 12.5, value_int: 0, classification: 0 };
  var ent = function (content, extra) {
    return Object.assign({}, E, { id: E.id + Math.floor(Math.random() * 9000), content: content }, extra || {});
  };
  var show = function (src, e) { var r = varCompute(src, e || E); return r.err ? "ERR " + r.err : r.show; };
  var T = [
    // arithmetic, and how tight each operator binds
    ["1 + 2", "3"], ["7 - 10", "-3"], ["2 * 3.5", "7"], ["7 / 2", "3.5"], ["7 % 3", "1"], ["2 ^ 10", "1024"],
    ["2 ^ 3 ^ 2", "512"], ["-2 ^ 2", "-4"], ["(1 + 2) * 3", "9"], ["1 + 2 * 3", "7"], ["0.1 + 0.2", "0.3"], ["--3", "3"],
    // comparison, logic
    ["1 < 2", "yes"], ["2 <= 2", "yes"], ["3 > 4", "no"], ["3 >= 3", "yes"], ["1 == 1", "yes"], ["1 = 1", "yes"],
    ["1 != 1", "no"], ['"a" == "a"', "yes"], ['"a" < "b"', "yes"], ['1 == "1"', "yes"],
    ["yes and no", "no"], ["yes or no", "yes"], ["not no", "yes"], ["not 1 > 2", "yes"], ["nothing", ""], ["true", "yes"],
    // text
    ['"a" + 1', "a1"], ['"Acme" + " " + "Ltd"', "Acme Ltd"], ["“curly”", "curly"], ['"say \\"hi\\""', 'say "hi"'],
    ['upper("abc")', "ABC"], ['lower("AbC")', "abc"], ['len("abc")', "3"], ["text(4) + 1", "41"], ['number("4") + 1', "5"],
    // dates and durations
    ["2026-11-08 + 3d", "2026-11-11"], ["2026-11-11 - 2026-11-08", "3 days"], ["2026-11-08 - 2w", "2026-10-25"],
    ["days(2026-11-08, 2026-12-25)", "47"], ["days(2026-03-28, 2026-03-30)", "2"], ["2h + 30min", "2h 30min"], ["90min", "1h 30min"],
    ["2w / 1d", "14"], ["3d * 2", "6 days"], ["-1d", "-1 day"], ['date(2026-11-08, "d MMM yyyy")', "8 Nov 2026"],
    ['date(2026-11-08, "dddd")', "Sunday"], ["2026-11-08 09:30 + 90min", "2026-11-08 11:00"], ["2026-11-08 < 2026-11-09", "yes"],
    // lists and their functions
    ["[1, 2, 3]", "1, 2, 3"], ["sum([1, 2, 3])", "6"], ["avg([1, 2, 3, 4])", "2.5"], ["min(3, 1, 2)", "1"], ["max([3, 9, 2])", "9"],
    ["count([1, 2])", "2"], ["len([1, 2, 3])", "3"], ["first([4, 5])", "4"], ["last([4, 5])", "5"], ["sort([3, 1, 2])", "1, 2, 3"],
    ['join([1, 2], "-")', "1-2"], ["[1] + [2]", "1, 2"], ["first([])", ""],
    // formatting
    ["round(2.567, 1)", "2.6"], ["round(2.5)", "3"], ["abs(-3)", "3"], ["floor(2.9)", "2"], ["ceil(2.1)", "3"],
    ['fmt(3.14159, "0.00")', "3.14"], ['fmt(2, "0.0")', "2.0"], ['if(1 > 2, "a", "b")', "b"], ['if(yes, "a")', "a"], ["if(no, 1)", ""],
    // the entry's fields
    ["id", String(E.id)], ["kind", "personal_log"], ["title", "Order"], ["tags", "office, monthly"], ["done", "no"],
    ["value", "12.5"], ["level", "Unclassified"], ["value * 2", "25"],
    // every error, in place
    ["1 / 0", "ERR division by zero"], ["5 % 0", "ERR division by zero"], ['"a" * 2', "ERR not a number"],
    ["zzundefined", "ERR not defined"], ["1 +", "ERR not understood: it ends early"], ["(1", "ERR not understood: it ends early"], ["(1 2", "ERR not understood: expected )"],
    ["1 2", "ERR not understood: what follows"], ["@", "ERR not understood: @"], ["10km / 50min", "ERR not understood: 10km"], ['"open', "ERR not understood: a quote left open"],
    ["zzfn(1)", "ERR no such function: zzfn"], ["round()", "ERR round takes 1 or 2"], ["days(1, 2)", "ERR not a date"],
    ["min([])", "ERR an empty list"], ["10 ^ 400", "ERR too big"], ["2026-02-30", "ERR not understood: 2026-02-30"],
    ["", "ERR not understood: nothing to work out"], ["global", "ERR not understood: global needs a name"],
    ["(".repeat(70) + "1" + ")".repeat(70), "ERR too deep"], ["1+".repeat(1100) + "1", "ERR too long"],
    ["#999999999.title", "ERR not found"], ["title.x", "ERR not an entry"],
    // a ? b : c, if's other spelling: looser than or, right-associative, lazy
    ['1 > 2 ? "a" : "b"', "b"], ['yes ? "a" : "b"', "a"], ["1 + 1 == 2 ? 10 : 20", "10"],
    ['3 > 5 ? "big" : 3 > 1 ? "mid" : "small"', "mid"], ['0 > 1 ? "a" : 0 > 2 ? "b" : "c"', "c"],
    ["no or yes ? 1 : 2", "1"], ["yes ? 1 / 0 : 2", "ERR division by zero"], ["no ? 1 / 0 : 2", "2"],
    ["yes ? 1 : 1 / 0", "1"], ['yes ? "a:b" : "c?d"', "a:b"], ["(yes ? 2 : 3) * 4", "8"], ["if(no, 1, yes ? 5 : 6)", "5"],
    ["[no ? 1 : 2, 3]", "2, 3"], ["yes ? 1", "ERR not understood: it ends early"], ["yes ? 1 2", "ERR not understood: expected :"], ["yes ? 1 : ", "ERR not understood: it ends early"],
    ["1 : 2", "ERR not understood: :"], ["a :: b", "ERR not understood: :"],
  ];
  T.forEach(function (t) { eq(show(t[0]), t[1], "{=" + t[0].slice(0, 40) + "}"); });

  // the step budget: a run that has spent it stops at the next step
  var S = varRun();
  S.steps = VAR_BUDGET - 2;
  eq(varCompute("1 + 2 + 3", E, S).err, "too long", "a run past its budget says so");

  // an entry's own lines: every literal, the expression, the lookup order
  var own = ent("price:: 12.5\nqty:: 4\ntotal:: = round(price * qty * 1.19, 1)\ndeadline:: 2027-04-12\n" +
                "client:: Acme Ltd\nzz-dash:: 5\ntitle:: not the title\n```\nfenced:: 1\n```\n");
  eq(show("price * 2", own), "25", "a number line is a number");
  eq(show("total", own), "59.5", "an = line is worked out, in its entry");
  eq(show("deadline + 1d", own), "2027-04-13", "a date line is a date");
  eq(show("client", own), "Acme Ltd", "a text line is text: a glossary's term");
  eq(show("zz_dash", own), "5", "a - in a key is _ in a name");
  eq(show("ZZ_DASH + CLIENT", own), "5Acme Ltd", "names are case-blind");
  eq(show("title", own), "Order", "a line named like a field is not a variable: the field stands");
  eq(show("fenced", own), "ERR not defined", "a line in a fence defines nothing");
  // a value that is one {=...} marker whole is an expression (how a line is most often written)
  var cap = "price:: 12.5\nqty:: 4\ntotal:: {=round(price * qty * (1 + 0.19), 2)}\nstatus:: {=total < 50 ? \"fine\" : \"over budget\"}";
  var capE = ent(cap);
  eq(show("total", capE), "59.5", "total:: {=...} is worked out, and read by name");
  eq(show("status", capE), "over budget", "status reads total as a number: a ? b : c");
  var phone = ent("price:: 12.5\nqty:: 4\ntotal:: {=round(price * qty * (1 + 0.19), 2)}\nstatus:: {=total < 50 ? “fine” : “over budget”}");
  eq(show("status", phone), "over budget", "the phone's curly quotes");
  eq(show("status", ent("total:: 22\nstatus:: {=total < 50 ? \"fine\" : \"over budget\"}")), "fine", "and the other branch");
  eq(show("q", ent('q:: {=yes ? "}" : "x"}')), "}", "a brace in quotes does not end the whole-marker value");
  eq(show("w", ent("w:: about {=1+1} kg")), "about {=1+1} kg", "a marker with words around it stays text");
  eq(show("w", ent("w:: {=1} and {=2}")), "{=1} and {=2}", "two markers are text too");
  eq(show("w", ent("w::   {=2 * 3}   ")), "6", "spaces around the marker are nothing");
  var drawIn = function (src, e) {
    var was = VAR_ON; VAR_ON = { e: e, S: null };
    try { return mdRenderBody(src); } finally { VAR_ON = was; }
  };
  var capHtml = drawIn(cap, capE);
  eq((capHtml.match(/<button/g) || []).length, 2, "the four lines draw two values, each once");
  has(capHtml, ">59.5</button>", "total's value");
  has(capHtml, ">over budget</button>", "status's value");
  ok(capHtml.indexOf("{=") < 0, "no marker's source drawn on its line");
  // the marker form with spaces inside the braces, if() spelled out
  var c883 = "price:: 12.5\nqty:: 4\ntotal:: {=round(price * qty * (1 + 0.19), 2)}\nstatus:: {= if(total < 50, \"fine\", \"over budget\") }";
  var e883 = ent(c883);
  eq(show("total", e883), "59.5", "spaced: total");
  eq(show("status", e883), "over budget", "spaced: status, if() with spaces inside the braces");
  var h883 = drawIn(c883 + "\n\nStatus {=status}.", e883);
  has(h883, ">over budget</button>", "spaced: drawn");
  ok(h883.indexOf("not a number") < 0, "spaced: no error drawn");
  var abcd = "a:: 1\nb:: 2\nc:: {=a+b}\nd:: {=c+1}\n\nd is {=d}.";
  var eAbcd = ent(abcd);
  eq(show("d", eAbcd), "4", "a chain of marker lines: d reads c reads a and b");
  var hAbcd = drawIn(abcd, eAbcd);
  has(hAbcd, "<b>d</b> <button", "d's line draws its value");
  eq((hAbcd.match(/>4<\/button>/g) || []).length, 2, "d is 4 on its own line and through {=d}");
  has(hAbcd, ">3</button>", "c is 3");
  ok(hAbcd.indexOf("verr") < 0, "no error in the chain");
  var aboutHtml = drawIn("w:: about {=1+1} kg", ent("w:: about {=1+1} kg"));
  eq((aboutHtml.match(/<button/g) || []).length, 1, "a marker with words: the marker's value only");
  has(aboutHtml, "about <button", "in its words");
  // cycles and depth: said, never spun
  eq(show("a", ent("a:: = b + 1\nb:: = a * 2")), "ERR a cycle: a → b → a", "a cycle, named by its chain");
  eq(show("c", ent("c:: = c")), "ERR a cycle: c → c", "a line reading itself");
  var chain = [];
  for (var i = 0; i < 40; i++) chain.push("v" + i + ":: = v" + (i + 1));
  chain.push("v40:: 1");
  eq(show("v0", ent(chain.join("\n"))), "ERR too deep", "forty names deep is too deep");
  eq(show("v30", ent(chain.join("\n"))), "1", "ten is not");
  eq(show("x", ent("x:: = 1 / 0")), "ERR division by zero", "a line's error is the value's");
  // a marker's source is taken whole, quotes and all
  eq(varUndefName("zzfoo"), "zzfoo", "an undefined lone name can be defined");
  eq(varUndefName("zzfoo + 1"), "", "an expression cannot");
  eq(varSaidName("the unit price"), "unit_price", "a said name: words joined by _");

  // the marker in mdRender, for an entry drawn for reading (VAR_ON)
  console.log("\n-- variables: the marker in the text --");
  var draw = function (src, e) {
    var was = VAR_ON; VAR_ON = { e: e || E, S: null };
    try { return mdRenderBody(src); } finally { VAR_ON = was; }
  };
  has(draw("Ordered {=value} each."), ">12.5</button>", "a value in a sentence is a button with the value");
  has(draw("Ordered {=value} each."), 'data-src="value"', "carrying its source");
  has(draw("{=1/0}"), "{=1/0: division by zero}", "an error is drawn in place");
  has(draw("{=1/0}"), "verr", "red-edged");
  has(draw("{=zzq}"), 'data-def="zzq"', "an undefined name offers Define");
  has(draw('{="a}b"}'), ">a}b</button>", "a brace inside a quote does not end the marker");
  has(draw('{=“x}y”}'), ">x}y</button>", "nor inside curly quotes");
  var bare = draw("{date} {word} {{embed [[x]]}} ${x} {:key 1} %w% {weekday}");
  ok(bare.indexOf("button") < 0, "bare {word}, {{...}}, ${...}, {:...}, %w%: no value drawn");
  has(bare, "{date} {word} {{embed", "and their text kept");
  var lit = draw("\\{=1+1} and `{=2+2}`");
  ok(lit.indexOf("<button") < 0, "\\{= and a code span stay text");
  has(lit, "{=1+1} and <code>{=2+2}</code>", "shown as written, the backslash gone");
  ok(draw("```\n{=1+1}\n```").indexOf("<button") < 0, "a fence stays text");
  ok(mdRender("{=1+1}").indexOf("<button") < 0, "with no entry (a chat, a card) the marker is text");
  has(mdRender("{=1+1}"), "{=1+1}", "as written");
  has(draw("x:: = 2 * 3", ent("x:: = 2 * 3")), ">6</button>", "an = line shows its value after it");
  has(draw("<b>{=\"<i>\"}</b>"), "&lt;i&gt;</button>", "a value is text, never markup");
  has(draw("[[{=1}]]"), "wiki", "a marker beside a link breaks nothing");

  // slice 2's forms, on values (the queries need the journal: varsDom)
  console.log("\n-- variables: table and list --");
  [["q(month: zzz)", "ERR month: 0 for this one, -1 for the last, 1 to 12, or its name"], ["count(q(month: march)) >= 0", "yes"], ["q(1)", "ERR q takes named values, like q(kind: expense, days: 30)"], ["q(zz: 1)", "ERR q has no zz: kind, tag, days, month, since, text, done, open"],
   ["q(days: 1, days: 2)", "ERR q takes days once"], ["q(days: 0)", "ERR days: a whole number from 1"], ["q(since: 5)", "ERR since: a date, like 2026-10-01"],
   ["q(month: 13)", "ERR month: 0 for this one, -1 for the last, 1 to 12, or its name"], ["round(x: 1)", "ERR round takes no x:"],
   ['sum([1] as "A")', "ERR sum takes no heading"], ["table()", "ERR table takes rows, then its columns"], ["table(1)", "ERR not a list: give it q(...) or [ ... ]"],
   ['table(kind: x)', "ERR table takes rows first, like table(q(kind: expense), day, value)"], ["list()", "ERR list takes items, then what to show of each"],
   ['table([1], it as 5)', "ERR not understood: a heading in quotes after as"],
   ["list([1, 2, 3])", "a list of 3 items"], ["table([1, 2], it * 2)", "a table of 2 rows"], ["table([])", "a table of 0 rows"],
   ["count(list([1]).rows)", "ERR not an entry"]].forEach(function (t) { eq(show(t[0]), t[1], "{=" + t[0] + "}"); });
  var blk = function (src) { return varCompute(src, E).v; };
  eq(varBlockMd(blk('table([1, 2.5], it as "N", it * 2 as "Twice", "a|b" as "T|x")')),
     "| N | Twice | T\\|x |\n|--:|--:|---|\n| 1 | 2 | a\\|b |\n| 2.5 | 5 | a\\|b |", "a table's GFM: numbers right, a | written \\|");
  eq(varBlockMd(blk("table([3], it + 1)")).split("\n")[0], "| it + 1 |", "a column with no heading is headed by its source");
  eq(varBlockMd(blk('list(["a", "b"], upper(it))')), "- A\n- B", "a list's lines");
  var tHtml = draw('Before\n{=table([1, 2], it as "N", it * 2 as "Twice")}\nAfter');
  has(tHtml, '<div class="mdtbl varblk"', "a table alone on a line is drawn in the table box");
  has(tHtml, '<th class="alr">N</th>', "headed, numbers right-aligned");
  has(tHtml, '<td class="alr">4</td>', "each row worked out");
  has(tHtml, "<p>Before</p>", "the lines around it drawn as ever");
  ok(tHtml.indexOf("<button") < 0, "a block is no value button");
  var nasty = draw('{=list(["a|b", "{=1+1}", "[[zzpage]]", "```", "<b>x</b>", "((5))", "#zztag"])}');
  has(nasty, '<ul class="varblk"', "a list alone on a line is drawn as a list");
  ok(nasty.indexOf("<button") < 0 && nasty.indexOf('class="wiki') < 0 && nasty.indexOf("eref") < 0, "a result is never read again: no value, link or reference in it");
  has(nasty, "{=1+1}", "a {= in a result is text");
  has(nasty, "[[zzpage]]", "so is a [[link]]");
  has(nasty, "<li>```</li>", "a fence in a result opens nothing");
  has(nasty, "&lt;b&gt;x&lt;/b&gt;", "markup in a result is text");
  var nt = draw('{=table(["a|b", "{=2}"], it as "T")}');
  has(nt, "<td>a|b</td>", "a | in a cell stays in its cell");
  has(nt, "<td>{=2}</td>", "a {= in a cell is text");
  has(draw("x {=list([1, 2])} y"), ">a list of 2 items</button>", "a block in a sentence is a value: what it is");
  var many = "[" + Array(601).join("1,") + "1]";
  var capB = blk("list(" + many + ")");
  eq(capB.rows.length + "/" + capB.more, "500/101", "at most 500 rows, then how many more");
  has(draw("{=list(" + many + ")}"), "… 101 more", "said under the list");
  has(draw("{=table(" + many + ")}"), "… 101 more", "and under a table");
  has(draw("{=list([])}"), "nothing to list", "an empty list says so");

  // the {= autocomplete's trigger
  eq(JSON.stringify(varTrigger("x {=zzb", 7)), JSON.stringify({ start: 4, q: "zzb" }), "{= opens the names");
  eq(JSON.stringify(varTrigger("x {=global.zz", 13)), JSON.stringify({ start: 4, q: "global.zz" }), "with global.");
  eq(varTrigger("x {=a + b", 9), null, "an expression closes it");
  eq(varTrigger("x {zz", 5), null, "a bare { never opens it");
  console.log("   " + (TEST.asserts - a0) + " checks");
})();

/* Slice 3: a template's inputs and setters (the design's 7), parsed and
   filled on values of their own; the sheet, the reader and the Secret rule
   need the journal and run from varsDom (varsTplDom). */
(function () {
  console.log("\n-- variables: template inputs, parsed and filled --");
  var a0 = TEST.asserts;
  var J = function (x) { return JSON.stringify(x); };
  var i1 = tplInput('amount number "Amount"');
  eq(J([i1.name, i1.type, i1.label, i1.def]), J(["amount", "number", "Amount", ""]), "input:: name type \"label\"");
  eq(tplInput("amount number Amount").label, "Amount", "a one-word label without its quotes");
  eq(tplInput("amount number").label, "amount", "no label: the name is its label");
  eq(tplInput("amount number Amount paid").label, "Amount paid", "a few words without quotes");
  var i2 = tplInput("paid choice(card|cash|transfer) “Paid by” = card");
  eq(J([i2.type, i2.opts, i2.label, i2.def]), J(["choice", ["card", "cash", "transfer"], "Paid by", "card"]),
     "choice(a|b|c), a phone's curly quotes, = default");
  eq(J(tplInput('paid choice(card, cash) "Paid"').opts), J(["card", "cash"]), "choice(a, b) with commas");
  eq(tplInput('ok yes/no "Paid?"').type, "yesno", "yes/no");
  eq(tplInput('ok yes-no "Paid?"').type, "yesno", "yes-no");
  eq(tplInput('ok YES/NO Paid').type, "yesno", "any case");
  eq(tplInput('when date "When" = today').def, "today", "a date's default");
  eq(tplInput('at time "At"').type, "time", "time");
  eq(tplInput('note text "Note" = "two words"').def, "two words", "a quoted default loses its quotes");
  has(tplInput('x colour "X"').err, "not a type", "an unknown type is refused, by name");
  has(tplInput('title text "T"').err, "a field's name", "a field's name cannot be an input's");
  has(tplInput('x choice() "X"').err, "needs its choices", "an empty choice");
  has(tplInput('"Amount"').err, "name, type and label", "no name");
  has(tplInput('x number "X" 12').err, "only = and a default", "words after the label");

  var num = { type: "number" };
  eq(J(tplValue(num, "12.5")), J({ v: 12.5 }), "a number");
  eq(J(tplValue(num, "12,5")), J({ v: 12.5 }), "a comma for the decimal point");
  eq(J(tplValue(num, " -3 ")), J({ v: -3 }), "spaces and a sign");
  eq(tplValue(num, "twelve").err, "a number, like 12.5", "a word is the shape wanted");
  eq(tplValue(num, "").err, "a number, like 12.5", "and so is nothing");
  eq(tplValue(num, "1,234.5").err, "a number, like 12.5", "a thousands comma is not guessed at");
  var dt = { type: "date" };
  eq(varShow(tplValue(dt, "2026-03-14").v), "2026-03-14", "a date");
  eq(tplValue(dt, "2026-02-30").err, "a date, like 2026-03-14", "a day no month has");
  eq(varShow(tplValue(dt, "tomorrow").v), isoDay(new Date(Date.now() + 86400000)), "the date grammar's words");
  eq(tplValue(dt, "").v, null, "an empty date is nothing");
  var tm = { type: "time" };
  eq(tplValue(tm, "9:30").v, "09:30", "a time");
  eq(tplValue(tm, "25:00").err, "a time, like 09:30", "an hour no day has");
  var ch = { type: "choice", opts: ["card", "cash"] };
  eq(tplValue(ch, "CASH").v, "cash", "a choice, case-blind");
  eq(tplValue(ch, "coins").err, "one of card, cash", "anything else names the choices");
  var yn = { type: "yesno" };
  eq(J([tplValue(yn, "yes").v, tplValue(yn, "no").v, tplValue(yn, "").v]), J([true, false, false]), "yes and no");
  eq(tplValue(yn, "maybe").err, "yes or no", "and nothing between");
  eq(tplDefault({ type: "date", def: "today" }), isoDay(new Date()), "a date default in the picker's shape");
  eq(tplDefault({ type: "choice", opts: ["a", "b"], def: "" }), "a", "a choice starts on its first");

  var src = "kind:: zzexpense\ninput:: amount number \"Amount\"\ninput:: paid choice(card|cash) \"Paid by\" = card\n" +
    "title:: Expense {=amount}\ntags:: office, {=paid}\nvalue:: {=amount}\ndone:: yes\ndue:: 2026-12-01\n" +
    "zzbudget:: 100\n\n{date}, {=paid}. {=if(amount < zzbudget, \"Within budget\", \"over\")}\n" +
    "Live: \\{=days(today, 2027-01-01)} days. `{=amount}` stays. {=zznothing} kept.\n" +
    "due:: in the text is text\n```\n{=amount}\n```\n";
  var P = tplParse(src);
  eq(P.kind, "zzexpense", "the header's kind");
  eq(J(P.inputs.map(function (x) { return x.name; })), J(["amount", "paid"]), "its inputs, in order");
  eq(J(Object.keys(P.set).sort()), J(["done", "due", "tags", "title", "value"]), "its setters");
  eq(P.errs.length, 0, "and nothing it cannot read");
  eq(P.body.split("\n")[0], "zzbudget:: 100", "another key:: line stays, the blank under the header goes");
  ok(P.body.indexOf("input::") < 0 && P.body.indexOf("title::") < 0, "the setters' and inputs' lines are not copied");
  has(P.body, "due:: in the text is text", "a key:: line after the text is text, not a setter");
  var bad = tplParse("input:: x colour \"X\"\ninput:: y number\ninput:: y text\n\nbody");
  eq(bad.errs.length, 2, "a bad type and an input asked twice are said");
  has(bad.errs[0], "line 1", "by line");

  var tp = { id: 990900, kind: "template", title: "Expense", content: src };
  var D = tplDraft(tp, P, new Map([["amount", 12.5], ["paid", "cash"]]));
  eq(D.e.title, "Expense 12.5", "title:: with an input");
  eq(J(D.e.tags), J(["office", "cash"]), "tags:: with an input");
  eq(D.e.value_float, 12.5, "value:: sets the value");
  eq(D.e.done_bool, 1, "done:: yes");
  eq(D.e.start_date, fmtUtc(new Date(2026, 11, 1)), "due:: a local day, stored as UTC");
  eq(D.e.kind, "zzexpense", "the kind");
  var body = D.e.content;
  has(body, isoDay(new Date()) + ", cash. Within budget", "the {date} family, an input and an if() worked out");
  has(body, "zzbudget:: 100", "the template's own variable, read and kept");
  has(body, "Live: {=days(today, 2027-01-01)} days.", "\\{= un-escaped once: it lands live");
  has(body, "`{=amount}` stays", "a code span is left as written");
  has(body, "```\n{=amount}\n```", "and a fence");
  has(body, "{=zznothing} kept", "a marker that cannot be worked out is left, live");
  eq(D.bad.length, 1, "and said");
  has(D.bad[0], "zznothing: not defined", "by its source and reason");
  var D2 = tplDraft(tp, P, new Map([["amount", 250], ["paid", "card"]]));
  has(D2.e.content, "card. over", "another fill, other values");
  var D3 = tplDraft({ id: 1, title: "Plain {date}" }, tplParse("no header\n{=1+2}"), new Map());
  eq(D3.e.title, "Plain " + isoDay(new Date()), "no title:: is the template's title, filled");
  eq(D3.e.content, "no header\n3", "a body with no header is copied, its markers worked out");
  var D4 = tplDraft(tp, tplParse("input:: x text\nvalue:: {=x}\ndue:: {=x}\n\nb"), new Map([["x", "soon-ish"]]));
  eq(D4.bad.length, 2, "a value:: or due:: that is no number or date is said");
  eq(D4.e.start_date, "", "and sets nothing");
  var D5 = tplDraft(tp, tplParse("input:: x text\ntitle:: {=x}\n\n{=x}"), new Map([["x", "{=1+1} <b>"]]));
  eq(D5.e.content, "\\{=1+1} <b>", "a value is never read again: an input holding a marker lands escaped");
  eq(D5.e.title, "{=1+1} <b>", "a title is text, never read for markers: kept as typed");
  var D6 = tplDraft(tp, tplParse("input:: x text\n\na {=x} b {=x} c"), new Map([["x", "p{=q}r{=s}"]]));
  eq(D6.e.content, "a p\\{=q}r\\{=s} b p\\{=q}r\\{=s} c", "every {= in every result");
  ok(!varScopes.has(0), "the draft's scope is let go");

  // "= now" and a time alone in start:: (the captain's of 2026-11-10, in a
  // made-up kind's shape), at a fixed clock: 21:30:42 local, a day's evening
  var RealDate = Date, FIXED = new RealDate(2026, 4, 12, 21, 30, 42).getTime();
  var Fake = function () {
    var a = Array.prototype.slice.call(arguments);
    return a.length ? new (Function.prototype.bind.apply(RealDate, [null].concat(a)))() : new RealDate(FIXED);
  };
  Fake.prototype = RealDate.prototype;
  Fake.now = function () { return FIXED; };
  Fake.UTC = RealDate.UTC;
  Fake.parse = RealDate.parse;
  globalThis.Date = Fake;
  try {
    var shift = "title:: shift {=date}\nkind:: zzshift\ninput:: when time \"When\" = now\nstart:: {=when}\n\n";
    var SP = tplParse(shift);
    eq(SP.errs.length, 0, "the shift template reads");
    var when = SP.inputs[0];
    eq(tplDefault(when), "21:30", "a time's \"= now\" is the clock, to the minute");
    eq(tplDefault({ type: "time", def: "NOW" }), "21:30", "in any case");
    eq(tplDefault({ type: "time", def: "9:05" }), "09:05", "a plain H:MM is itself");
    eq(tplDefault({ type: "time", def: "teatime" }), "teatime", "anything else as written");
    eq(tplDefault({ type: "date", def: "now" }), "2026-05-12", "a date's \"= now\" is today");
    var stp = { id: 990901, kind: "template", title: "shift", content: shift };
    var S1 = tplDraft(stp, SP, new Map([["when", tplValue(when, tplDefault(when)).v]]));
    eq(S1.bad.length, 0, "nothing left as written");
    eq(S1.e.start_date, fmtUtc(new RealDate(2026, 4, 12, 21, 30)), "start:: the time now is today's, never tomorrow's");
    var S2 = tplDraft(stp, SP, new Map([["when", "07:00"]]));
    eq(S2.e.start_date, fmtUtc(new RealDate(2026, 4, 12, 7, 0)), "a time before the clock is today's too");
    var S3 = tplDraft(stp, tplParse("due:: tomorrow at 9\n\nb"), new Map());
    eq(S3.e.start_date, fmtUtc(new RealDate(2026, 4, 13, 9, 0)), "due:: tomorrow at 9 still the grammar's");
    var S4 = tplDraft(stp, tplParse("end:: 2026-06-01 8:15\n\nb"), new Map());
    eq(S4.e.end_date, fmtUtc(new RealDate(2026, 5, 1, 8, 15)), "a date and time as before");
    // a kind worked out from an input (the captain's of 2026-11-10, in
    // made-up kinds): one template, the choice deciding the kind
    var wk = "input:: k choice(walk|ana_walk|bo_walk) \"Kind\" = walk\ninput:: which choice(start|end) \"Start or end\" = start\n" +
      "input:: when time \"When\" = now\nkind:: {=k}\n" +
      "start:: {=if(which == \"start\", when)}\nend:: {=if(which == \"end\", when)}\n{=which} {=when}\n";
    var WP = tplParse(wk), wtp = { id: 990902, kind: "template", title: "walk", content: wk };
    eq(WP.errs.length, 0, "the walk template reads");
    eq(WP.kind, "", "a kind:: with a marker is no fixed kind before the fill");
    eq(tplKindOf(wtp), "", "tplKindOf: no fixed kind, never the marker's text");
    eq(tplKindOf({ content: "kind:: run_log\n\nx" }), "run_log", "a plain kind:: still its word");
    eq(J([tplDefault(WP.inputs[0]), tplDefault(WP.inputs[1]), tplDefault(WP.inputs[2])]), J(["walk", "start", "21:30"]), "its defaults");
    var W = function (k, which, when) { return tplDraft(wtp, WP, new Map([["k", k], ["which", which], ["when", when]])); };
    var W1 = W("walk", "start", "21:30"), W2 = W("ana_walk", "end", "07:00"), W3 = W("bo_walk", "start", "06:15");
    var Wd = tplDraft(wtp, tplParse("kind:: {=if(who == \"me\", \"walk\", who + \"_walk\")}\ninput:: who text\n\nx"), new Map([["who", "ana"]]));
    eq(Wd.e.kind, "ana_walk", "a kind worked out by if() too");
    eq(J([W1.e.kind, W2.e.kind, W3.e.kind]), J(["walk", "ana_walk", "bo_walk"]), "each choice its kind");
    eq(J([W1.e.start_date, W1.e.end_date]), J([fmtUtc(new RealDate(2026, 4, 12, 21, 30)), ""]), "start: the start today at the time, no end");
    eq(J([W2.e.start_date, W2.e.end_date]), J(["", fmtUtc(new RealDate(2026, 4, 12, 7, 0))]), "end: the end today at the time, no start");
    eq(J([W1.bad, W2.bad]), J([[], []]), "an if() that gives nothing sets nothing, and says nothing");
    eq(W2.e.content.trim(), "end 07:00", "the body filled");
    var none = tplDraft(wtp, tplParse("\n\nx"), new Map()).e.kind;
    var B1 = tplDraft(wtp, tplParse("kind:: {=who + \" walk\"}\ninput:: who text\n\nx"), new Map([["who", "ana"]]));
    eq(B1.e.kind, none, "a kind with a space falls back to the kind with none given");
    has(B1.bad[0] || "", "kind:: “ana walk” is not a kind", "and is said");
    var B2 = tplDraft(wtp, tplParse("kind:: {=zznothing}\n\nx"), new Map());
    eq(B2.e.kind, none, "a marker that fails falls back too");
    ok(B2.bad.some(function (x) { return x.indexOf("is not a kind") >= 0; }), "and is said");
    var B3 = tplDraft(wtp, tplParse("kind:: {=if(1 == 2, \"walk\")}\n\nx"), new Map());
    eq(J([B3.e.kind, B3.bad.length]), J([none, 1]), "an empty kind falls back, said");
    eq(tplDraft(wtp, tplParse("kind:: run_log extra\n\nx"), new Map()).e.kind, "run_log", "a plain kind:: exactly as before");
  } finally { globalThis.Date = RealDate; }
  console.log("   " + (TEST.asserts - a0) + " checks");
})();

/* The half that needs the journal: run from tests.js's phase F, before its
   totals. */
globalThis.varsDom = async function () {
  console.log("\n-- variables: globals, the reader, the popover, Define, the voice --");
  var a0 = TEST.asserts;
  closeOv();
  var vk = kindOf("vars");
  eq(vk, "vars", "the vars role's default");
  var A = await plant({ kind: vk, title: "Vars", content: "zzclient:: Acme Ltd\nzzgoal:: 76\nzztotal:: = zzgoal / 2" });
  var B = await plant({ kind: "personal_log", title: "zz deadline", content:
    "global.zzgoal:: 80\nglobal.zzdeadline:: 2027-04-12\nzzclient:: here instead\n\n{=zzclient} at 3. Goal {=zzgoal}, {=global.zzclient}. " +
    "{=days(2027-04-01, zzdeadline)} days. {=zznothing}." });
  var C = await plant({ kind: "personal_log", title: "zz reader", content: "{=zzclient}, {=zztotal}, {=zzdeadline}, {=zzsecret}, {=#" + B.id + ".zzdeadline}" });
  ok(A.id < B.id && B.id < C.id, "planted in order");
  var G = varGlobals();
  ok(G.plain.get("zzclient") && G.plain.get("zzclient").e === A, "a bare line in a vars entry is a global");
  ok(G.plain.get("zzdeadline") && G.plain.get("zzdeadline").e === B, "a global. line in a plain entry is a global");
  ok(G.plain.get("zzgoal").e === A, "two definitions: the lowest id wins");
  ok(G.losePlain.get(B.id + ":0") && G.losePlain.get(B.id + ":0").e === A, "and the loser knows who beat it");
  ok(!G.plain.has("zzclient") || G.plain.get("zzclient").e === A, "an entry's own bare line is not a global");
  eq(show2("zzclient", C), "Acme Ltd", "read from another entry");
  eq(show2("zztotal", C), "38", "a global's = line worked out in its own entry");
  eq(show2("zzclient", B), "here instead", "an entry's own line shadows the global");
  eq(show2("global.zzclient", B), "Acme Ltd", "global. reads past it");
  eq(show2("#" + B.id + ".zzdeadline", C), "2027-04-12", "another entry's line by id");
  eq(show2("#" + A.id + ".zzgoal + 1", C), "77", "a vars entry's line by id");
  eq(show2("[[zz deadline]].zzdeadline", C), "2027-04-12", "and by its title");

  // the reader
  select(C.id); setRead(true); await settle(3);
  var rd = $("#rd_content");
  var vb = rd.querySelectorAll("button.var");
  eq(vb.length, 5, "the reader draws every marker");
  eq(vb[0].textContent, "Acme Ltd", "a global's value in the text");
  eq(vb[3].dataset.err, "not defined", "an undefined one is an error in place");
  select(B.id); setRead(true); await settle(3);
  has($("#rd_content").innerHTML, "varlose", "the losing line is marked in its own reader");
  has($("#rd_content").querySelector(".varlose").innerHTML, "#" + A.id, "with a link to the winner");
  has($("#rd_content").textContent, "11 days", "days from a date to a global's date");

  // the popover: a tap, its words, Open, Escape
  select(C.id); setRead(true); await settle(3);
  var b0 = $("#rd_content").querySelector("button.var");
  click(b0); await settle(2);
  var pop = $("#varpop");
  ok(pop && !pop.hidden, "a tap on a value opens its box");
  has(pop.textContent, "Acme Ltd", "the value");
  has(pop.textContent, "{=zzclient}", "its source");
  has(pop.textContent, "global, in #" + A.id + " Vars, line 1", "and where it came from");
  ok(pop.querySelector('[data-vp="open"]') && pop.querySelector('[data-vp="edit"]'), "Open and Edit");
  ok(st.sel === C, "the tap opened nothing else (the reader's tap-to-edit stays out)");
  eq(b0.getAttribute("aria-expanded"), "true", "the value says its box is open");
  dispatch(b0, "keydown", { key: "Escape" });
  ok(pop.hidden, "Escape closes it");
  // hover: nothing at once, the box after the delay
  dispatch(b0, "mouseover", {});
  ok(pop.hidden, "a mouse passing over says nothing yet");
  await settle(3);
  ok(!pop.hidden, "a hover held opens it");
  dispatch(b0, "mouseout", { relatedTarget: document.body });
  await settle(3);
  ok(pop.hidden, "and leaving lets it go");
  click(b0); await settle(1);
  click(pop.querySelector('[data-vp="open"]')); await settle(3);
  ok(st.sel === A, "Open goes to the entry that defines it");
  // Define, from an undefined value
  select(C.id); setRead(true); await settle(3);
  var und = $("#rd_content").querySelectorAll("button.var")[3];
  click(und); await settle(1);
  var defb = $("#varpop").querySelector('[data-vp="define"]');
  ok(defb, "an undefined value's box offers Define");
  click(defb); await settle(2);
  eq($("#vdKey") && $("#vdKey").value, "zzsecret", "Define opens with the name");
  $("#vdVal").value = "";
  click($("#vdOk")); await settle(1);
  has($("#vdMsg").textContent, "a value on one line", "an empty value is refused in the sheet");
  $("#vdVal").value = "told";
  click($("#vdOk")); await settle(5);
  has($("#content").value, "global.zzsecret:: told", "a global defined into the entry open");
  await settle(10);
  has((st.byId.get(C.id).content || ""), "global.zzsecret:: told", "and saved as any edit");
  closeOv();

  // the Secret rule: a Secret entry's global is not a plain entry's
  var S1 = await plant({ kind: "personal_log", title: "zz secret", content: "global.zzhush:: the quiet word" });
  var S2 = await plant({ kind: "personal_log", title: "zz secret 2", content: "{=zzhush}" });
  var keyWas = cls.key;
  S1.classification = CLS_SECRET; S1.sealed = "zztest1"; cls.plain.set("zztest1", { content: S1.content });
  S2.classification = CLS_SECRET; S2.sealed = "zztest2"; cls.plain.set("zztest2", { content: S2.content });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    eq(show2("zzhush", S2), "the quiet word", "a Secret entry reads a Secret global");
    eq(show2("zzhush", C), "ERR not defined", "a plain one cannot, nor learn it is there");
    eq(show2("#" + S1.id + ".zzhush", C), "ERR not defined", "nor read it by id");
    var plainHtml = (function () { var was = VAR_ON; VAR_ON = { e: C, S: null };
      try { return mdRenderBody("{=zzhush} {=#" + S1.id + ".zzhush}"); } finally { VAR_ON = was; } })();
    ok(plainHtml.indexOf("quiet") < 0, "no word of it in a plain entry's drawing");
    ok(!varGlobals().plain.has("zzhush") && varGlobals().all.has("zzhush"), "kept apart in the index");
  } finally {
    cls.key = keyWas; cls.plain.delete("zztest1"); cls.plain.delete("zztest2");
    S1.classification = 0; S2.classification = 0; delete S1.sealed; delete S2.sealed;
    st.bodyGen++;
  }

  // slice 2: queries over the journal's rows, the blocks in the reader
  console.log("\n-- variables: q, latest, table, list --");
  var ago = function (d) { return fmtUtc(new Date(Date.now() - d * 86400000)); };
  var X1 = await plant({ kind: "zzexp", title: "Paper | pens", value_float: 12.5, tags: ["office"], content: "bought" });
  var X2 = await plant({ kind: "zzexp", title: "{=1+1} [[zzpage]] ```", value_float: 7.5, done_bool: 1, content: "#office too" });
  var X3 = await plant({ kind: "zzexp", title: "zz old one", value_float: 100, content: "old", created_at_utc: ago(40) });
  var X4 = await plant({ kind: "zzexp", title: "zz deleted", value_float: 50, content: "gone" });
  var X5 = await plant({ kind: "zzexp", title: "zzsentinel row", value_float: 1000, content: "zzsentinel words" });
  var M1 = await plant({ kind: "crew_msg", title: "zz machinery", content: "zzmach" });
  var P1 = await plant({ kind: "personal_log", title: "zz plain", content: "zzmach" });
  var R = await plant({ kind: "personal_log", title: "zz expenses", content:
    "zzqtotal:: {=sum(q(kind: zzexp, month: 0).value)}\n\n## This month\n" +
    "{=table(q(kind: zzexp), title as \"Item\", value as \"Amount\")}\n{=list(q(kind: zzexp, done: yes), title)}\nTotal {=zzqtotal}." });
  X4.deleted = 1; st.bodyGen++;
  var n = function (src, e) { return show2(src, e || R); };
  eq(n("count(q(kind: zzexp))"), "4", "q(kind: x): its live rows, the deleted one left out");
  eq(n('count(q(kind: "zzexp"))'), "4", "the kind in quotes");
  eq(n("count(q(kind: “zzexp”))"), "4", "in a phone's curly quotes");
  eq(n("count(q(kind: ZZEXP))"), "4", "case-blind");
  eq(n("sum(q(kind: zzexp, month: 0).value)"), "1020", "q(...).value is the list of values: sum");
  eq(n("count(q(kind: zzexp, days: 30))"), "3", "days: 30");
  eq(n("count(q(kind: zzexp, since: today - 5d))"), "3", "since: a date");
  eq(n("count(q(kind: zzexp, month: -1))") === "1" || n("count(q(kind: zzexp, month: -2))") === "1" ? "1" : "0", "1", "month: -1 or -2 holds the one forty days old");
  eq(n("count(q(kind: zzexp, tag: office))"), "2", "tag: a tag of the row or a #tag in its text");
  eq(n("count(q(kind: zzexp, tag: #office))"), "2", "tag: with its #");
  eq(n('count(q(kind: zzexp, tag: "#office"))'), "2", "and in quotes");
  eq(n("count(q(kind: zzexp, done: yes))"), "1", "done: yes");
  eq(n("count(q(kind: zzexp, done: no))"), "3", "done: no");
  eq(n('count(q(kind: zzexp, text: "PENS"))'), "1", "text: in the title or the body, case-blind");
  eq(n("max(q(kind: zzexp).value)"), "1000", "max over a query");
  eq(n("latest(zzexp).title"), "zzsentinel row", "latest(kind): the newest");
  eq(n('latest("zzexp").value'), "1000", "latest with the kind in quotes");
  eq(n("latest(kind: zzexp, done: yes).value"), "7.5", "latest with a query's values");
  eq(n("latest(zznokind)"), "", "latest of nothing is nothing");
  eq(n("first(q(kind: zzexp)).id"), String(X5.id), "newest first");
  eq(n("last(q(kind: zzexp)).id"), String(X3.id), "the oldest last");
  eq(n('count(q(text: "zzmach"))'), "1", "the ship's machinery left out unless its kind is named");
  eq(n('count(q(kind: crew_msg, text: "zzmach"))'), "1", "named, it is read");
  eq(n("zzqtotal"), "1020", "a query's value read by another name");
  ok(/^query: 4 entries of zzexp/.test(varCompute("sum(q(kind: zzexp).value)", R).from.what), "the popover says where a query's value came from");
  // both kinds mappings: a role's name finds the journal's kind for it
  var tk = kindOf("workout");
  var TK = await plant({ kind: tk, title: "zzrole", content: "zzrole" });
  eq(n('count(q(kind: ' + tk + ', text: "zzrole"))'), "1", "the workout role's kind by its name (" + tk + ")");
  if (tk === "workout" || !st.all.some(function (e) { return e.kind === "workout"; }))
    eq(n('count(q(kind: workout, text: "zzrole"))'), "1", "and by the role's, where the journal has no kind of that name");
  unplant(TK);
  // the reader: the table, the list, escaped cells
  select(R.id); setRead(true); await settle(3);
  var rdc = $("#rd_content");
  var tb = rdc.querySelector(".mdtbl.varblk");
  ok(tb, "the reader draws the table");
  eq(tb && tb.querySelectorAll("tbody tr").length, 4, "a row an entry");
  has(tb ? tb.textContent : "", "Paper | pens", "a | in a title stays in its cell");
  has(tb ? tb.textContent : "", "{=1+1} [[zzpage]] ```", "a {=, a [[ and a fence in a title are text");
  ok(tb && tb.querySelector('a.eref[data-id="' + X1.id + '"]'), "each row links to its entry");
  ok(tb && !tb.querySelector("button.var") && !tb.querySelector("a.wiki"), "nothing in the cells is read again");
  var ul = rdc.querySelector("ul.varblk");
  eq(ul && ul.querySelectorAll("li").length, 1, "the list: one line an entry done");
  has(rdc.textContent, "Total 1020.", "a sentence reads the query's total");
  // the cache: the same drawing twice is one working-out, a new row moves it
  var c1 = varCache.get(R.id);
  paintReadBody(); await settle(1);
  ok(c1 && varCache.get(R.id) === c1, "drawn again: the cached values");
  var X6 = await plant({ kind: "zzexp", title: "zz new", value_float: 1, content: "new" });
  paintReadBody(); await settle(1);
  has($("#rd_content").textContent, "Total 1021.", "a new row moves the journal's signature: worked out again");
  unplant(X6);
  // "what is": a query-backed value spoken
  var said = vMatch(vWords("what is zzqtotal"), 0);
  eq(said && said.cmd.say, "what is {*}", "“what is zzqtotal” is the variable's order");
  eq(varCompute("zzqtotal", R).show, "1020", "and its value is the query's");

  // the Secret rule: a plain entry's query never sees a Secret row
  var keyQ = cls.key;
  X5.classification = CLS_SECRET; X5.sealed = "zzq5"; cls.plain.set("zzq5", { content: X5.content });
  var SR = await plant({ kind: "personal_log", title: "zz secret reader", content: "{=count(q(kind: zzexp))}" });
  SR.classification = CLS_SECRET; SR.sealed = "zzqsr"; cls.plain.set("zzqsr", { content: SR.content });
  cls.key = keyQ || {};
  st.bodyGen++;
  try {
    eq(n("count(q(kind: zzexp))"), "3", "a plain entry's count leaves a Secret row out, unlocked");
    eq(n("sum(q(kind: zzexp).value)"), "120", "and so does its sum");
    ok(n("join(q(kind: zzexp).title)").indexOf("zzsentinel") < 0, "no field of it");
    eq(n("latest(zzexp).id"), String(X2.id), "latest passes it over");
    eq(n('count(q(text: "zzsentinel"))'), "0", "a text search finds nothing of it");
    eq(n("count(q(kind: zzexp))", SR), "4", "a Secret entry reads it, unlocked");
    select(R.id); setRead(true); await settle(3);
    ok($("#rd_content").innerHTML.indexOf("zzsentinel") < 0, "no word of it in the plain reader's table");
    has($("#rd_content").textContent, "Total 20.", "nor in its total");
    cls.plain.delete("zzq5"); st.bodyGen++;
    ok(clsLocked(X5), "locked again");
    eq(n("count(q(kind: zzexp))", SR), "3", "locked, not even a Secret entry reads it");
    eq(n("count(q(kind: zzexp))"), "3", "and the plain count is the same, locked or not");
  } finally {
    cls.key = keyQ; cls.plain.delete("zzq5"); cls.plain.delete("zzqsr");
    X5.classification = 0; SR.classification = 0; delete X5.sealed; delete SR.sealed;
    st.bodyGen++;
  }
  closeEditor(); setClean();
  [SR, R, P1, M1, X5, X4, X3, X2, X1].forEach(unplant);
  await settle(3);

  // the voice: each order, and the what-is orders it must not take
  [["what is zzclient", "what is {*}"], ["what is the time", "what time is it"], ["define zzx as 5", "define {*} as {*}"],
   ["define zzx here as 5", "define {*} here as {*}"], ["set the global zzgoal to 75", "set the global {*} to {*}"],
   ["show the variables", "show the variables"], ["define a variable", "define a variable"]].forEach(function (x) {
    var m = vMatch(vWords(x[0]), 0);
    eq(m && m.cmd.say, x[1], "“" + x[0] + "”");
  });
  var ov = vMatch(vWords("what is overdue"), 0);
  ok(ov && ov.cmd.say !== "what is {*}", "“what is overdue” stays the alert's (" + (ov && ov.cmd.say) + ")");
  var nn = vMatch(vWords("what is zznever"), 0);
  ok(!nn || nn.cmd.say !== "what is {*}", "a name nothing defines is not a variable's order");
  // a global by voice with no entry open: the Vars entry, a guarded PATCH
  closeEditor(); setClean(); await settle(3);
  var vars0 = varVarsEntry();
  ok(vars0, "the Vars entry found");
  await varWrite("zz spoken", "said aloud", "global");
  await settle(5);
  has(st.byId.get(vars0.id).content, "zz_spoken:: said aloud", "“define … as …” with nothing open writes the Vars entry");
  await varWrite("zzgoal", "75", "set");
  await settle(5);
  var aNow = st.byId.get(A.id).content;
  has(aNow, "zzgoal:: 75", "“set the global” rewrites its line");
  ok(aNow.indexOf("zzgoal:: 76") < 0, "in place");
  // the autocomplete lists them
  select(C.id); setRead(false); await settle(3);
  var nm = function (q) { return varRank(q).map(function (r) { return r.name; }); };
  ok(nm("zzc").indexOf("zzclient") >= 0 && nm("zzt").indexOf("zztotal") >= 0, "{= offers the globals");
  // the ⋯ sheet has Define…
  openEdMore(); await settle(2);
  ok([].some.call($("#dlg").querySelectorAll(".shtile"), function (t) { return /Define/.test(t.textContent); }), "the ⋯ sheet has Define…");
  closeOv(); setClean();
  [S2, S1, C, B, A].forEach(unplant);
  await settle(3);
  await varsTplDom();
  console.log("   " + (TEST.asserts - a0) + " checks");

  function show2(src, e) { var r = varCompute(src, e); return r.err ? "ERR " + r.err : r.show; }
};

/* Slice 3 with the journal: the sheet, the draft in the editor, the
   template's own reader, the Secret rule at fill, the voice. */
async function varsTplDom() {
  console.log("\n-- variables: a template's inputs, the sheet --");
  closeOv(); closeEditor(); setClean();
  var tk = kindOf("template");
  var T1 = await plant({ kind: tk, title: "zz expense", content:
    "kind:: zzexpense\ninput:: amount number \"Amount\"\ninput:: paid choice(card|cash) “Paid by” = card\n" +
    "input:: when date \"When\" = today\ntitle:: Expense {=amount}\ntags:: office, {=paid}\nvalue:: {=amount}\n\n" +
    "{=paid} on {=when}. {cursor}\n" });
  var T0 = await plant({ kind: tk, title: "zz plain one", content: "kind:: zzexpense\n\n{=2*3} things\n" });
  // a template's own reader: its markers as written, chipped, not computed
  select(T1.id); setRead(true); await settle(3);
  var rd = $("#rd_content");
  eq(rd.querySelectorAll("button.var").length, 0, "a template's reader computes nothing");
  var chips = rd.querySelectorAll("code.vraw");
  eq(chips.length, 5, "every marker chipped");
  eq(chips[0].textContent, "{=amount}", "as written");
  closeEditor(); setClean(); await settle(2);

  // with none: it fills at once, as before
  useTemplate(T0); await settle(3);
  ok(st.isNew, "a template with no inputs fills at once");
  eq($("#content").value, "6 things\n", "its markers worked out");
  setClean(); closeEditor(); await settle(2);

  // with inputs: the sheet, one field per input, in order
  useTemplate(T1); await settle(3);
  ok(!st.isNew, "a template with inputs makes nothing yet");
  ok($("#ov").classList.contains("on") && $("#dlg").classList.contains("tplin"), "it opens the sheet");
  eq($("#dlgh").textContent, "zz expense", "named by the template");
  var f0 = $("#tplIn0"), f1 = $("#tplIn1"), f2 = $("#tplIn2");
  ok(f0 && f1 && f2 && !$("#tplIn3"), "one field per input");
  eq(f0.getAttribute("inputmode"), "decimal", "a number's field raises the number keyboard");
  eq(f0.getAttribute("type"), "text", "as a text field (type=number refuses 12,5)");
  eq(f1.getAttribute("type"), "hidden", "a choice of a few is a row of buttons, its value a hidden field");
  eq(f1.value, "card", "on its default");
  var seg1 = $("#dlg").querySelector('.tplseg[data-for="tplIn1"]');
  ok(seg1 && seg1.getAttribute("role") === "radiogroup", "the row a radio group");
  eq(seg1 ? seg1.querySelector("button.on").textContent : "", "card", "the default lit");
  eq(f2.getAttribute("type"), "date", "a date is the date picker");
  eq(f2.value, isoDay(new Date()), "today, as its default said");
  eq($("#dlg").querySelector('label[for="tplIn0"]').textContent, "Amount", "each labelled");
  eq(document.activeElement, f0, "the first field focused");
  // a wrong input: red-edged, the shape wanted, Fill held
  f0.value = "a lot";
  click($("#tplOk")); await settle(2);
  ok(f0.classList.contains("bad") && f0.getAttribute("aria-invalid") === "true", "a wrong input is red-edged");
  eq($("#tplIn0w").textContent, "a number, like 12.5", "with the shape wanted");
  ok(!$("#tplIn0w").hidden, "shown under it");
  ok(!st.isNew && $("#ov").classList.contains("on"), "and Fill holds");
  // Escape leaves with nothing made
  key("Escape"); await settle(3);
  ok(!$("#ov").classList.contains("on"), "Escape closes the sheet");
  ok(!st.isNew, "with nothing made");
  // Fill
  useTemplate(T1); await settle(3);
  $("#tplIn0").value = "12,5";
  $("#tplIn1").value = "cash";
  click($("#tplOk"));
  ok(st.isNew, "Fill opens the draft in the same tap");
  await settle(3);
  ok(!$("#ov").classList.contains("on"), "the sheet gone");
  eq($("#e_kind").value, "zzexpense, office, cash", "kind:: and tags:: set the kind field");
  eq($("#e_head").value, "Expense 12.5", "title:: with the input");
  eq(Number($("#e_value_float").value), 12.5, "value:: with the input");
  eq($("#content").value, "cash on " + isoDay(new Date()) + ". \n", "the body filled, {cursor} out");
  ok(document.body.classList.contains("dirty"), "not saved: a draft until a tap");
  has($("#toast").textContent, "not saved yet", "and says so");
  setClean(); closeEditor(); await settle(2);

  // the voice: by name, and the picker's order kept
  var vm = vMatch(vWords("new from template zz expense"), 0);
  eq(vm && vm.cmd.say, "new from template {*}", "“new from template <name>”");
  var vp = vMatch(vWords("new from template"), 0);
  eq(vp && vp.cmd.say, "from a template", "“new from template” alone is still the picker");
  ok(tplSaid("zz expense"), "said, it finds the template");
  await settle(3);
  ok($("#dlg").classList.contains("tplin") && $("#dlgh").textContent === "zz expense", "and opens its sheet");
  closeOv(); await settle(1);
  ok(!tplSaid("zz no such thing"), "a name no template has is refused");

  // Secret: a fill resolves in the NEW entry's scope - a plain one - so a
  // Secret global or a Secret row's field never lands in it, even from a
  // Secret template
  var SG = await plant({ kind: "personal_log", title: "zz tpl secret", content: "global.zztplhush:: zzsentinel tpl word" });
  var TS = await plant({ kind: tk, title: "zz secret tpl", content: "kind:: zzexpense\ntitle:: {=zztplhush}\n\n" +
    "a {=zztplhush} b {=#" + SG.id + ".zztplhush} c {=count(q(text: \"zzsentinel\"))}\n" });
  var keyWas = cls.key;
  SG.classification = CLS_SECRET; SG.sealed = "zztpl1"; cls.plain.set("zztpl1", { content: SG.content, title: SG.title });
  TS.classification = CLS_SECRET; TS.sealed = "zztpl2"; cls.plain.set("zztpl2", { content: TS.content, title: TS.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    eq(varCompute("zztplhush", TS).show, "zzsentinel tpl word", "the Secret template itself reads the Secret global");
    // a Secret template: a Secret draft, filled in a Secret scope
    var DS = tplDraft(TS, tplParse(TS.content), new Map());
    eq(DS.e.classification, CLS_SECRET, "a Secret template's draft is Secret");
    eq(DS.e.title, "zzsentinel tpl word", "its title:: reads the Secret global");
    has(DS.e.content, "a zzsentinel tpl word b zzsentinel tpl word c 1", "its body the global, the row's own and the query's Secret row");
    eq(DS.bad.length, 0, "nothing left as written");
    // the same words in a plain template: a plain draft, none of them
    var DP = tplDraft({ id: 990901, kind: tk, title: "zz plain tpl", content: TS.content, classification: 0 }, tplParse(TS.content), new Map());
    eq(DP.e.classification, 0, "a plain template's draft is plain");
    ok((DP.e.content + DP.e.title).indexOf("sentinel") < 0, "the plain draft holds no word of it");
    has(DP.e.content, "a {=zztplhush} b", "the Secret global is not defined there: left as written");
    has(DP.e.content, "c 0", "a query leaves the Secret row out");
    eq(DP.bad.length, 3, "each said (" + DP.bad.join("; ") + ")");
    ok(DP.bad.every(function (x) { return x.indexOf("sentinel") < 0 && x.indexOf("secret") < 0; }), "as not defined, never as secret");
    ok(!varScopes.has(0), "neither draft's scope kept");
  } finally {
    cls.key = keyWas; cls.plain.delete("zztpl1"); cls.plain.delete("zztpl2");
    SG.classification = 0; TS.classification = 0; delete SG.sealed; delete TS.sealed;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  await varsTplUse(T0);
  await varsTplCall();
  await varsTplBody();
  await varsTplWrite();
  await varsTplEach();
  [TS, SG, T0, T1].forEach(unplant);
  await settle(3);
}

/* template-calls.md 8.1: a template that uses another (use::), in made-up
   kinds - the chain, the merge, its faults in words, Secret over it, the
   reader's chip, the picker and the voice. */
async function varsTplUse(T0) {
  console.log("\n-- templates: a template that uses another (use::) --");
  var J = function (x) { return JSON.stringify(x); };
  var tk = kindOf("template"), made = [];
  var mk = async function (title, content, kind) { var r = await plant({ kind: kind || tk, title: title, content: content }); made.push(r); return r; };
  var names = function (P) { return P.inputs.map(function (x) { return x.name; }); };
  var WR = await mk("zz walk or run", "input:: k choice(walk|ana_walk|bo_walk) \"Kind\" = walk\n" +
    "input:: which choice(start|end) \"Start or end\" = start\ninput:: when time \"When\" = now\nkind:: {=k}\n" +
    "title:: walk {=which}\nstart:: {=if(which == \"start\", when)}\nend:: {=if(which == \"end\", when)}\nzzleg:: one\n\n{=which} {=when}\n");
  var WB = await mk("zz bo walk", "use:: [[zz walk or run]], k: bo_walk, which: start\n");
  var WA = await mk("zz ana end", "use:: [[zz walk or run]], k: ana_walk, which: end, when: 07:00\n");
  var WN = await mk("zz who walks", "use:: [[zz walk or run]], which: start\ninput:: k choice(ana_walk|bo_walk) \"Who\" = bo_walk\n");
  var WT = await mk("zz titled", "title:: mine {=which}\nzzleg:: two\nuse:: [[zz walk or run]], k: walk\n\nmy own {=when}\n");
  var at = function (h, m) { var d = new Date(); return fmtUtc(new Date(d.getFullYear(), d.getMonth(), d.getDate(), h, m)); };

  // a wrapper fixing k and which asks only when
  var C1 = tplChain(WB);
  eq(C1.errs.length, 0, "the wrapper reads (" + C1.errs.join("; ") + ")");
  eq(J(names(C1)), J(["when"]), "it asks only when");
  eq(C1.inputs[0].label, "When", "with the callee's label");
  eq(J(C1.chain.map(function (x) { return x.id; })), J([WB.id, WR.id]), "the chain: the wrapper, then the one it uses");
  var D1 = tplDraft(WB, C1, new Map([["when", "06:15"]]));
  eq(D1.e.kind, "bo_walk", "its draft's kind is the fixed one's");
  eq(J([D1.e.start_date, D1.e.end_date]), J([at(6, 15), ""]), "start_date at the time given, no end");
  eq(D1.e.title, "walk start", "no title:: of its own: the callee's title::");
  eq(D1.e.content, "zzleg:: one\n\nstart 06:15\n", "no text of its own: the callee's body, its lines kept");
  eq(D1.bad.length, 0, "nothing left as written");
  // all three fixed: no inputs, the draft filled
  var C2 = tplChain(WA);
  eq(J([C2.errs.length, C2.inputs.length]), J([0, 0]), "all three fixed: no inputs");
  var D2 = tplDraft(WA, C2, new Map());
  eq(J([D2.e.kind, D2.e.start_date, D2.e.end_date]), J(["ana_walk", "", at(7, 0)]), "the draft filled with the fixed values");
  useTemplate(WA); await settle(3);
  ok(st.isNew && !$("#ov").classList.contains("on"), "used, it opens the draft with no sheet");
  eq($("#content").value, "zzleg:: one\n\nend 07:00\n", "filled");
  ok(document.body.classList.contains("dirty"), "and not saved");
  setClean(); closeEditor(); await settle(2);
  // a same-named input:: gives a new default and narrows a choice
  var C3 = tplChain(WN);
  eq(J(names(C3)), J(["k", "when"]), "a same-named input:: in the callee's place");
  eq(J([C3.inputs[0].label, C3.inputs[0].def, C3.inputs[0].opts]), J(["Who", "bo_walk", ["ana_walk", "bo_walk"]]), "its label, its default, two choices");
  eq(tplDraft(WN, C3, new Map([["k", "ana_walk"], ["when", "08:00"]])).e.kind, "ana_walk", "and the one picked is the kind");
  // the caller's setters, lines and text win
  var D4 = tplDraft(WT, tplChain(WT), new Map([["which", "end"], ["when", "09:00"]]));
  eq(D4.e.title, "mine end", "the caller's title over the callee's");
  eq(D4.e.content, "zzleg:: two\n\nmy own 09:00\n", "its own line over the callee's of the name, its own text alone");

  // each fault in its words
  var err1 = async function (content, title) { var t = await mk(title || "zz bad " + made.length, content); return tplChain(t).errs; };
  eq(J(await err1("use:: [[zz walk or run]], which: middle\n")), J(["line 1: which: one of start, end"]), "a wrong value, by the callee's rule");
  eq(J(await err1("use:: [[zz walk or run]], which: start, whch: end\n")), J(["line 1: zz walk or run has no input whch: k, which, when"]), "an input it lacks, with the ones it has");
  eq(J(await err1("use:: [[zz walk or run]], which: start, which: end\n")), J(["line 1: which is given twice"]), "given twice");
  eq(J(await err1("use:: [[zz no such tpl]]\n")), J(["line 1: not found: [[zz no such tpl]]"]), "a missing callee");
  await mk("zz not a tpl", "plain words", "personal_log");
  eq(J(await err1("use:: [[zz not a tpl]]\n")), J(["line 1: not a template: [[zz not a tpl]]"]), "a callee that is not a template");
  eq(J(await err1("input:: zzk text\nuse:: [[zz walk or run]]\ninput:: k choice(ana_run|bo_walk)\n")),
    J(["line 3: k: zz walk or run has no choice ana_run"]), "a narrowing to a choice the callee lacks");
  eq(J(await err1("use:: [[zz walk or run]]\nuse:: [[zz bo walk]]\n")), J(["line 2: a template uses one other: [[zz walk or run]] already"]), "one use:: per template");
  await mk("zz broken tpl", "input:: x colour \"X\"\n\nx\n");
  has((await err1("use:: [[zz broken tpl]]\n"))[0] || "", "zz broken tpl, line 1: “colour” is not a type", "a callee's own header error, by its name");
  var CA = await mk("zz cyc a", "use:: [[zz cyc b]]\n");
  await mk("zz cyc b", "use:: [[zz cyc a]]\n");
  eq(J(tplChain(CA).errs), J(["a cycle: zz cyc a → zz cyc b → zz cyc a"]), "a cycle, a → b → a");
  for (var d = 9; d >= 0; d--) await mk("zz deep " + d, d === 9 ? "x\n" : "use:: [[zz deep " + (d + 1) + "]]\n");
  var deep = function (d) { return tplChain(byTitle("zz deep " + d)).errs; };
  eq(deep(1).length, 0, "8 deep reads");
  eq(J(deep(0)), J(["too deep: templates use others 8 deep at most"]), "9 deep is said");
  var BAD = await mk("zz bad callee", "use:: [[zz no such tpl]], k: walk\n");
  useTemplate(BAD); await settle(3);
  ok($("#ov").classList.contains("on") && $("#dlg").classList.contains("tplin") && $("#tplEd"), "a fault opens the header-error sheet, with Edit the template");
  has($("#dlg").textContent, "line 1: not found: [[zz no such tpl]]", "in its words");
  closeOv(); await settle(1);
  ok(!st.isNew, "with nothing made");

  // the sheet names the chain
  useTemplate(WB); await settle(3);
  ok($("#dlg").classList.contains("tplin") && $("#tplIn0") && !$("#tplIn1"), "the wrapper's sheet: one field");
  has($("#tplFrom").textContent, "zz bo walk → zz walk or run", "its subtitle names the chain");
  closeOv(); await settle(1);

  // the template's own reader: the use:: line chipped, good and red
  select(WB.id); setRead(true); await settle(3);
  var ch = $("#rd_content").querySelector(".tpluse");
  ok(ch && !ch.classList.contains("bad"), "a good use:: line is a chip, not red");
  eq(ch ? ch.textContent.replace(/\s+/g, " ").trim() : "", "uses zz walk or run, k: bo_walk, which: start", "in the note's words");
  ok(ch && ch.querySelector("a"), "the callee a link");
  select(BAD.id); setRead(true); await settle(3);
  var cb = $("#rd_content").querySelector(".tpluse");
  ok(cb && cb.classList.contains("bad"), "a broken one red-edged");
  has(($("#rd_content").querySelector(".tpluseerr") || {}).textContent || "", "not found: [[zz no such tpl]]", "with its error");
  closeEditor(); setClean(); await settle(2);

  // the autocomplete after use:: [[ offers templates only
  ok(tplUseAt("kind:: x\nuse:: [[", 17) && !tplUseAt("see [[", 6), "use:: [[ at a line's start, and nowhere else");
  var ac = tplWikiRank("zz");
  ok(ac.length > 0 && ac.every(function (r) { var e = byTitle(r.name); return e && e.kind === tk; }), "its rows are templates alone (" + ac.length + ")");
  ok(!ac.some(function (r) { return r.name === "zz not a tpl"; }), "never another entry");
  // the picker and the voice find a wrapper, its kind read through the chain
  var WP = await mk("zz plain wrapper", "use:: [[" + T0.title + "]]\n");
  eq(tplKindOf(WP), "zzexpense", "tplKindOf through the chain");
  var pr = templateRowsByUse().filter(function (r) { return r.t.id === WP.id; })[0];
  ok(pr && pr.kind === "zzexpense", "the picker lists the wrapper, with its kind");
  eq(tplByName("zz bo walk"), WB, "“new from template zz bo walk” finds it by its own title");
  // a "template " prefix on the titles: the name said matches with it dropped,
  // exact first, so a longer title holding the name loses to the plain one
  var NA = await mk("template zz ana nap", "use:: [[" + T0.title + "]]\n");
  var N0 = await mk("template zz nap", "use:: [[" + T0.title + "]]\n");
  var NB = await mk("template zz bo nap", "use:: [[" + T0.title + "]]\n");
  eq(tplByName("zz nap"), N0, "“zz nap” is “template zz nap”, not the first title holding it");
  eq(tplByName("zz bo nap"), NB, "“zz bo nap” is its own");
  eq(tplByName("template zz ana nap"), NA, "the full title said still finds it");
  eq(tplByName("zz bo na"), NB, "a start of the bare name, before includes");
  ok(tplSaid("zz ana end"), "said, it is used");
  await settle(3);
  ok(st.isNew && !$("#ov").classList.contains("on"), "the all-fixed wrapper by voice: the draft, no sheet");
  setClean(); closeEditor(); await settle(2);

  // Secret over the chain
  var keyWas = cls.key;
  WR.classification = CLS_SECRET; WR.sealed = "zzuse1"; cls.plain.set("zzuse1", { content: WR.content, title: WR.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    var CS = tplChain(WB);
    ok(CS.secret && CS.errs.length === 0, "a Secret callee: the chain is Secret");
    eq(tplDraft(WB, CS, new Map([["when", "06:15"]])).e.classification, CLS_SECRET, "and the wrapper's draft Secret");
    useTemplate(WA); await settle(3);
    ok(st.isNew && st.newTok && st.newTok.tplSecret && st.newTok.level === CLS_SECRET, "used, the draft is Secret, its chip locked on");
    setClean(); closeEditor(); await settle(2);
    cls.plain.delete("zzuse1"); st.bodyGen++;
    ok(clsLocked(WR), "the vault locked");
    eq(tplChain(WB).locked, WR, "a locked Secret callee locks the wrapper");
    useTemplate(WB); await settle(3);
    ok(!$("#ov").classList.contains("on") && !st.isNew, "no sheet, nothing made");
    has($("#toast").textContent, "Secret template", "the Secret template's toast, with Unlock");
  } finally {
    cls.key = keyWas; cls.plain.delete("zzuse1");
    WR.classification = 0; delete WR.sealed;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  made.reverse().forEach(unplant);
  await settle(3);
}

/* template-calls.md 8.2: {=use([[T]] as "label", k: v)} as a button in any
   entry's reader, in made-up kinds - the value, its label and default
   label, every fault as use::'s, the tap to the sheet and to the draft, the
   voice and the palette, read aloud, raw in a template, Secret. */
async function varsTplCall() {
  console.log("\n-- templates: a button that uses one ({=use(...)}) --");
  var J = function (x) { return JSON.stringify(x); };
  var tk = kindOf("template"), made = [];
  var mk = async function (title, content, kind) { var r = await plant({ kind: kind || tk, title: title, content: content }); made.push(r); return r; };
  var WR = await mk("zz walk or run", "input:: k choice(walk|ana_walk|bo_walk) \"Kind\" = walk\n" +
    "input:: which choice(start|end) \"Start or end\" = start\ninput:: when time \"When\" = now\nkind:: {=k}\n" +
    "title:: walk {=which}\nstart:: {=if(which == \"start\", when)}\nend:: {=if(which == \"end\", when)}\nzzleg:: one\n\n{=which} {=when}\n");
  await mk("zz not a tpl2", "plain words", "zznote");
  var B1 = '{=use([[zz walk or run]] as "zz bo starts", k: bo_walk, which: start)}';
  var B2 = '{=use([[zz walk or run]], k: ana_walk, which: end, when: "07:00")}';
  var E = await mk("zz buttons", "zzwho:: bo_walk\n\nmorning " + B1 + "\n\nevening " + B2 + "\n", "zznote");
  var C = function (src) { return varCompute(src, E); };

  // the value: a call, shown as its label; with none, the template and the values as written
  var r1 = C(B1.slice(2, -1));
  eq(J([r1.err, r1.v && r1.v.t, r1.show]), J([undefined, "c", "zz bo starts"]), "a call value, shown as its label");
  eq(C(B2.slice(2, -1)).show, "zz walk or run: ana_walk, end, 07:00", "no label: the template and the values as written");
  var rx = C("use([[zz walk or run]], k: text(zzwho), which: start)");
  eq(J([rx.err, rx.show]), J([undefined, "zz walk or run: text(zzwho), start"]), "an expression worked out in the entry's scope, said as written");
  eq(C("use(#" + WR.id + ", which: start)").show, "#" + WR.id + ": start", "by #id, said as written");
  // every fault, in use::'s words
  var er = function (src) { return C(src).err; };
  eq(er("use([[zz walk or run]], which: middle)"), "which: one of start, end", "a wrong value, by the callee's rule");
  eq(er("use([[zz walk or run]], k: zzwho)"), "k: one of walk, ana_walk, bo_walk", "a bare word is the word, never a name's value");
  eq(er("use([[zz walk or run]], whch: end)"), "zz walk or run has no input whch: k, which, when", "an input it lacks");
  eq(er("use([[zz walk or run]], which: start, which: end)"), "which is given twice", "given twice");
  eq(er("use([[zz no such tpl]])"), "not found: [[zz no such tpl]]", "a missing template");
  eq(er("use([[zz not a tpl2]])"), "not a template: [[zz not a tpl2]]", "not a template");
  has(er("use(walk)") || "", "use names a template first", "no template first");
  has(er("use([[zz walk or run]], start)") || "", "a name and its value", "a value with no name");
  eq(er("use([[zz walk or run]], k: zzundef + 1)"), "k: not defined", "an expression's fault, by its name");

  // the reader: a 44px pill button, read as "button: ..."; an error in the marker's place
  var EB = await mk("zz bad button", "x {=use([[zz walk or run]], which: middle)}\n", "zznote");
  select(EB.id); setRead(true); await settle(3);
  var vb = $("#rd_content").querySelector("button.var.verr");
  has(vb ? vb.textContent : "", "which: one of start, end", "a faulty marker red in its place, in its words");
  select(E.id); setRead(true); await settle(3);
  var bs = $("#rd_content").querySelectorAll("button.varcall");
  eq(bs.length, 2, "both markers are buttons");
  ok(bs[0] && bs[0].classList.contains("pill"), "pill-sized");
  eq(bs[0] && bs[0].getAttribute("aria-label"), "button: zz bo starts", "its name: button and its label");
  eq(J(varCallButtons().map(function (x) { return x.label; })), J(["zz bo starts", "zz walk or run: ana_walk, end, 07:00"]), "the open entry's buttons by their shown labels");
  has(varSayButtons(E, E.content), "button: zz bo starts", "read aloud as button: its label");
  ok(ttsText(varSayButtons(E, E.content)).indexOf("{=") < 0, "no marker source said");
  // the tap: the sheet with only the rest
  bs[0].click(); await settle(3);
  ok($("#ov").classList.contains("on") && $("#dlg").classList.contains("tplin") && $("#tplIn0") && !$("#tplIn1"), "a tap: the template's sheet, one field left");
  eq($("#dlgh").textContent, "zz walk or run", "the template's own sheet");
  has($("#tplFrom").textContent, "a new entry from this template", "the chain is the template's own");
  $("#tplIn0").value = "06:15"; $("#tplOk").click(); await settle(3);
  ok(st.isNew, "Fill: the draft");
  eq(J([formValues().kind, $("#content").value]), J(["bo_walk", "zzleg:: one\n\nstart 06:15\n"]), "filled with the fixed values and the one given");
  ok(document.body.classList.contains("dirty"), "not saved");
  setClean(); closeEditor(); await settle(2);
  // all given: the draft at once, no sheet
  select(E.id); setRead(true); await settle(3);
  $("#rd_content").querySelectorAll("button.varcall")[1].click(); await settle(3);
  ok(st.isNew && !$("#ov").classList.contains("on"), "all given: the draft opens with no sheet");
  eq($("#content").value, "zzleg:: one\n\nend 07:00\n", "filled");
  ok(document.body.classList.contains("dirty"), "and not saved");
  setClean(); closeEditor(); await settle(2);

  // the voice: "press <label>", whole, then its start, then inside; none refused
  var vm = vMatch(vWords("press zz bo starts"), 0);
  eq(vm && vm.cmd.say, "press {*}", "“press <label>”");
  var vt = vMatch(vWords("tap zz bo starts"), 0);
  eq(vt && vt.cmd.say, "press {*}", "“tap <label>”");
  select(E.id); setRead(true); await settle(3);
  ok(varPressSaid("zz bo"), "by its label's start");
  await settle(3);
  ok($("#dlg").classList.contains("tplin") && $("#tplIn0") && !$("#tplIn1"), "and the same sheet as the tap");
  closeOv(); await settle(1);
  ok(varPressSaid("ana_walk"), "by a word inside");
  await settle(3);
  ok(st.isNew, "the second button's draft");
  setClean(); closeEditor(); await settle(2);
  select(E.id); setRead(true); await settle(3);
  ok(!varPressSaid("zz nothing like it"), "a label no button has is refused");
  has($("#toast").textContent, "no button called “zz nothing like it” in this entry", "in its words");
  var pr = paletteRows().filter(function (r) { return r.label.indexOf("press a button in this entry") >= 0; });
  eq(J(pr.map(function (r) { return r.label; })), J(["entry · press a button in this entry · zz bo starts",
    "entry · press a button in this entry · zz walk or run: ana_walk, end, 07:00"]), "the palette lists them");
  closeEditor(); await settle(2);

  // in a template's own reader the marker stays raw; at fill, as written
  var TB = await mk("zz tpl with button", "kind:: zznote\n\nthen " + B1 + "\n");
  select(TB.id); setRead(true); await settle(3);
  ok(!$("#rd_content").querySelector("button.varcall") && $("#rd_content").querySelector("code.vraw"), "raw in a template's reader");
  // at fill a body's use() is the callee's filled text (8.3: varsTplBody)
  var TBd = tplDraft(TB, tplChain(TB), new Map());
  ok(/^then start \d\d:\d\d\n$/.test(TBd.e.content) && TBd.bad.length === 0, "and filled into the entry it makes (" + TBd.e.content.trim() + ")");
  closeEditor(); await settle(2);

  // the autocomplete after {=use([[ offers templates
  ok(tplUseAt("x {=use([[", 10) && !tplUseAt("x {=count([[", 12), "after {=use([[, templates only");

  // Secret: a plain entry calling a Secret template
  var keyWas = cls.key;
  WR.classification = CLS_SECRET; WR.sealed = "zzcall1"; cls.plain.set("zzcall1", { content: WR.content, title: WR.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    select(E.id); setRead(true); await settle(3);
    $("#rd_content").querySelectorAll("button.varcall")[1].click(); await settle(3);
    ok(st.isNew && st.newTok && st.newTok.tplSecret && st.newTok.level === CLS_SECRET, "unlocked, a plain entry's button makes a Secret draft");
    setClean(); closeEditor(); await settle(2);
    cls.plain.delete("zzcall1"); st.bodyGen++;
    ok(clsLocked(WR), "the vault locked");
    select(E.id); setRead(true); await settle(3);
    var lb = $("#rd_content").querySelectorAll("button.varcall");
    ok(lb.length === 2 && lb[0].classList.contains("locked"), "locked, still a button, marked locked");
    eq(lb[0].getAttribute("aria-label"), "button: zz bo starts, locked", "its label alone, said locked");
    var html = $("#rd_content").innerHTML, cache = J([...(varCache.get(E.id) || { m: new Map() }).m.values()]);
    ["Start or end", "Kind", "\"When\"", "walk {=which}", "zzleg"].forEach(function (w) {
      ok(html.indexOf(w) < 0 && cache.indexOf(w) < 0, "nothing of the Secret template in the reader or the cache: " + w);
    });
    lb[0].click(); await settle(3);
    ok(!$("#ov").classList.contains("on") && !st.isNew, "a tap: no sheet, nothing made");
    has($("#toast").textContent, "Secret template", "the Secret template's toast, with Unlock");
  } finally {
    cls.key = keyWas; cls.plain.delete("zzcall1");
    WR.classification = 0; delete WR.sealed;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  made.reverse().forEach(unplant);
  await settle(3);
}

/* template-calls.md 8.3: use() in a template's body, worked out at fill, in
   made-up kinds - the callee's filled text in place, given values and its
   defaults, its setters setting nothing, an input missing, a label, an
   escaped button, a nested chain, a cycle, the depth, a missing callee,
   Secret and locked. */
async function varsTplBody() {
  console.log("\n-- templates: use() in a template's body --");
  var J = function (x) { return JSON.stringify(x); };
  var tk = kindOf("template"), made = [];
  var mk = async function (title, content) { var r = await plant({ kind: tk, title: title, content: content }); made.push(r); return r; };
  var fill = function (t) { return tplDraft(t, tplChain(t), new Map()); };
  var WR = await mk("zz b walk", "input:: k choice(walk|bo_walk) \"Kind\" = walk\n" +
    "input:: which choice(start|end) \"Start or end\" = start\ninput:: when time \"When\" = now\nkind:: {=k}\n" +
    "title:: walk {=which}\nstart:: {=if(which == \"start\", when)}\nzzleg:: one\n\n{=which} at {=when}\n");
  var WD = await mk("zz b defs", "input:: n number = 3\ninput:: w text = zzdef\n\nn={=n} w={=w}\n");
  var WM = await mk("zz b needs", "input:: need text\ninput:: also text = ok\n\nhi {=need}\n");
  var TB = await mk("zz b caller", "kind:: zznote\ntitle:: zz b day\ninput:: mood text = calm\n\nmorning " +
    "{=use([[zz b walk]] as \"zz ignored\", k: bo_walk, which: start, when: \"06:15\")} {=mood}\n");

  // the callee's text in place, its setters setting nothing, the label ignored
  var D = tplDraft(TB, tplChain(TB), new Map([["mood", "calm"]]));
  eq(D.e.content, "morning start at 06:15 calm\n", "the callee's filled text where the marker stood");
  eq(J([D.e.kind, D.e.title, D.e.start_date, D.bad.length]), J(["zznote", "zz b day", "", 0]), "its kind::, title:: and start:: set nothing");
  ok(D.e.content.indexOf("zzleg") < 0 && D.e.content.indexOf("zz ignored") < 0, "nor its key:: lines written, nor the label");
  // the callee's own defaults under the values given
  eq(fill(await mk("zz b d1", "x {=use([[zz b defs]], w: given)}\n")).e.content, "x n=3 w=given\n", "a given value and the callee's default");
  // an input neither given nor defaulted: the marker kept, said
  var M = fill(await mk("zz b m1", "x {=use([[zz b needs]])}\n"));
  eq(J([M.e.content, M.bad]), J(["x {=use([[zz b needs]])}\n", ["use needs need"]]), "an input missing: kept as written, use needs need");
  eq(fill(await mk("zz b m2", "x {=use([[zz b needs]], need: there)}\n")).e.content, "x hi there\n", "given, it fills");
  // a button for the new entry is written escaped, as every marker
  eq(fill(await mk("zz b esc", "x \\{=use([[zz b needs]] as \"go\")}\n")).e.content, "x {=use([[zz b needs]] as \"go\")}\n", "\\{=use(...)} writes a button");
  // a {= in the callee's filled text lands escaped
  await mk("zz b lit", "input:: s text = p{=q}r\n\n{=s}\n");
  eq(fill(await mk("zz b lit2", "x {=use([[zz b lit]])}\n")).e.content, "x p\\{=q}r\n", "a {= in the result lands as \\{=");
  // nested: a callee's body using another, and a callee's own use:: chain
  await mk("zz b nest", "intro {=use([[zz b defs]], w: inner)} end\n");
  eq(fill(await mk("zz b nest2", "x {=use([[zz b nest]])}\n")).e.content, "x intro n=3 w=inner end\n", "a body's use() inside a callee's body");
  await mk("zz b head", "use:: [[zz b defs]], n: 7\n");
  eq(fill(await mk("zz b head2", "x {=use([[zz b head]], w: q)}\n")).e.content, "x n=7 w=q\n", "a callee built by use:: read as its chain");
  // a cycle, the depth, a missing callee
  var CA = await mk("zz b cyc a", "a {=use([[zz b cyc b]])}\n");
  await mk("zz b cyc b", "b {=use([[zz b cyc a]])}\n");
  var CY = fill(CA);
  ok(CY.bad.some(function (x) { return x.indexOf("a cycle: zz b cyc a → zz b cyc b → zz b cyc a") >= 0; }), "a cycle said (" + CY.bad.join("; ") + ")");
  eq(CY.e.content, "a b {=use([[zz b cyc a]])}\n", "the marker that closes it kept");
  for (var i = 0; i < 10; i++) await mk("zz b deep " + i, i < 9 ? "{=use([[zz b deep " + (i + 1) + "]])}\n" : "bottom\n");
  var DP = fill(byTitle("zz b deep 0"));
  ok(DP.bad.some(function (x) { return x.indexOf("too deep") >= 0; }) && DP.e.content.indexOf("bottom") < 0, "ten deep: too deep, said");
  eq(fill(byTitle("zz b deep 1")).e.content, "bottom\n", "nine deep: filled");
  var NF = fill(await mk("zz b nf", "x {=use([[zz b no such]])}\n"));
  ok(NF.bad.length === 1 && NF.bad[0].indexOf("not found: [[zz b no such]]") >= 0, "a missing callee said");
  // used, it opens the draft, nothing saved; the toast says what is missing
  useTemplate(byTitle("zz b m1")); await settle(3);
  ok(st.isNew && document.body.classList.contains("dirty"), "used: the draft, not saved");
  has($("#toast").textContent, "use needs need", "the draft's toast: use needs need");
  setClean(); closeEditor(); await settle(2);
  // in the template's own reader the marker stays raw
  select(TB.id); setRead(true); await settle(3);
  ok(!$("#rd_content").querySelector("button.varcall") && $("#rd_content").querySelector("code.vraw"), "raw in the template's reader");
  closeEditor(); await settle(2);

  // Secret: a Secret callee makes the draft Secret; locked, nothing is made
  var keyWas = cls.key;
  WR.classification = CLS_SECRET; WR.sealed = "zzbody1"; cls.plain.set("zzbody1", { content: WR.content, title: WR.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    var DS = tplDraft(TB, tplChain(TB), new Map([["mood", "calm"]]));
    eq(J([DS.e.classification, DS.secret, DS.e.content]), J([CLS_SECRET, true, "morning start at 06:15 calm\n"]), "a Secret callee: the draft Secret");
    useTemplate(TB); await settle(3);
    ok($("#dlg").classList.contains("tplin") && $("#tplIn0"), "the caller's own sheet");
    $("#tplOk").click(); await settle(3);
    ok(st.isNew && st.newTok && st.newTok.tplSecret && st.newTok.level === CLS_SECRET, "filled, the draft is Secret, its chip locked on");
    setClean(); closeEditor(); await settle(2);
    cls.plain.delete("zzbody1"); st.bodyGen++;
    ok(clsLocked(WR), "the vault locked");
    var DL = tplDraft(TB, tplChain(TB), new Map([["mood", "calm"]]));
    eq(DL.locked, WR, "a locked Secret callee: the fill says so");
    ["Start or end", "walk {=which}", "zzleg", " at "].forEach(function (w) {
      ok(DL.e.content.indexOf(w) < 0 && J(DL.bad).indexOf(w) < 0, "nothing of it in the draft: " + w);
    });
    useTemplate(TB); await settle(3);
    $("#tplOk").click(); await settle(3);
    ok(!st.isNew, "Fill: nothing made");
    var tt = $("#toast").textContent;
    has(tt, "Secret template", "the Secret template's toast, with Unlock");
    ok(tt.indexOf("zz b walk") < 0 && tt.indexOf("Start or end") < 0, "naming nothing of it");
  } finally {
    cls.key = keyWas; cls.plain.delete("zzbody1");
    WR.classification = 0; delete WR.sealed;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  made.reverse().forEach(unplant);
  await settle(3);
}

/* template-writes.md, slice 1: a template that changes another entry
   (change::) and one that makes none (make::), in made-up kinds of more than
   one shape - a rest closed, a task ticked, a reading's value set - the
   parse and its faults, open: and days:, the target found, none, several, a
   field of each kind, the check sheet's save through the fake API's PATCH
   with if_modified, a 412 and Retry, Undo, and a Secret row unseen. */
async function varsTplWrite() {
  console.log("\n-- templates: change:: and make:: (template-writes.md) --");
  var J = function (x) { return JSON.stringify(x); };
  var $$ = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); };
  var tk = kindOf("template"), made = [];
  var mk = async function (fields) { var r = await plant(fields); made.push(r); return r; };
  var tpl = function (title, content) { return mk({ kind: tk, title: title, content: content }); };
  var ago = function (days, h, m) { var d = new Date(); return fmtUtc(new Date(d.getFullYear(), d.getMonth(), d.getDate() - days, h, m || 0)); };
  var today = function (h, m) { return ago(0, h, m); };
  var rowsOf = function (t, given) { var P = tplChain(t); return tplWrites(t, P, given || new Map()); };

  // the parse: each line read, never copied, each fault in its words
  var P0 = tplParse("make:: no\nchange:: latest(kind: zzrest, open: yes, days: 2), end: when, title: \"Rest\"\n" +
    "change:: #12, done: yes, tags: +zzsown -zzold\n\nbody\n");
  eq(J([P0.errs, P0.changes.length, P0.make && P0.make.raw, P0.body]), J([[], 2, "no", "body\n"]), "two change:: lines and make:: read, none copied");
  eq(J(P0.changes[0].fields.map(function (f) { return f.name; })), J(["end", "title"]), "the fields in order");
  eq(J(P0.changes[1].fields[1].ops), J([{ op: "+", tag: "zzsown" }, { op: "-", tag: "zzold" }]), "tags: +a and -b");
  var perr = function (line) { return tplParse(line + "\n\nx").errs[0] || ""; };
  eq(perr("change:: q(kind: zzrest), done: yes"), "line 1: change takes one entry: use latest(...)", "q() refused, a bulk edit");
  eq(perr("change:: latest(kind: zzrest)"), "line 1: a change sets one field at least: change:: latest(kind: task), done: yes", "no field");
  eq(perr("change:: #12, text: \"x\""), "line 1: a change never replaces an entry's text", "the text never");
  eq(perr("change:: #12, level: 2"), "line 1: the level is the vault's, never a template's", "the level never");
  eq(perr("change:: #12, deleted: 1"), "line 1: a template never deletes an entry", "a delete never");
  eq(perr("change:: #12, append: \"x\""), "line 1: append: is not built yet", "append: not yet");
  eq(perr("change:: #12, zzcolour: red"), "line 1: a change sets start, end, due, title, value, value_int, value_float, done, tags, kind: not zzcolour", "an unknown field, with the ones there are");
  eq(perr("change:: #12, done: yes, done: no"), "line 1: done is given twice", "given twice");
  eq(perr("change:: #12, start: 09:00, due: 10:00"), "line 1: start and due are one field: give one of them", "start and due are one");
  eq(perr("change:: #12, value: 3, value_int: 4"), "line 1: value sets both of value_int and value_float: give it alone", "value with value_int");
  eq(perr("change:: #12, done"), "line 1: after the entry, a field and its value: end: now (not “done”)", "a field with no value");
  eq(perr("change:: 1 +, done: yes"), "line 1: which entry: not understood: it ends early", "a target that does not parse");
  eq(perr("make:: maybe"), "line 1: make:: yes, no, or {=...} worked out to yes or no", "make:: that is not yes or no");
  eq(tplParse("make:: no\nmake:: yes\n\nx").errs[0], "line 2: make is given twice", "make:: twice");

  // open: and days: in the query language, any kind
  var R1 = await mk({ kind: "zzrest", title: "zz rest closed", start_date: today(1, 0), end_date: today(2, 0) });
  var R2 = await mk({ kind: "zzrest", title: "zz rest open", start_date: today(3, 0), end_date: "" });
  var R3 = await mk({ kind: "zzrest", title: "zz rest old open", start_date: ago(5, 22), end_date: "", created_at_utc: ago(5, 22) });
  var E0 = { id: 0, kind: "", content: "", classification: 0 };
  eq(varCompute("count(q(kind: zzrest, open: yes))", E0).show, "2", "open: yes, a start and no end");
  eq(varCompute("count(q(kind: zzrest, open: no))", E0).show, "1", "open: no, both");
  eq(varCompute("count(q(kind: zzrest, open: yes, days: 2))", E0).show, "1", "days: 2 leaves the old one out");
  eq(varCompute("latest(kind: zzrest, open: yes).title", E0).show, "zz rest open", "latest() takes open:");

  // a rest closed: the target found, the end set at the input's time
  var TR = await tpl("zz rest end", "input:: when time \"Woke\" = 06:30\nmake:: no\nchange:: latest(kind: zzrest, open: yes, days: 2), end: when\n");
  var W1 = rowsOf(TR, new Map([["when", "06:30"]]));
  eq(J([W1.make, W1.rows.length, W1.rows[0].type, W1.rows[0].e && W1.rows[0].e.id]), J([false, 1, "change", R2.id]), "make:: no, one change, the open one of the last two days");
  eq(W1.rows[0].cols, { end_date: today(6, 30) }, "its end at 06:30 today");
  eq(J([W1.rows[0].tick, W1.rows[0].err, W1.rows[0].more]), J([true, "", 0]), "ticked, none other open");
  eq(J(tplRowShow(W1.rows[0])), J([{ word: "end", was: "not set", now: relStamp(today(6, 30)) }]), "its before and after");
  // several open: the latest, the other named
  var R4 = await mk({ kind: "zzrest", title: "zz rest nap", start_date: today(4, 0), end_date: "" });
  var W2 = rowsOf(TR, new Map([["when", "06:30"]]));
  eq(J([W2.rows[0].e.id, W2.rows[0].more, W2.rows[0].others[0].id]), J([R4.id, 1, R2.id]), "two open: the latest, the other named");
  // none open: unticked and said, never an entry made in its place
  var TN = await tpl("zz rest none", "make:: no\nchange:: latest(kind: zzrest_none, open: yes, days: 2), end: 07:00\n");
  var W3 = rowsOf(TN);
  eq(J([W3.rows.length, W3.rows[0].none, W3.rows[0].tick, W3.rows[0].err]), J([1, true, false, "nothing open since yesterday"]), "none open: one row, unticked, said");
  ok(!W3.rows.some(function (r) { return r.type === "make"; }), "and nothing made in its place");

  // a task ticked and a reading's value set: every field's shape
  var K1 = await mk({ kind: "zztask", title: "zz order paper", tags: ["zzold", "zzkeep"], value_int: 0, value_float: 0 });
  var TK = await tpl("zz close task", "make:: no\nchange:: [[zz order paper]], done: yes, title: \"zz paper ordered\", tags: +zzdone -zzold, value: 12.5, due: 2026-12-01 09:30\n" +
    "change:: #" + K1.id + ", kind: zztask_done\n");
  var W4 = rowsOf(TK);
  eq(W4.rows.length, 1, "the same entry twice: one row");
  var c4 = W4.rows[0].cols;
  eq(J([c4.done_bool, c4.title, c4.value_float, c4.value_int, c4.start_date, c4.kind]), J([1, "zz paper ordered", 12.5, 12, fmtUtc(new Date(2026, 11, 1, 9, 30)), "zztask_done"]),
     "done, title, value (both columns), due, and the kind from the second line");
  eq(J(c4.tags), J(["zzkeep", "zzdone"]), "tags: one added, one taken off");
  ok(W4.rows[0].twice, "said set twice");
  var TV = await tpl("zz reading", "input:: n number \"Reading\"\nmake:: no\nchange:: latest(zztask), value_float: n, value_int: 7, tags: zza zzb, end: it.start + 1h\n");
  K1.start_date = today(8, 0);
  var W5 = rowsOf(TV, new Map([["n", 3.25]]));
  eq(J([W5.rows[0].e.id, W5.rows[0].cols.value_float, W5.rows[0].cols.value_int, W5.rows[0].cols.tags, W5.rows[0].cols.end_date]),
     J([K1.id, 3.25, 7, ["zza", "zzb"], today(9, 0)]), "value_float from an input, value_int, a bare list replacing the tags, it.start + 1h");
  var W6 = rowsOf(await tpl("zz bad value", "make:: no\nchange:: #" + K1.id + ", value: zzlots\n"));
  eq(J([W6.rows[0].err, W6.rows[0].tick]), J(["value: “zzlots” is not a number", false]), "a value that is not a number: said, unticked");
  var W7 = rowsOf(await tpl("zz if", "input:: which choice(start|end) = start\nmake:: {=which == \"end\"}\nchange:: {=if(which == \"end\", #" + K1.id + ")}, done: yes\n"),
                  new Map([["which", "start"]]));
  eq(W7.rows.length, 0, "a change worked out to nothing, and make:: no: nothing to write");
  // makes one, changes none: the editor exactly as before
  var TM = await tpl("zz make only", "kind:: zznote\nchange:: {=if(1 == 2, #" + K1.id + ")}, done: yes\n\nhello\n");
  useTemplate(TM); await settle(3);
  ok(st.isNew && !$("#ov").classList.contains("on"), "one made, none changed: the editor, no sheet");
  setClean(); closeEditor(); await settle(2);

  // the check sheet: a save through the PATCH, with if_modified
  var TS = await tpl("zz rest and note", "kind:: zznote\ntitle:: zz morning\nchange:: latest(kind: zzrest, open: yes, days: 2), end: 06:45\n\nup\n");
  useTemplate(TS); await settle(3);
  ok($("#dlg").classList.contains("tplsave"), "a change and a made entry: the check sheet");
  eq($$("#tplRows .tplrow").length, 2, "a row per write");
  eq($("#tplSave").textContent, "Save 2", "Save 2");
  var before = DB.filter(function (r) { return r.id === R4.id; })[0].last_modified_at_utc;
  var tick = $$("#tplRows input").filter(function (x) { return x.dataset.tick === "1"; })[0];
  tick.checked = false; tick.dispatchEvent(new Event("change", { bubbles: true })); await settle(1);
  eq($("#tplSave").textContent, "Save 1", "unticking the made row: Save 1");
  var n0 = DB.length;
  $("#tplSave").click();
  eq($("#tplRows .tplrow").getAttribute("data-st"), "saving", "the row says saving in the tap's frame");
  await settle(4);
  var dbR4 = DB.filter(function (r) { return r.id === R4.id; })[0];
  eq(dbR4.end_date, today(6, 45), "the PATCH wrote the end");
  ok(dbR4.last_modified_at_utc !== before, "its stamp moved");
  eq(DB.length, n0, "the unticked row made nothing");
  ok(!$("#ov").classList.contains("on"), "all saved: the sheet goes");
  has($("#toast").textContent, "1 changed", "the toast says what changed");
  has($("#toast").textContent, "Undo", "with Undo");
  // Undo from the palette's row
  var pr = paletteRows().filter(function (r) { return r.label === "entry · undo the last template"; })[0];
  ok(pr, "the palette offers Undo the last template");
  pr.run(); await settle(4);
  eq(DB.filter(function (r) { return r.id === R4.id; })[0].end_date, "", "undone: the end put back");
  ok(!tplUndoLive(), "and the record gone");

  // a 412: the row moved between the sheet and Save; Retry reads it again
  useTemplate(TR); await settle(3);
  ok($("#tplOk"), "a template with inputs: its sheet first");
  $("#tplOk").click(); await settle(3);
  ok($("#dlg").classList.contains("tplsave"), "Fill: the check sheet in its place");
  DB.filter(function (r) { return r.id === R4.id; })[0].last_modified_at_utc = "2099-02-02 00:00:00";
  $("#tplSave").click(); await settle(4);
  eq($("#tplRows .tplrow").getAttribute("data-st"), "moved", "a 412: the row says it moved");
  has($("#tplRows .tplst").textContent, "changed since you opened this", "in words, with Retry");
  ok($("#ov").classList.contains("on"), "the sheet stays");
  $("#tplRows [data-retry]").click(); await settle(4);
  eq($("#tplRows .tplrow").getAttribute("data-st"), "ready", "Retry reads it again, ready");
  $("#tplSave").click(); await settle(4);
  eq(DB.filter(function (r) { return r.id === R4.id; })[0].end_date, today(6, 30), "then saved");
  // Undo by voice; an edit since is left as it is
  DB.filter(function (r) { return r.id === R4.id; })[0].last_modified_at_utc = "2099-03-03 00:00:00";
  st.byId.get(R4.id).last_modified_at_utc = "2099-03-03 00:00:00";
  var vu = vMatch(vWords("undo the template"), 0);
  eq(vu && vu.cmd.say, "undo the template", "“undo the template” is its order");
  vu.cmd.fn(); await settle(4);
  has($("#toast").textContent, "changed since: left as it is", "an edit since: left as it is");
  eq(DB.filter(function (r) { return r.id === R4.id; })[0].end_date, today(6, 30), "and not undone over");
  // Cancel writes nothing; the voice's save is the sheet's while it is open
  var vs0 = vMatch(vWords("save"), 0);
  ok(vs0 && !tplSaveOpen(), "“save” with no sheet: the editor's");
  ok(!tplSaveSaid(), "which tplSaveSaid passes on");
  useTemplate(TK); await settle(3);
  var vs1 = vMatch(vWords("save them"), 0);
  ok(vs1 && vs1.cmd.fn.toString().indexOf("tplSaveSaid") >= 0, "“save them” with the sheet open: the sheet's");
  ok(tplSaveOpen(), "and plain “save” is the sheet's too while it is open");
  ok(vMatch(vWords("cancel"), 0).cmd.fn.toString().indexOf("tplCancelSaid") >= 0, "and “cancel”");
  var k1 = JSON.stringify(DB.filter(function (r) { return r.id === K1.id; })[0]);
  $("#tplNo").click(); await settle(3);
  eq(JSON.stringify(DB.filter(function (r) { return r.id === K1.id; })[0]), k1, "Cancel: nothing written");
  // a row opened beside the rows, the sheet kept (the nap open again: two open)
  DB.filter(function (r) { return r.id === R4.id; })[0].end_date = "";
  st.byId.get(R4.id).end_date = "";
  useTemplate(TR); await settle(3);
  $("#tplOk").click(); await settle(3);
  $("#tplRows [data-open]").click(); await settle(2);
  ok(!$("#tplPeek").hidden && $("#dlg").classList.contains("peek"), "a row's entry opened in the sheet");
  has($("#tplPeek").textContent, "zz rest nap", "its title");
  $("#tplPeekBack").click(); await settle(1);
  ok($("#tplPeek").hidden && $$("#tplRows .tplrow").length === 1, "Back: the rows again");
  // Pick…: another of the kind
  $("#tplRows [data-pick]").click(); await settle(1);
  var pk = $$("#tplRows [data-pk]");
  ok(pk.length >= 2, "Pick… lists the kind's last ones (" + pk.length + ")");
  var to2 = pk.filter(function (b) { return b.dataset.pk.split(":")[1] === String(R2.id); })[0];
  to2.click(); await settle(1);
  eq(tplRun.rows[0].e.id, R2.id, "the one picked is the row's entry");
  closeOv(); await settle(1);

  // Secret: a plain template never sees a Secret row
  var SX = await mk({ kind: "zzrest", title: "zz hush sentinel rest", start_date: today(5, 0), end_date: "" });
  var keyWas = cls.key;
  SX.classification = CLS_SECRET; SX.sealed = "zzw1"; cls.plain.set("zzw1", { content: "", title: SX.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    var WS = rowsOf(TR, new Map([["when", "06:30"]]));
    ok(WS.rows[0].e.id !== SX.id, "latest() from a plain template leaves the Secret row out");
    var TX = await tpl("zz names secret", "make:: no\nchange:: [[zz hush sentinel rest]], end: 07:00\n");
    var WX = rowsOf(TX);
    eq(J([WX.rows[0].e, WX.rows[0].err]), J([null, "the entry it names is not found"]), "[[its title]]: not found");
    useTemplate(TX); await settle(3);
    ok($("#dlg").innerHTML.indexOf("sentinel") < 0, "the sheet holds no word of it");
    closeOv(); await settle(1);
    // a Secret template changes Secret rows only
    var TSec = await tpl("zz secret closes", "make:: no\nchange:: #" + R2.id + ", end: 07:00\n");
    TSec.classification = CLS_SECRET; TSec.sealed = "zzw2"; cls.plain.set("zzw2", { content: TSec.content, title: TSec.title });
    st.bodyGen++;
    var WP = rowsOf(TSec);
    eq(WP.rows[0].err, "a Secret template changes Secret entries only", "a Secret template's change to a plain row: refused on its row");
    TSec.classification = 0; delete TSec.sealed; cls.plain.delete("zzw2");
  } finally {
    cls.key = keyWas; cls.plain.delete("zzw1");
    SX.classification = 0; delete SX.sealed;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  made.reverse().forEach(unplant);
  await settle(3);
}

async function varsTplEach() {
  console.log("\n-- templates: choices(...) and each:: (template-writes.md 2) --");
  var J = function (x) { return JSON.stringify(x); };
  var $$ = function (sel) { return Array.prototype.slice.call(document.querySelectorAll(sel)); };
  var tk = kindOf("template"), made = [];
  var mk = async function (fields) { var r = await plant(fields); made.push(r); return r; };
  var tpl = function (title, content) { return mk({ kind: tk, title: title, content: content }); };
  var rowsOf = function (t, given) { var P = tplChain(t); return tplWrites(t, P, given || new Map()); };
  var titles = function (R) { return R.rows.filter(function (r) { return r.type === "make"; }).map(function (r) { return r.e.title; }); };

  // the input: parsed, its default lit, none lit, the order its own
  var inp = tplInput("room choices(zzhall|zzloft|zzden) \"Rooms\" = zzden, zzhall");
  eq(J([inp.type, inp.opts, inp.label, inp.def]), J(["choices", ["zzhall", "zzloft", "zzden"], "Rooms", "zzden, zzhall"]), "choices(a|b|c) read, with its default");
  eq(J(tplValue(inp, tplDefault(inp)).v), J(["zzhall", "zzden"]), "the default lit, in the input's own order");
  eq(J(tplValue(inp, "zzden, zzloft").v), J(["zzloft", "zzden"]), "ticked in any order: the input's order");
  eq(tplValue(inp, "").err, "pick one at least", "none lit: pick one at least");
  eq(tplValue(inp, "zzhall, zzattic").err, "“zzattic” is not one of zzhall, zzloft, zzden", "one not among them said");
  eq(tplDefault(tplInput("room choices(zzhall|zzloft) \"Rooms\"")), "", "no default: none lit");

  // its value read outside each:: is a list
  var TL = await tpl("zz rooms listed", "input:: room choices(zzhall|zzloft|zzden) \"Rooms\"\nkind:: zznote\n\n{=len(room)} rooms: {=join(room, \" and \")}\n");
  var dl = tplDraft(TL, tplChain(TL), new Map([["room", ["zzhall", "zzden"]]]));
  eq(dl.e.content.trim(), "2 rooms: zzhall and zzden", "outside each::, a list: len() and join()");

  // each::'s header errors
  var herr = function (content) { return tplChain({ id: 0, kind: tk, title: "x", content: content }).errs[0] || ""; };
  eq(herr("input:: k choice(zza|zzb) \"K\"\neach:: k\n\nx"), "line 2: each needs a choices input: k is a choice", "each:: naming a choice: a header error");
  eq(herr("input:: k choices(zza|zzb) \"K\"\neach:: zzgone\n\nx"), "line 2: each needs a choices input: zzgone is not an input", "each:: naming no input");
  eq(herr("input:: k choices(zza|zzb) \"K\"\neach:: k\neach:: k\n\nx"), "line 3: each is given twice", "each:: twice");
  eq(herr("each::\n\nx"), "line 1: each names a choices input: each:: who", "each:: naming nothing");

  // a reading taken for three rooms: three passes, each.n and each.of
  var TE = await tpl("zz room reading", "input:: room choices(zzhall|zzloft|zzden) \"Rooms\" = zzhall\ninput:: deg number \"Degrees\"\neach:: room\n" +
    "kind:: zzreading\ntitle:: {=room} {=each.n} of {=each.of}\nvalue:: {=deg}\n\nread in {=room}\n");
  var R3 = rowsOf(TE, new Map([["room", tplValue(tplInput("room choices(zzhall|zzloft|zzden) \"R\""), "zzden, zzhall, zzloft").v], ["deg", 19.5]]));
  eq(J(titles(R3)), J(["zzhall 1 of 3", "zzloft 2 of 3", "zzden 3 of 3"]), "three passes, in the input's order, each.n of each.of");
  eq(J(R3.rows.map(function (r) { return [r.e.kind, r.e.value_float, r.e.content.trim()]; })),
     J([["zzreading", 19.5, "read in zzhall"], ["zzreading", 19.5, "read in zzloft"], ["zzreading", 19.5, "read in zzden"]]), "the whole template per pass: kind, value, body");
  ok(R3.rows[0].key && R3.rows[0].key !== R3.rows[1].key, "each made row its own key");
  var R2 = rowsOf(TE, new Map([["room", ["zzloft", "zzden"]], ["deg", 20]]));
  eq(J(titles(R2)), J(["zzloft 1 of 2", "zzden 2 of 2"]), "two passes");
  ok(rowsOf(TE, new Map([["room", ["zzden"]], ["deg", 20]])).open, "one pass making one entry: the editor's draft is that pass's");
  // the cap: twelve passes at most, nothing made past it
  var many = [];
  for (var i = 1; i <= 13; i++) many.push("zzp" + i);
  var TC = await tpl("zz many projects", "input:: p choices(" + many.join("|") + ") \"Projects\"\neach:: p\nkind:: zztask\ntitle:: {=p}\n\nx\n");
  var RC = rowsOf(TC, new Map([["p", many]]));
  eq(J([RC.bad, RC.rows]), J(["each makes 12 at most: 13 ticked", undefined]), "thirteen ticked: a fault, nothing made");
  eq(titles(rowsOf(TC, new Map([["p", many.slice(0, 12)]]))).length, 12, "twelve: twelve made");

  // a task made for each of some projects, through a wrapper fixing the choices
  var TT = await tpl("zz task per project", "input:: proj choices(zzalpha|zzbeta|zzgamma) \"Projects\"\ninput:: what text \"Task\"\neach:: proj\n" +
    "kind:: zztask\ntitle:: {=what} ({=proj})\n\n- {=what}\n");
  var TW = await tpl("zz review two", "use:: [[zz task per project]], proj: zzgamma, zzalpha, what: zzreview\n");
  var PW = tplChain(TW);
  eq(J([PW.errs, PW.inputs.length, PW.each && PW.each.name]), J([[], 0, "proj"]), "a wrapper fixing the choices and the text: nothing left to ask, each:: from the chain");
  eq(J(titles(tplWrites(TW, PW, new Map()))), J(["zzreview (zzalpha)", "zzreview (zzgamma)"]), "the fixed list's passes, in the input's order");
  var TQ = await tpl("zz review quoted", "use:: [[zz task per project]], proj: \"zzbeta, zzgamma\", what: zzplan\n");
  eq(J(titles(rowsOf(TQ))), J(["zzplan (zzbeta)", "zzplan (zzgamma)"]), "or quoted");
  eq(tplChain(await tpl("zz review bad", "use:: [[zz task per project]], proj: zzalpha, zzomega, what: x\n")).errs[0],
     "line 1: proj: “zzomega” is not one of zzalpha, zzbeta, zzgamma", "a fixed value not among them: a header error");

  // two passes landing on one entry: one row, the later value, set twice
  var K = await mk({ kind: "zzlog", title: "zz shared log", tags: [] });
  var TS = await tpl("zz two close one", "input:: who choices(zzana|zzbo) \"Who\" = zzana, zzbo\neach:: who\nmake:: no\n" +
    "change:: #" + K.id + ", title: who + \" was here\"\n");
  var RS = rowsOf(TS, new Map([["who", ["zzana", "zzbo"]]]));
  eq(J([RS.rows.length, RS.rows[0].twice, RS.rows[0].cols.title]), J([1, true, "zzbo was here"]), "the same entry changed by two passes: one row, the later value, set twice");
  // a change per pass to each one's own entry, and a made one each
  var A = await mk({ kind: "zzrest_a", title: "zz a open", start_date: fmtUtc(new Date(Date.now() - 3600000)), end_date: "" });
  var B = await mk({ kind: "zzrest_b", title: "zz b open", start_date: fmtUtc(new Date(Date.now() - 7200000)), end_date: "" });
  var TP = await tpl("zz close both", "input:: who choices(a|b) \"Who\" = a, b\neach:: who\nkind:: zzwake\ntitle:: zz up {=who}\n" +
    "change:: latest(kind: \"zzrest_\" + who, open: yes), end: 07:00\n\nup\n");
  var RP = rowsOf(TP, new Map([["who", ["a", "b"]]]));
  eq(J(RP.rows.map(function (r) { return [r.type, r.type === "change" ? r.e.id : r.e.title]; })),
     J([["change", A.id], ["change", B.id], ["make", "zz up a"], ["make", "zz up b"]]), "every pass's changes, then every pass's made entries");
  // a bare word naming an input is the input's value in a query (each pass's one);
  // any other bare word, a quoted one, and an entry's own scope keep the word
  var TB = await tpl("zz close by input", "input:: who choices(zzrest_a|zzrest_b) \"Who\" = zzrest_a, zzrest_b\neach:: who\nmake:: no\n" +
    "change:: {=latest(kind: who, open: yes, days: 2)}, end: 07:00\n");
  var RB = rowsOf(TB, new Map([["who", ["zzrest_a", "zzrest_b"]]]));
  eq(J(RB.rows.map(function (r) { return r.e && r.e.id; })), J([A.id, B.id]), "latest(kind: who) in a template: each pass's input, not the word");
  var TB1 = await tpl("zz close one by input", "input:: k choice(zzrest_a|zzrest_b) \"Who\" = zzrest_b\nmake:: no\n" +
    "change:: latest(kind: k, open: yes), end: 07:00\n");
  eq(J(rowsOf(TB1, new Map([["k", "zzrest_b"]])).rows.map(function (r) { return r.e && r.e.id; })), J([B.id]), "a choice input, bare latest(kind: k)");
  var TBq = await tpl("zz close quoted", "input:: k choice(zzrest_a|zzrest_b) \"Who\" = zzrest_b\nmake:: no\n" +
    "change:: latest(kind: \"k\", open: yes), end: 07:00\n");
  var RBq = rowsOf(TBq, new Map([["k", "zzrest_b"]]));
  ok(RBq.rows.length === 0 || (RBq.rows[0].none && !RBq.rows[0].e), "quoted, kind: \"k\" is the kind called k: nothing open");
  var TBw = await tpl("zz close literal", "input:: k choice(zzrest_a|zzrest_b) \"Who\" = zzrest_b\nmake:: no\n" +
    "change:: latest(kind: zzrest_a, open: yes), end: 07:00\n");
  eq(J(rowsOf(TBw, new Map([["k", "zzrest_b"]])).rows.map(function (r) { return r.e && r.e.id; })), J([A.id]), "a bare word that is no input stays the word");
  var EW = await mk({ kind: "zzlog", title: "zz who line", content: "zzrest_a:: zzrest_b\n", tags: [] });
  eq(varCompute("latest(kind: zzrest_a, open: yes).title", EW).show, "zz a open", "an entry's own line of that name changes nothing outside a template");

  // the sheet: the toggles, none lit holding Fill, the check sheet, one Save, one Undo
  useTemplate(TP); await settle(3);
  var tg = $$("#dlg .tplchs button");
  eq(J(tg.map(function (b) { return [b.dataset.v, b.getAttribute("aria-pressed")]; })), J([["a", "true"], ["b", "true"]]), "the toggles, both lit by the default");
  tg[0].click(); tg[1].click(); await settle(1);
  eq(J(tg.map(function (b) { return b.getAttribute("aria-pressed"); })), J(["false", "false"]), "a tap each puts them out");
  $("#tplOk").click(); await settle(2);
  ok(!$("#dlg").classList.contains("tplsave") && $("#dlg .tplchs").classList.contains("bad"), "none lit: Fill holds, the row red-edged");
  has($("#tplIn0w").textContent, "pick one at least", "in words");
  // by voice: tick and untick, over the task board's "tick the first task"
  var vt = vMatch(vWords("tick b"), 0);
  eq(vt && vt.cmd.say, "tick {*}", "“tick b” with the sheet open: the sheet's");
  eq(vMatch(vWords("tick the first task"), 0).cmd.say, "tick {*}", "and “tick the first task” is the sheet's while it is open");
  vt.cmd.fn(vt.arg); await settle(1);
  eq(J(tg.map(function (b) { return b.getAttribute("aria-pressed"); })), J(["false", "true"]), "“tick b” lit it");
  ok(!$("#dlg .tplchs").classList.contains("bad"), "and the red edge went");
  var va = vMatch(vWords("tick a"), 0); va.cmd.fn(va.arg);
  var vn = vMatch(vWords("untick a"), 0);
  eq(vn && vn.cmd.say, "untick {*}", "“untick a” is its order");
  vn.cmd.fn(vn.arg); va.cmd.fn(va.arg); await settle(1);
  eq($("#tplIn0").value, "a, b", "the field: the lit ones, in the row's order");
  $("#tplOk").click(); await settle(3);
  ok($("#dlg").classList.contains("tplsave"), "Fill: the check sheet");
  eq($$("#tplRows .tplrow").length, 4, "a row per write of every pass");
  eq($("#tplSave").textContent, "Save 4", "Save 4");
  var n0 = DB.length;
  $("#tplSave").click(); await settle(6);
  eq(DB.length, n0 + 2, "two made");
  eq(J([A, B].map(function (x) { return DB.filter(function (r) { return r.id === x.id; })[0].end_date !== ""; })), J([true, true]), "both closed");
  has($("#toast").textContent, "2 changed, 2 made", "one toast for the run");
  tplUndo(); await settle(6);
  eq(J([A, B].map(function (x) { return DB.filter(function (r) { return r.id === x.id; })[0].end_date; })), J(["", ""]), "one Undo: both put back");
  has($("#toast").textContent, "2 put back, 2 deleted", "and both made deleted");
  ok(!vMatch(vWords("tick b"), 0) || vMatch(vWords("tick b"), 0).cmd.say !== "tick {*}", "no sheet: “tick” is not the sheet's");
  eq(vMatch(vWords("tick the first task"), 0).cmd.say, "tick the first task", "and the task board has its order back");

  // a Secret template's passes: Secret entries made, a plain row's change refused per pass
  var keyWas = cls.key;
  TP.classification = CLS_SECRET; TP.sealed = "zzw3"; cls.plain.set("zzw3", { content: TP.content, title: TP.title });
  cls.key = keyWas || {};
  st.bodyGen++;
  try {
    var RX = rowsOf(TP, new Map([["who", ["a", "b"]]]));
    eq(J(RX.rows.map(function (r) { return r.type === "make" ? Number(r.e.classification) === CLS_SECRET : r.err; })),
       J(["a Secret template changes Secret entries only", "a Secret template changes Secret entries only", true, true]),
       "a Secret template's passes: each made Secret, each plain row refused");
  } finally {
    TP.classification = 0; delete TP.sealed; cls.plain.delete("zzw3");
    cls.key = keyWas;
    st.bodyGen++;
  }
  closeOv(); closeEditor(); setClean();
  made.reverse().forEach(unplant);
  await settle(3);
}
