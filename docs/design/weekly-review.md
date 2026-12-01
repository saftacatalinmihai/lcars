# The weekly review

Status: **built** (2026-11-07, Lieutenant Sato). The captain's order of
2026-11-07, from the note-app research: round 1, item 3 (report #19853, its
text #19844), and round 2's "Suggested order" (#21868). Round 2 has the review
read review intervals and a task's history once they exist; neither does, so
this one reads neither.

## 1. The role

`crew/review.md`, a scheduled role like any: `crew.py install` gives it a timer,
each run posts one `crew_review` entry through the runner, and it declares no
`writes:`. Sonnet, `budget: 0.40`, verbs `today review get list`.

**Sunday 21:00 in the captain's zone.** After the counselor's 07:00, so the
week is whole; late enough that the day's tasks are ticked; before the yeoman's
23:12 pass and 20 minutes clear of every other run. The linker has not yet been
over Sunday's entries, so that day's topics count only the links already typed.

**Its name is "Review", not "Yeoman".** The title's first word is who signs a
note thread (`role_name`), and `@yeoman` is already the hands-on role: a second
Yeoman in the threads could not be told from the first.

**One new read verb, `review`.** The order's list (`stats`, `weekstats`, `agenda`,
`onthisday`) cannot give it all: `stats` has no topics or people (the page's
Statistics clusters vectors in the browser), `agenda` is one day and `onthisday`
one date. `review [day]` prints the week's facts on one page, about 10 KB, so a
run is a turn or two (crew_tool.py's rule: arithmetic in Python, not in a model).
No argument is the week ending on the last Sunday, today on a Sunday.

- **Tasks done** are grouped by `last_modified_at_utc`: the journal has no
  moment a task was ticked, so a task edited after it was done lands on the
  day of the edit. Round 2's task history would fix this.
- **Tasks** are the task role's kinds without the crew's and Number One's lists.
- **Still open** shows a planned task by `start_date`, which is what the planner moves.
- **Counters** are `week_numbers` on the captain's own rows (no crew rows, reports
  or releases), this week and the one before. The captain's sleep and bedtimes
  are left out: they are the counselor's.
- **Topics and people** count entries linking a page that exists, under the
  page's own title; a person page is a person. Not vectors, so no clusters.
- **Echoes** are the same Monday to Sunday 52, 104 and 156 weeks back, four
  rows a year, the longest first; the model picks two or three.
- **What stalled** is open tasks past their date, the count of old undated
  ones, and pages linked from two or more entries in the four weeks before and
  from none this week.

The title is the agent's alone: `dated: no` in the front matter drops the
runner's " · <day>". A week with none of the captain's own entries is one line.
A failed run posts as every role's does, titled "... · failed".

**Secret.** The server gives a limited login a Secret row's placeholder, with
no text and no envelope (`lcars_http.h`, the row writer), so a Secret entry's
words never reach any role. `review` also leaves those rows out of every
list (`readable`), so it cites nothing it cannot read; a `get` of one shows the
placeholder. Note that the verb's counters count only rows it can read.

## 2. Previous and next

No kind had a previous and next, so these are the review's: `reviewNavPaint`, a
row under the reader's meta line, the nearest `crew_review` entries by when
each was written, a failed run's report passed over. The voice has "show the
weekly review" ("last week's review"), "previous review" and "next review",
and the palette has the same rows. A general previous/next of a kind is a small
step from here if another kind wants it.

**"Review the week now" is left out.** No route runs a role on demand; roles run
only from timers or `crew.py run` on the box. It would need a `POST` in
`lcars_engineer.h` (owner only, a role allowlist, one at a time) starting
`systemctl --user start lcars-crew@review.service`, and a pending mark on the
page until the entry lands.

## 3. The captain's answers

By typing after the three prompts, or by a line `@review ...` in the entry. No
new write path. Notes were never read from `crew_*` kinds, so a role's quoted
`@yeoman` could not start a turn; `ANSWERED_REPORTS` in crew_notes.py opens one
door, for the watcher's finding of notes only: `crew_review` takes `@review`
and no other role. `eligible()`, which the write path also asks, is unchanged,
so a note turn still cannot change a crew entry, and the review's answer sits
in the note's thread. The prompt forbids a line starting `@` in its own report.

## 4. Later slices, not built

**The month.** `crew/review-monthly.md`, posting `crew_review` too or a
`crew_review_month` of its own (the second keeps the weekly links clean), on the
1st at an evening hour, with a `review --month YYYY-MM` over the same functions.
Its body is the four or five weeks' numbers side by side, tasks done per week,
top topics and people, and what the captain wrote after Wins, Distractions and
Lessons in those weeks' reviews, read from the entries and quoted, never
summarised into a judgement. Its three prompts become one: what to carry on.

**The year.** One run on 1 January, a heavier budget, reading the twelve months'
entries rather than the journal: entries and words per month, the most prolific
day, Nth-entry milestones, the longest run of days written, echoes between
years. Round 1 notes that no app ships this. It is opt-in like the rest, and
reads Secret rows as the rest do, as nothing. Weekly goals per kind (round 1's
"counters against a goal") would be an entry the role reads, not a file; nobody
has set one yet, so the review compares with the week before.
