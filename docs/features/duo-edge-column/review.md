# Review: the Duo's edge column, Back and New (round 1)

**Verdict: CHANGES REQUIRED**

| # | Severity (Blocker, High, Medium, Nit) | file:line | the failing scenario or measured break | suggested fix (code) |
|---|---|---|---|---|
| 1 | High | lcars-ui/index.html:4736 | AC-2 says New is drawn "only while its twin is reachable", and the selector misses states that cover the foot's New. **The clock screen** (`ambStart`, `body[data-amb="on"]`): `#amb` is fixed inset 0 at z 80 inside body, and `#bkcol` sits on `<html>` beside it, so New (and Back) stay drawn and live on the strip. A tap there never reaches `#amb`'s pointerdown, so `ambStop` does not run. `newEntry()` then opens an editor hidden under the clock screen, which stays up. **New's dial** (`body.fdon`): the scrim covers the console, and the foot's control is now the × that closes the dial, not New. The column's New stays live over it. **`#mlight`** has the same problem if it can be opened from the list. `col_twin`'s `TWINS` has none of these states, so the check cannot see the gap. Back under the clock screen was already like this before the branch. | `html.duocol:has(body[data-amb="on"]) #bkcol,` added to the first rule (Back too), and `html.duocol:has(body[data-pane="edit"],body[data-pick="on"],body[data-amb="on"],body.fdon,#ov.on) #bNewCol{visibility:hidden}`. Then add `("the clock screen", ["ambStart()"])` and `("New's dial", ["fdOpen()"])` to `TWINS` in duo.py (`drawn == hit` fails on both today). |
| 2 | High | lcars-ui/index.html:37089; lcars-ui/test/duo.py:1053 | AC-3: "a second tap before the first has landed SHALL do nothing more". After the first tap, New is hidden (the editor is up). A second tap on the strip lands on `<html>`. `colActed` is false for that touch, so its `touchend` goes through, and the browser's mousedown blurs the new entry's field, which on the phone drops the keyboard the first tap raised. The "two taps" check leaves out index 7 (the focus) for exactly this case: the defect is written into the check, not tested by it. | Swallow every touch that lands in the column, not only the one that acted. Nothing of the console lives there, so no tap or scroll of the console is lost. In pointerdown: `const k = $("#bkcol").getClientRects()[0]; colIn = !!k && e.clientX >= k.left && e.clientX <= k.right;` (only after the `duocol` early return, so other phones still pay one class read). Replace line 37089 with `window.addEventListener("touchend", e => { if (colIn) e.preventDefault(); }, true);` and drop `colActed`. In duo.py:1053 use `same = got == want` for both counts. |
| 3 | Nit | lcars-ui/index.html:37070 | Two fingers: a second finger's `pointerdown` (anywhere) sets `colDown` to null while the first finger is still on New. New keeps `.pressing` until the next touch on it, and the first finger's lift does nothing. | Key the touch by pointer: keep `colId = e.pointerId` when `colDown` is set; in pointerdown `if (colDown && e.pointerId !== colId) return;`; in the up handler `if (e.pointerId !== colId) return;`. |

- **Question (not a finding, the spec's kill criteria cover it)**: in a split window, `duoCol` cannot tell "the strip covers the extra width" from "the browser honours `width=466` and the extra width can be panned to". Both read `clientWidth - shown` of about 81 and `offsetLeft` 0. Chromium with `is_mobile` at 385x571 and a 466 screen is that second case: col_none's old DUO_SPLIT row would now find a column drawn off screen on a page that drags sideways. Moving that row to `mobile=False` follows the spec, because AC-4 now wants a column wherever the layout widens. Is it agreed that only the owner's item 4 ("can the page be dragged sideways") decides this, with nothing in the page guarding it (for example, refusing when `document.documentElement.scrollWidth > innerWidth` before the column is drawn)?
- **Reuse and duplication**: good. `COLB` is a table: one row and one `.colb` button per control. `colAt` replaces Back's own inline hit test. The press styles became one `.colb.pressing` selector. `duoCol` is extended in place rather than copied. libraries.md has the row. No header function or view is copied.
- **The rules** (AGENTS.md, code-rules.md, ui-rules.md):
  - The hunks stay in the Duo section and the header wiring. The only exceptions are the three ladder queries, which have to move.
  - New shows `.pressing` in the landing's frame.
  - The fragment is `minor` and well formed. The manual's line is rebuilt in both copies.
  - Voice: "new entry" (`voiceNew`) is the twin's existing order. It differs from a tap only in where the focus goes (dictation), which is already true of the foot's New. That meets CLAUDE.md's rule, and the spec names no new order.
  - The `:has()` rule: its `#ov.on` features were already in the existing `#bkcol` rule. It adds only `data-pane` and `data-pick`, which change once per open or close. Not a frame cost worth flagging.
  - Moving the ladder from 466 to 480: the query also needs `device-width:466px`, which is the Duo alone, and at 467-480 that is only a widened split window. The outer display on its side (594) and the inner display (669, 951) stay outside it. No other device newly matches.
- **duoCol** (the caller's question 1):
  - **The outer display is unchanged.** The off branch now tests whether the tag has been changed instead of the class, which is the same thing there because the class and the tag are written together. `duoleft` is cleared. `duoNo`/`duoTry` only gate `split`.
  - **No alternating loop.** A failed later look sets `duoNo` and puts the page's own tag back. The resize that follows finds `duoNo` equal to the part shown and leaves it alone. `col_refused`'s `(2, 2)` tag-write count would catch an alternation.
  - **Widened tag without the class**: only for the up to 300 ms before the later look, by design.
  - **Non-Duo phones**: untouched (`screen.width !== 466` returns first).
  - **The keyboard case**: same line, same rule as the outer display (`duoH` kept while a field is focused). iOS does not fire window `resize` for its keyboard, so the split measure is not re-read under it.
- **Security and privacy**:
  - No route, request, entry or storage.
  - No markup is built from data. The aria-label is a constant.
  - The classified and csp blocks and `sw.js` are untouched.
  - No owner names, places or hosts appear in the diff (grepped). Examples are generic.
- **Tests** (every AC checked?): yes. AC-1, AC-4 and AC-7 in `col_box` (both boxes, the column on the strip's side, the 0.4 rule, the foot inset, the layers inside the part shown). AC-2 in `col_twin` (but see #1: some covering states are missing). AC-3 in `col_new` (but see #2: the two-tap carve-out). AC-5 in `col_refused` and col_none's rows. AC-6 in manual.py and the docs. The two changed lines (the caller's question 6) are not loosened:
  - col_box's `t == 164` became the AC-7 foot rule on the owner's word.
  - The DUO_SPLIT row became `mobile=False` because the spec reversed "no column in the split windows" (see the question above).
  - Nothing reads lcars.db: perf.py's fake API on synthetic rows.
- **Growth** (`growth.py check duo-edge-column`): net +43 code lines, 7 ACs, 6.1 lines per AC, duplication 1.85% (equal to the base), no fails (warn mode). `measure --top 20`: no function of this branch is among the longest.

# Round 2 (commit 61bf708b)

**Verdict: APPROVE.** Both High findings and the Nit are fixed. What is left is one Medium, which comes from an overlap the console already had, and two Nits.

| # | Severity | file:line | the failing scenario or measured break | suggested fix (code) |
|---|---|---|---|---|
| 1 | Medium | lcars-ui/index.html:2215, 4738 | The claim that `#tdeck` and `#fdbar` never cover `#lnew` is wrong in two states (found by reading, not measured). With the voice listening, `#lfoot` is padded `58px + safe` (5762), so `#lnew` (44 tall, centred in the 60px foot) sits 66 to 110px above the screen's foot. **Voice and a tape:** `body[data-voice="on"][data-tape="on"] #tdeck` (2215, specificity 1,2,1) beats the phone's `body:not([data-pane="edit"]) #tdeck` (2219, 1,1,1) and puts the tape deck at `64px + safe`, over the foot's New. **Voice and the front door's bar:** with `data-fd="on"` (the ended bar included), `#fdbar` is at `68px + safe` and nothing lifts it for the voice. In both states the column draws New while its twin is covered. The overlap was in the console before this branch, and 2218's comment ("clear of the foot and its New") shows it is not meant. TWINS walks the voice alone, so it cannot see either state. | Fix the console, not the column, inside `@media (max-width:1099px)`: `body[data-voice="on"]:not([data-pane="edit"]) :is(#tdeck,#fdbar){bottom:calc(118px + env(safe-area-inset-bottom))}`. Add `("the voice and a tape", ["document.body.dataset.voice = 'on'", "document.body.dataset.tape = 'on'; document.querySelector('#tdeck').hidden = false"])` to TWINS. Or leave it as a TODO.md line: the spec's walk does not name these states. |
| 2 | Nit | lcars-ui/index.html:37071 | `if (colDown) return;` runs before `colIn = false`. If an up or cancel for `colId` were ever lost, every later pointerdown would return early. `colIn` would then stay `true` and every touchend on the Duo would be refused, so the console would stop answering taps until a reload. I found no path that drops the up: nothing on the window stops `pointerup` or `pointercancel`, implicit capture still reaches the window's capture listeners, and a resize mid-touch only makes `colAt` miss. Round 1's `colActed` was reset on every touch; this guard has no such reset. | Reset on a new primary touch: `if (colDown && !e.isPrimary) return; if (colDown) { colDown.classList.remove("pressing"); colDown = null; }`. duo.py's synthetic second finger has `isPrimary` false by default, so its two-finger check still holds. |
| 3 | Nit | lcars-ui/index.html:37097 | The developer's own note: while one finger holds New, a second finger's touchend in the console is refused. The browsers make no click from a two-finger tap anyway, so nothing a person sees is lost. `e.cancelable` is not tested: after a drag, Chromium logs "Ignored attempt to cancel a touchend". | `if (colIn && e.cancelable) e.preventDefault();` |

## The caller's checks

**1. AC-2, the hiding rules (4737-4738).**
- **`#bkcol`.** The three states are joined into one `:has()` list, and the clock screen is added. Under it the whole column is hidden. `col_over` walks it last, because nothing shuts it.
- **`#bNewCol`.** Hidden under the editor or reader (`data-pane="edit"`), picking several, `body.fdon`, `#rview` and `#ov.on`.
  - `#rview` is created on demand (26420) and removed by `reportClose` (26491), so `:has(#rview)` holds only while the viewer is up.
- **`#mlight`.** It is made by `mediaLight` from three callers:
  - the chats (49103, 49131), which sit under `#ov.on`;
  - the media tiles and `.mdmedia img[data-light]` (8864). Those are in the editor or reader (`data-pane="edit"`), the Media view and Reports (both in `#ov`), and the task board's lines. A task line's picture sits inside `.tkopen`, whose own click opens the entry, so the pane is "edit" by the time the lightbox is up.

  Leaving `#mlight` out holds.
- **`#tdeck` and `#fdbar`.** With no voice they sit at `68px + safe`, above a foot whose New ends 52px up, so leaving them out holds there. With the voice listening it does not: see #1.
- **"New is drawn exactly when the foot's New is reachable"** is therefore true in every state TWINS walks, and in every other state I read except the two in #1.
- **`TWIN`'s `&& !fd.open`.** This is stricter, not a carve-out. With the dial up, `#lnew` is lifted over the scrim (z 61, 5925) as the × that shuts the dial. Without the term, `elementFromPoint` would count it as New, so `drawn == hit` would demand New in the column over the dial. That is what round 1 called wrong. The term only makes "reachable" false in one more state: a column New drawn over the dial now fails.

**2. AC-3, the handlers (37060-37099).**
- **Back** acts once. Its pointerdown calls `backStep` and returns without setting `colDown`, the up handlers ignore it, its touchend is refused (`colIn`), and a click within 1 s of `colT` is passed over.
- **New** acts once on a lift or cancel inside its box. A lift outside only takes `.pressing` off. Its touchend is refused, so no click and no blur follow.
- **A second tap**, with New hidden and the strip bare, is refused too, so the field keeps the focus. "two taps" now compares the whole state, focus included: High 2's carve-out is gone.
- **A second finger** changes nothing of a held New (`colId`), and duo.py checks it.
- **A pointercancel** ends the touch exactly as a pointerup does (the same handler).
- **A resize mid-touch** that removes `duocol`: `#bkcol` becomes `display:none`, so `colAt` finds no box, nothing acts and `.pressing` comes off. `colIn` is reset by the next pointerdown.
- **No touch of the console is swallowed** except the two-finger case in #3. `colIn` is measured by `#bkcol`'s own box, and `col_twin` now taps `#lnew` 3px from the column's edge and asserts a new entry opens.

**3. Anything else.**
- `colAt` lost its class check, but it is now called only after that check (pointerdown) or with `colDown` set (up), so other phones still pay one class read per pointerdown.
- The view transition's click forwarding (15431) sees no click from a refused touch, and gets the strip's `<html>` from `elementFromPoint` anyway.
- `growth.py check`: net +46, 6.6 lines per AC, duplication 1.85% (equal to the base), no fails.

**Refactor pass:** skip it. The handlers are already table-driven (`COLB`), and the only thing left to fold is `colIn`'s box test into `colAt`, a line or two for a re-test of the touch paths on a device.
