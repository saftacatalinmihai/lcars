# Templates that call templates - design

Status: **built, the program done** (2026-11-10): slice 1, `use::` in a
template's header (`tplChain`, `tplUseChip`, `tplWikiRank`); slice 2,
`{=use(...)}` as a button in any entry (`varUse`, `varUseTap`); slice 3,
`use()` in a template's body (`tplUseText`). Left on his word: a one-tap
save with Undo, and following a rename. Chief
O'Brien, 2026-11-10, on the captain's order through Number One. The captain
took every recommendation of section 9 (ask #24372).
It builds on docs/design/variables.md, section 7 (templates with inputs,
built 0.392.0 to 0.395.1) and section 8 (where it computes).

The captain's words: "templates work kind of like functions in a
programming language. they have inputs that user can pick when creating
from template. i want to also be able to call a template directly from an
entry by directly giving it some inputs . so i can have a template with many
inputs, then another template that partially fills some of them and still
gets some from user or even fills all of them in. so a template can call
another template with inputs is the idea"

The case that prompted it, in made-up kinds: one combined template, **Walk
or run**,

```
input:: k choice(walk|ana_walk|bo_walk) "Kind" = walk
input:: which choice(start|end) "Start or end" = start
input:: when time "When" = now
kind:: {=k}
start:: {=if(which == "start", when)}
end:: {=if(which == "end", when)}

{=which} {=when}
```

and beside it six one-purpose copies (each kind, start or end), each its
own text to keep in step. With calls, each copy is one line:

```
use:: [[Walk or run]], k: bo_walk, which: start
```

Using it asks only **When**, in the combined template's own sheet; a copy
that fixes `when: now` too asks nothing and opens the draft at once.

## 1. The readings of "call", and the order

| reading | what it is | verdict |
|---|---|---|
| **(a) a template uses another** | a template's header names another and fixes some of its inputs; using it asks only the rest, in the callee's sheet with its labels and defaults; all fixed: no sheet, straight to the draft | **first**: it is his example, and the whole mechanism (the chain, the merge, the checks) |
| **(b) a call from any entry** | a marker in an ordinary entry draws a button in the reader; a tap starts the template with the given inputs: the sheet for the rest, or the draft | **next**: the same call written as a marker, so it is (a)'s code plus one value type and a pill |
| (c) a body includes another's text | inside a template being filled, the same marker writes the callee's filled body in place | **falls out of (b)** at fill time (every marker resolves at fill, variables.md 7); a third, small slice |

**Recommended: (a), then (b), then (c), the order Number One proposed.**
One syntax serves all three (section 2): the header line's value *is* the
marker's argument list, so the captain learns one shape.

## 2. The syntax

### The counts

The live journal, 2026-11-10, read only through the crew login
(`crew_tool.py list --content --json`, paged; 20,446 rows). "The captain's"
(5,074) leaves out the crew's (`crew_*`), Number One's (`no1_*`,
`task_no1`, `task_crew`), releases, reports, settings, patches and recipes;
"imports" (1,818) are the Logseq, Capacities and NotePlan rows (`page`,
`logseq_journal`, `capacities_journal`, `noteplan_journal`).

| candidate | all rows | the captain's | imports |
|---|---|---|---|
| **`use::`** at a line's start | **0** | **0** | 0 |
| `from::`, `base::`, `call::`, `calls::`, `extends::`, `tpl::`, `with::`, `fill::`, `like::`, `inherit::`, `parent::` | 0 each | 0 each | 0 each |
| `template::` | 3 in 1 | 0 | 3 in 1 (a Logseq page) |
| **`{=use(`** | **0** | **0** | 0 |
| `{=call(`, `{=tpl(`, `{=template(`, `{=fill(`, `{=run(`, `{=button(` | 0 each | 0 each | 0 each |
| `{=` at all | 482 in 133 | 13 in 3 (his 2 templates, 1 log) | 0 |
| `[[…]].x` (the language's member read) | 25 in 22 | 0 | 0 |
| `[[…]] with` | 12 in 12 | 6 in 6 (prose: "lunch with") | 6 in 6 |

There are 4 templates in the journal; none has a line any candidate
matches. Old entries cannot start to mean something new: a header line
means something only in a template's header (`tplParse`), and a marker only
inside `{=` ... `}`, which none of his text holds outside the two
templates.

### The header line: `use::`

**Recommended: `use:: [[Walk or run]], k: bo_walk, which: start`.**

- **`use::`**: no collision, three letters, all on the phone's first
  keyboard page, and it reads as what it does ("use Walk or run with
  bo_walk and start"). `from::` is as rare but the page already says "NEW ·
  from template ..." for the template a draft came from, which a wrapper's
  draft still says; `call::` and `extends::` are a programmer's words, and
  `extends::` is long to thumb.
- **One per template.** A second `use::` line is a header error ("line 3: a
  template uses one other: [[Walk or run]] already"). Several callees at
  once would need a rule for whose kind, title and body win; nesting
  (section 3) covers "A built on B built on C".
- **The callee by `[[title]]`**, as the language reads a page
  (`[[Page]].price`), found by `byTitle` (its aliases too); or by `#id`
  (`use:: #24310, k: walk`), as `#123.price`. The editor's autocomplete
  after `use:: [[` offers only templates. A rename is not followed, as no
  `[[link]]` is followed today: the caller says `not found: [[Walk or
  run]]` (below) until the line is fixed or the callee given the old name in
  `aliases::`. `#id` survives a rename but says nothing to a reader; the
  title is what he will type. (Choice 2.)
- **Values as `q()` takes them**: `name: value`, comma-separated, the parser's
  existing `named` arguments. Not `k = walk`: inside a marker a single `=` is
  a comparison (`which = start` is `which == start`), so (b)'s marker could
  not use it, and one shape for both is the point.
- **A value** is, by `q()`'s rule for `kind:`, **a bare word is the word**:
  `k: bo_walk`, `which: start`, `when: now`. Quotes for text with spaces or
  commas (`note: "after lunch"`, curly quotes welcome). Anything else is an
  expression worked out at use in the caller's scope, where its own inputs
  are read first: `when: when2`, `which: if(late, "end", "start")`,
  `amount: price * 2`. One exception, so a caller can hand on what it asks:
  **a bare word that names one of the caller's own inputs is that input**
  (the caller wrote both lines; it is in sight).
- **(b)'s marker**: the same list inside `use(...)`, with an optional label:

  ```
  {=use([[Walk or run]] as "Bo's walk starts", k: bo_walk, which: start)}
  ```

  `use` is not in `VAR_FNS` or `VAR_FORMS` (`q`, `latest`, `table`, `list`);
  `as "..."` is the parser's table-heading form, here on the first argument.
  With no label the button says the callee and the values: **▸ Walk or run ·
  bo_walk, start**.

## 3. The semantics

### Building the sheet

At each use the page reads the chain - the template, the one it uses, and
on down - and merges it into one parsed template (`tplParse`'s shape:
inputs, setters, lines, body), callee first, each caller over it:

- **Fixed inputs are hidden.** An input given by `use::` is not in the
  sheet; its value is the given one, checked by the callee's own rules
  (`tplValue`).
- **A new default, still asked**: the caller's own `input::` of the same
  name replaces the callee's in its place in the sheet: its label, default
  and choices. No new syntax. `input:: k choice(ana_walk|bo_walk) "Who" =
  bo_walk` over the combined one asks only those two. Its type must be the
  callee's, and a choice's options among the callee's: else a header error
  ("line 2: k: the combined template has no choice ana_run").
- **The caller's other inputs** come after the callee's, in its order; they
  are its own, readable by its setters, its body and its `use::` values.
- **All fixed**: no sheet. `useTemplate` goes straight to `tplOpen`, as a
  template with no inputs does today.

### The fill

- **One scope**: the draft's (variables.md 7), with `sc.inp` the given
  values and the sheet's, together.
- **Setters**: the caller's beat the callee's of the same name (`title::`
  over `title::`), the rest come from the callee. A caller with no
  `kind::` writes the callee's kind (`{=k}` worked out with `k` fixed).
- **Other `key::` lines**: both copied, the caller's winning a name.
- **The body**: a caller with no text of its own fills the callee's body; a
  caller with text fills its own instead. What is in the caller is what it
  writes, with no hidden merge; to keep the callee's words as well, write
  them, or (slice 3) `{=use([[Walk or run]])}` in the body. (Choice 4.)
- **`{cursor}`, the `{date}` family, `\{=`**: as today, over the merged text.

### What is said, where

Every fault is a header error, in the sheet that already says "this
template's header cannot be read" with **Edit the template** (`openTplSheet`
with `P.errs`), naming the line of the template it is in, and in the
template's own reader as the `use::` line's chip, red-edged. The words are
the language's own:

| fault | said |
|---|---|
| no such template | `line 1: not found: [[Walk or run]]` |
| a row that is not a template | `line 1: not a template: [[Walk or run]]` |
| a deleted one | `not found` (byTitle gives a deleted row only when nothing else has the name; a deleted callee is refused all the same) |
| an input it lacks | `line 1: Walk or run has no input whch: k, which, when` (as `q has no x`) |
| a value of the wrong shape | `line 1: which: one of start, end` (tplValue's own shape) |
| given twice | `line 1: which is given twice` |
| a cycle | `a cycle: Bo's walk → Walk or run → Bo's walk` |
| too deep | `too deep: templates use others 8 deep at most` |
| a callee's own header broken | its error, prefixed by its name: `Walk or run, line 3: ...` |

**Depth 8**: deeper than anyone writes, low enough that a mistake says so
at once. A cycle is caught by the titles on the way down.

### Read at each use

The callee is read when the caller is used, never copied into it: change
the combined template and every caller follows. That is the point of the
captain's "functions"; a caller that must not move is a copy (Duplicate),
as today. The sheet's subtitle says the chain, so it is never a surprise:
"a new entry from Bo's walk → Walk or run · nothing is saved until you save
it".

## 4. His standing shapes

- **Values in sight**: a pick is an explicit `choice(a|b|c)`, never a
  mapping worked out from a name; a call's fixed values are written on its
  line (`k: bo_walk`), and its button says them when it has no label.
- **Choices as buttons**, the default lit (0.395.0): a caller's same-named
  input keeps that, narrowed to its own choices.
- **Nothing saved without his tap**: a fully fixed call still opens the
  draft in the editor, "not saved yet", as every template does.
- **A one-tap save for (b)** is an option, off unless he picks it (choice
  6): `save: yes` in the marker would save at the tap and toast "Bo's walk
  starts · saved 14:02 · Undo", the stamp shown so a wrong "now" is seen.

## 5. Secret

The rules of variables.md 7 (`tplKeepSecret`, `tplLocked`), over the chain:

- **A Secret template anywhere in the chain makes the draft Secret**, its
  chip locked on (`st.newTok.tplSecret`) and the fill in a Secret scope:
  the Secret words of a callee are in the draft.
- **A locked vault locks the chain**: if any template in it is Secret and
  locked, `tplLocked`'s toast with Unlock, no sheet, nothing read of it;
  Fill asks again.
- **A plain entry's `use()` of a Secret template shows nothing of the
  callee while locked**: the button carries only the caller's own words
  (its label, or the `[[title]]` or `#id` it wrote), marked locked, with no
  input name, label, choice or title read from the row; a tap is the Unlock
  toast. Unlocked, the tap opens the sheet and a Secret draft. The plain
  entry's cache (`varCache`) holds no value of the callee's (it is dropped
  when the vault locks, and the button's value is the caller's text only).
- **The leak test** (classified.py's scan, slice 2): a Secret Walk or run
  with a distinctive label and option, a plain entry calling it, the vault
  locked; the reader's HTML, the button's attributes, the toast, every
  request, localStorage and IndexedDB hold none of the callee's title,
  labels, input names or options.

## 6. Per surface

| surface | shows | why |
|---|---|---|
| a template's reader | the `use::` line as a chip: **uses** [[Walk or run]] (a link) **· k: bo_walk, which: start**; red-edged with the error when it cannot be read | it is a template's raw view (`varRawChip`): nothing worked out but whether the line reads |
| an entry's reader (b) | the button, `.pill`-sized (44px, targets.py) | the page's reader is where markers compute |
| a template's reader (b in a template) | the marker raw, as every marker there | it fills at use (c) |
| the editor | raw; after `use:: [[` the autocomplete lists templates only; after `{=use([[` the same | the source |
| the picker (N), "new from template {*}" | a wrapper is a template: listed and said by its own name. Its kind, for the picker's order (`tplKindOf`), is read through the chain when no `kind::` of its own | nothing new to learn |
| the list, search, the palette | raw | variables.md 8 |
| read aloud | the button as its label, "button: Bo's walk starts" | it reads what the reader shows |
| the MCP, lcars-cli, `/dump`, the crew, the deck | raw | no evaluator there (variables.md 8); the deck's reader is its own |

## 7. Voice

- **Using a wrapper**: nothing new; "new from template bo's walk" opens it
  (`tplSaid`, by its title), its sheet or its draft.
- **A button in an entry (b)**: **"press {*}"**, alias "tap {*}", matched
  against the open entry's `use()` buttons by their shown label (whole,
  then prefix, then inside, `tplByName`'s order), the same function the tap
  calls; none: "no button called ... in this entry". Checked with `vMatch`:
  "use {*}" would fight "use the template {*}", "use the theme {*}" and "use
  the suggestions"; "press" is in no order today. A palette row "Press a
  button in this entry" lists them.
- **(c)** has no control.

## 8. Slices

1. **(a) `use::`** (about 30 minutes of build). **Built 2026-11-10.** As
   built: a fixed value that is an expression, or a caller's input handed
   down, is checked by the callee's rule at Fill (a fault then said in the
   draft's toast, as a marker left as written is); a word or quoted text is
   checked when the chain is read, in the sheet. `tplParse` reads `use::`;
   a new `tplChain(t)` reads the chain (depth, cycle, missing, not a
   template, each callee's own errors) and merges (section 3);
   `useTemplate`, `openTplSheet` and `tplDraft` take the merged one; the
   sheet's subtitle names the chain; Secret over the chain; the template's
   reader chips the line; autocomplete after `use:: [[`. Tests, in
   `test/vars.js` (QuickJS, made-up kinds): a wrapper fixing `k` and
   `which` asks only `when`, and its draft is `bo_walk` with `start_date`
   at the time given; one fixing all three has no inputs and fills the draft;
   a same-named `input::` narrows `k` to two choices with its default;
   a wrong value, an input the callee lacks, a cycle `a → b → a`, a missing
   callee and depth 9, each said in its words; the caller's title over the
   callee's; a Secret callee makes a Secret draft. `test/tplsheet.py`: the
   wrapper's sheet at 390 and 1280 shows one field, **When**; the all-fixed
   wrapper opens the editor with no dialog; a cycle's sheet says it with
   Edit. The manual's "Templates with inputs" gets a paragraph and the
   example.
2. **(b) `{=use(...)}`** (about 30 minutes). **Built 2026-11-10.** As
   built: `varUseRead` reads the call (the template, its label, each value
   by use::'s rule, an expression worked out in the entry's scope) and
   hands it to `tplChain` as a stand-in caller whose header is only that
   `use::` line (`useArgs`, the values already read), so every fault is
   use::'s, said in the marker's place. The value `{t: "c", label, locked}`
   holds the caller's words only; the tap (`varUseTap`) reads the marker
   again from its source. "press" was already an alias of "answer {*}" (an
   engineer's question): it moved to "press {*}", which answers a question
   on an engineer's screen when one is open and the words are its key
   ("press two"), else presses the entry's button. In a template's body a
   `use()` was written as it stands until slice 3. Was: `VAR_FORMS.use` returning a
   call value, drawn by the reader as a button; the tap through
   `useTemplate` with the values fixed (`leaveEntry` first); "press {*}"
   and its palette row; read aloud. Tests: vars.js (the value, its label,
   errors as for `use::`); tplsheet.py (the button at 390 with touch, a tap
   to the sheet, a fully fixed one to the draft, 44px); classified.py's leak
   test (section 5); targets.py and axe.py see the button on the reader.
3. **(c) in a body** (about 15 minutes): at fill, `use()` writes the
   callee's filled body; an input neither given nor defaulted is "use needs
   when" (no second sheet mid-fill); the callee's setters set nothing.
   **Built 2026-11-10.** As built: `tplDraft` opens one fill-wide record,
   `tplUseFill` (the templates the fill is inside, a Secret callee met, a
   locked one); `varUse` hands its read to it beside the value, never in
   the value (the reader caches values); `tplMarkers`, in a body (`lit`)
   during a fill, calls `tplUseText`, which fills the callee by `tplDraft`
   with `text` set: its inputs from the values given and its own defaults,
   its setters and key:: lines dropped, its text alone, leading and
   trailing blank lines trimmed, written in place. An `as "label"` is
   ignored there; `\{=use(...)}` writes a button into the new entry, by
   the once-only rule. Kept as written, and said in the draft's toast: an
   input with no default ("use needs when"; a choice or a yes/no counts as
   needing one too, since there is no sheet to show its first option), a
   cycle across the whole fill (body uses and header chains together), past
   `TPL_USE_DEPTH` over the whole fill, any `use::` fault (not found, not a
   template), a body still loading; a callee's own faults prefixed by its
   name. A Secret callee makes the draft Secret (`secret` on the draft,
   read by `tplOpen`); a locked one stops the fill in `tplOpen` with
   `tplLocked`'s toast, nothing made and nothing of it read. A `use()` in a
   setter (`title:: {=use(...)}`) is still written as it stands. The
   caller's own markers are worked out in its own scope (Secret only if the
   caller is), the callee's in the callee's. Tests: vars.js
   (`varsTplBody`), classified_ui.py (a locked Secret callee in a plain
   template's body).
   vars.js cases.
4. **Later, on his word**: the one-tap save (choice 6); following a rename.

## 9. Open choices for the captain

1. Build (a) a template using another first, then (b) a button in any
   entry, then (c) a body including another's (recommended); or (b) first.
2. The header line `use:: [[Walk or run]], k: bo_walk, which: start`
   (recommended: no collision in 20,446 rows, short, the marker's own
   list); or `from::`, `call::`, `extends::`. The callee by `[[title]]`
   (recommended), or by `#id` only (survives a rename, says nothing).
3. Values `k: bo_walk` as `q()` takes them, a bare word the word and a
   caller's input name that input (recommended); or always quoted text.
4. A caller with text of its own writes its text, not the callee's
   (recommended: what is in sight is what it writes); or both, the caller's
   after the callee's.
5. A caller's `input::` of the same name gives a new default and narrows a
   choice, still asked (recommended); or a separate `default::` line.
6. A fully fixed call opens the draft for his Save (recommended); or, as an
   option off by default, `save: yes` saves at the tap with Undo and the
   time shown.
7. A plain entry may call a Secret template, showing only its own words
   while locked (recommended); or a plain entry's call to one is "not
   found", as a plain entry's read of a Secret global is.
8. The button's order "press {*}" (recommended), or "tap {*}" as the main
   phrase.
