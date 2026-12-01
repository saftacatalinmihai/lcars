/* ===================== the date grammar (dateGrammar) =====================
   The table of phrases, appended to the behaviour bundle after tests.js (gen.py)
   and run where the page's script is loaded: every path reads a date through
   this one function (docs/design/date-grammar.md). `now` is passed in, so no
   row depends on the day the suite runs. Each row: the text, what the phrase's
   words are, and the due as "YYYY-MM-DD HH:MM" ("YYYY-MM-DD" all day).        */
(function () {
  // Saturday 7 November 2026, 10:30
  var NOW = new Date(2026, 10, 7, 10, 30, 0);
  var show = function (g) {
    return g.allDay ? isoDay(g.due) : isoDay(g.due) + " " + pad2(g.due.getHours()) + ":" + pad2(g.due.getMinutes());
  };
  var FOUND = [
    // the day words
    ["Call Bob today", "today", "2026-11-07"],
    ["Call Bob tomorrow", "tomorrow", "2026-11-08"],
    ["Pay rent TOMORROW", "TOMORROW", "2026-11-08"],
    ["Ring Ana tonight", "tonight", "2026-11-07 18:00"],
    ["Ring Ana this evening", "this evening", "2026-11-07 18:00"],
    ["Ring Ana tonight at 9", "tonight at 9", "2026-11-07 21:00"],
    ["Walk this morning", "this morning", "2026-11-07 09:00"],
    // weekdays: 7 Nov is a Saturday; next is the coming one and never today
    ["Report Thursday", "Thursday", "2026-11-12"],
    ["Report next Thursday", "next Thursday", "2026-11-12"],
    ["Report on Thu", "on Thu", "2026-11-12"],
    ["Report by friday", "by friday", "2026-11-13"],
    ["Report next Saturday", "next Saturday", "2026-11-14"],
    ["Report this Saturday", "this Saturday", "2026-11-07"],
    ["Report on Saturday", "on Saturday", "2026-11-14"],
    ["Report next sat", "next sat", "2026-11-14"],
    ["Clean Sunday", "Sunday", "2026-11-08"],
    ["Gym tues", "tues", "2026-11-10"],
    // in n units
    ["Renew in 3 days", "in 3 days", "2026-11-10"],
    ["Renew in 2 weeks", "in 2 weeks", "2026-11-21"],
    ["Renew in an hour", "in an hour", "2026-11-07 11:30"],
    ["Renew in 20 minutes", "in 20 minutes", "2026-11-07 10:50"],
    ["Renew in three days", "in three days", "2026-11-10"],
    ["Renew in a week", "in a week", "2026-11-14"],
    ["Renew in 3 months", "in 3 months", "2027-02-07"],
    ["Renew in 3 days at 9", "in 3 days at 9", "2026-11-10 09:00"],
    // the end of things
    ["Invoices end of month", "end of month", "2026-11-30"],
    ["Invoices by the end of the month", "by the end of the month", "2026-11-30"],
    ["Invoices end of week", "end of week", "2026-11-08"],
    ["Invoices end of this week", "end of this week", "2026-11-08"],
    // a day and month, both orders
    ["Visa 12 Nov", "12 Nov", "2026-11-12"],
    ["Visa Nov 12", "Nov 12", "2026-11-12"],
    ["Visa 12th of November", "12th of November", "2026-11-12"],
    ["Visa November 12th", "November 12th", "2026-11-12"],
    ["Visa the 12th of November", "the 12th of November", "2026-11-12"],
    ["Visa 7 Nov", "7 Nov", "2026-11-07"],                  // today's date is today, not next year's
    ["Visa 6 Nov", "6 Nov", "2027-11-06"],                  // a day gone is next year's
    ["Visa 3 Jan", "3 Jan", "2027-01-03"],
    ["Visa 12 Nov 2027", "12 Nov 2027", "2027-11-12"],
    ["Visa Nov 12, 2027", "Nov 12, 2027", "2027-11-12"],
    ["Visa 29 Feb", "29 Feb", "2028-02-29"],                // the next one there is
    // numbers: day first when both could be, the other way when only that can
    ["Visa 7/11", "7/11", "2026-11-07"],
    ["Visa 11/7", "11/7", "2027-07-11"],
    ["Visa 25/12", "25/12", "2026-12-25"],
    ["Visa 12/25", "12/25", "2026-12-25"],
    ["Visa 12/11", "12/11", "2026-11-12"],
    ["Visa 7/11/2027", "7/11/2027", "2027-11-07"],
    ["Visa 7/11/27", "7/11/27", "2027-11-07"],
    // a time, alone: the next time the clock says it
    ["Stand-up at 11", "at 11", "2026-11-07 11:00"],
    ["Stand-up at 9", "at 9", "2026-11-08 09:00"],
    ["Stand-up 9:30", "9:30", "2026-11-08 09:30"],
    ["Stand-up 17:45", "17:45", "2026-11-07 17:45"],
    ["Stand-up 5 pm", "5 pm", "2026-11-07 17:00"],
    ["Stand-up 5pm", "5pm", "2026-11-07 17:00"],
    ["Stand-up 5 p.m.", "5 p.m.", "2026-11-07 17:00"],
    ["Stand-up 12 am", "12 am", "2026-11-08 00:00"],
    ["Stand-up at 12 pm", "at 12 pm", "2026-11-07 12:00"],
    ["Stand-up at nine thirty", "at nine thirty", "2026-11-08 09:30"],
    ["Stand-up at nine oh five", "at nine oh five", "2026-11-08 09:05"],
    ["Stand-up at 9.30", "at 9.30", "2026-11-08 09:30"],
    ["Stand-up at 830", "at 830", "2026-11-08 08:30"],
    ["Stand-up five o'clock", "five o'clock", "2026-11-08 05:00"],
    ["Lunch at noon", "at noon", "2026-11-07 12:00"],
    ["Lunch noon", "noon", "2026-11-07 12:00"],
    ["Walk in the evening", "in the evening", "2026-11-07 18:00"],
    ["Walk in the morning", "in the morning", "2026-11-08 09:00"],
    // a time after the day, a time before it
    ["Ring Thursday evening", "Thursday evening", "2026-11-12 18:00"],
    ["Ring tomorrow morning", "tomorrow morning", "2026-11-08 09:00"],
    ["Ring tomorrow noon", "tomorrow noon", "2026-11-08 12:00"],
    ["Ring tomorrow afternoon", "tomorrow afternoon", "2026-11-08 15:00"],
    ["Ring tomorrow at 9", "tomorrow at 9", "2026-11-08 09:00"],
    ["Ring tomorrow 9:30", "tomorrow 9:30", "2026-11-08 09:30"],
    ["Ring friday at 5 pm", "friday at 5 pm", "2026-11-13 17:00"],
    ["Ring friday, 5 pm", "friday, 5 pm", "2026-11-13 17:00"],
    ["Ring at 9 tomorrow", "at 9 tomorrow", "2026-11-08 09:00"],
    ["Ring 5 pm tomorrow", "5 pm tomorrow", "2026-11-08 17:00"],
    ["Ring at 9 on Thursday", "at 9 on Thursday", "2026-11-12 09:00"],
    ["Ring 9:30 friday", "9:30 friday", "2026-11-13 09:30"],
    ["Ring evening on Friday", "evening on Friday", "2026-11-13 18:00"],
    ["Ring at 9 tonight", "at 9 tonight", "2026-11-07 21:00"],
    ["Ring tomorrow evening at 7", "tomorrow evening at 7", "2026-11-08 19:00"],
    ["Ring 12 Nov at 18:00", "12 Nov at 18:00", "2026-11-12 18:00"],
    ["Ring at 18:00 on 12 Nov", "at 18:00 on 12 Nov", "2026-11-12 18:00"],
    ["Ring at 20 Nov", "at 20 Nov", "2026-11-20"],          // not 20:00
    ["Ring sat at 9", "sat at 9", "2026-11-14 09:00"],
    // which phrase, of two
    ["Report for 7 Nov due Friday", "due Friday", "2026-11-13"],
    ["Friday: ring Bob tomorrow at 9", "tomorrow at 9", "2026-11-08 09:00"],
  ];
  FOUND.forEach(function (r) {
    var g = dateGrammar(r[0], NOW);
    if (!g) { ok(false, "'" + r[0] + "' found a date"); return; }
    eq(g.words, r[1], "'" + r[0] + "': the words");
    eq(r[0].slice(g.start, g.end), g.words, "'" + r[0] + "': start and end are the words");
    eq(show(g), r[2], "'" + r[0] + "': the due");
    eq(g.allDay, r[2].length === 10, "'" + r[0] + "': all day or not");
    eq(g.time, r[2].length === 10 ? "" : r[2].slice(11), "'" + r[0] + "': the time");
  });

  // what a typed title holds and is no date
  [
    "Buy 3 apples", "Read chapter 12", "Good morning team", "One point at one", "Look at two things",
    "Sat on a bench", "In the sun", "the end of the affair", "March on", "May be",
    "In 3 rounds", "Support 24/7", "Version 1.2.3", "10% of 9", "#friday notes", "see [[Friday review]]",
    "`tomorrow` in code", "https://example.com/today/7/11", "31/02", "45/12", "Q3 numbers", "at 25",
    "25:00", "to-day", "", "next", "next week's", "whenever",
  ].forEach(function (t) { eq(dateGrammar(t, NOW), null, "'" + t + "' holds no date"); });

  // a day that comes and goes: next is never today, on any day of the week
  for (var k = 0; k < 7; k++) {
    var day = new Date(2026, 10, 8 + k, 8, 0, 0);
    var name = WDFULL[day.getDay()];
    eq(dateGrammar("next " + name, day).due.getDate(), day.getDate() + 7, "'next " + name + "' said on one is a week on");
    eq(dateGrammar(name, day).due.getDate(), day.getDate() + 7, "'" + name + "' said on one is a week on, as it always was");
    eq(dateGrammar("this " + name, day).due.getDate(), day.getDate(), "'this " + name + "' said on one is today");
  }
  // the calendar's edges
  eq(show(dateGrammar("in 1 month", new Date(2027, 0, 31, 9))), "2027-02-28", "31 Jan and a month is the last of February");
  eq(show(dateGrammar("end of month", new Date(2028, 1, 3, 9))), "2028-02-29", "a leap February's end");
  eq(show(dateGrammar("tomorrow", new Date(2026, 11, 31, 9))), "2027-01-01", "tomorrow across a year");
  eq(show(dateGrammar("end of week", new Date(2026, 10, 8, 9))), "2026-11-08", "the week's end, on its Sunday, is today");
  eq(show(dateGrammar("tonight", new Date(2026, 10, 7, 20, 10))), "2026-11-07 21:00", "tonight after six is the next hour");
  eq(show(dateGrammar("tonight", new Date(2026, 10, 7, 23, 40))), "2026-11-07 23:00", "and stays tonight");

  // the reject: the same words, in any case, are not read again; others are
  var rej = dateGrammar("Ring Bob Friday, plan Monday", NOW);
  eq(rej.words, "Friday", "the first of two");
  var next = dateGrammar("Ring Bob Friday, plan Monday", NOW, { skip: [rej.words] });
  eq(next.words, "Monday", "refused, the next phrase is offered");
  eq(dateGrammar("Ring Bob FRIDAY", NOW, { skip: ["friday"] }), null, "refused words stay refused in another case");
  eq(dateGrammar("Ring Friday at 5 pm", NOW, { skip: ["Friday at 5"] }), null, "a phrase that grows from refused words is not offered");
  eq(dateGrammar("Ring Friday Monday", NOW, { skip: ["Friday", "Monday"] }), null, "every refused one is left");

  // a time alone beside refused words is not a reading of its own
  eq(dateGrammar("Call Bob on Friday at 9", NOW, { skip: ["on Friday"] }), null, "a time typed on after seen words");
  eq(dateGrammar("Call at 9 tomorrow", NOW, { skip: ["tomorrow"] }), null, "or before them");
  eq(dateGrammar("Call Bob tomorrow, then Friday at 9", NOW, { skip: ["tomorrow"] }).words, "Friday at 9", "a day of its own still is");

  // prose
  eq(dateGrammar("Check if one may renew", NOW), null, "a number word and may");
  eq(dateGrammar("May one ask", NOW), null, "the other way round");
  eq(dateGrammar("Buy 1/2 kg", NOW), null, "a fraction");
  eq(show(dateGrammar("Pay by 1/2", NOW)), "2027-02-01", "a lead makes it a day");
  eq(dateGrammar("Sell at 500", NOW), null, "round hundreds after an at");
  eq(show(dateGrammar("Sell Friday at 1700", NOW)), "2026-11-13 17:00", "with a day they are a time");
  eq(show(dateGrammar("Sell at 830", NOW)), "2026-11-08 08:30", "and minutes make one");

  // the spoken path is this grammar too, with the whole tail the phrase
  var sp = function (t) { var d = cdavSpoken(t, NOW); return d && isoDay(d) + " " + pad2(d.getHours()) + ":" + pad2(d.getMinutes()); };
  eq(sp("tomorrow at 9 30"), "2026-11-08 09:30", "spoken: digits apart");
  eq(sp("tomorrow at nine thirty"), "2026-11-08 09:30", "spoken: words");
  eq(sp("monday at 830"), "2026-11-09 08:30", "spoken: digits run together");
  eq(sp("friday at 5 pm"), "2026-11-13 17:00", "spoken: a meridiem");
  eq(sp("friday 5 p.m."), "2026-11-13 17:00", "spoken: no at");
  eq(sp("nine"), "2026-11-08 09:00", "spoken: a bare number, the order says it is a time");
  eq(sp("nine thirty"), "2026-11-08 09:30", "spoken: nine thirty alone");
  eq(sp("twenty thirty"), "2026-11-07 20:30", "spoken: twenty thirty");
  eq(sp("nine oh five"), "2026-11-08 09:05", "spoken: nine oh five");
  eq(sp("twenty one fifteen"), "2026-11-07 21:15", "spoken: twenty one fifteen");
  eq(sp("evening"), "2026-11-07 18:00", "spoken: evening alone");
  eq(sp("next thursday"), "2026-11-12 00:00", "spoken: a day alone");
  eq(sp("november seventh"), "2026-11-07 00:00", "spoken: an ordinal");
  eq(sp("the twenty first of november"), "2026-11-21 00:00", "spoken: twenty first");
  eq(sp("thursday please"), "2026-11-12 00:00", "spoken: a filler is left over");
  eq(sp("whenever"), null, "spoken: no date");
  eq(sp("tomorrow or so"), null, "spoken: words left over are no order");
  eq(cdavHeard("tomorrow", NOW).allDay, true, "spoken: a day alone is all day");

  // spoken and typed agree on the clock
  ["nine thirty", "9:30", "nine oh five", "5 pm", "twenty thirty"].forEach(function (c) {
    var typed = dateGrammar("Ring tomorrow at " + c, NOW), said = cdavHeard("tomorrow at " + c, NOW);
    eq(typed.time, said.time, "'" + c + "' reads the same typed and said");
  });

  // on the lines: DUE, and DTSTART only if there is none or it would be late
  var due = cdavHeard("12 nov at 18:00", NOW), day1 = cdavHeard("12 nov", NOW), L = [];
  cdavDueLines(L, due);
  ok(cdavGet(L, "DUE") && cdavGet(L, "DTSTART"), "the due brings a start when there is none");
  eq(cdavGet(L, "DUE").value, cdavDateVal(due.due, false).value, "a timed one is a date-time");
  L = ["DTSTART:20261101T080000Z"];
  cdavDueLines(L, day1);
  eq(cdavGet(L, "DTSTART").value, "20261101T080000Z", "a start of its own stays");
  has(L.join("\n"), "DUE;VALUE=DATE:20261112", "an all-day one is a DATE");
  L = ["DTSTART:20270101T080000Z"];
  cdavDueLines(L, day1);
  has(L.join("\n"), "DTSTART;VALUE=DATE:20261112", "a start after the due comes back to it");
  console.log("\nsection dates: the grammar's table run (" + FOUND.length + " phrases)");
})();
