# Console Chat UI/UX Redesign — Before Critique

Review by Lt. Nyota Uhura (`uhura-a1`), 2026-11-28, inspecting all 31 screenshots and 2 walkthrough films (`phone.mp4`, `desk.mp4`) in the H0 before set (made by `lcars-ui/test/chatshots.py`, kept in the engineer's research folder) against `docs/design/ui-rules.md`, `docs/design/chat.md`, and `docs/design/chat-dock.md`.

---

## 1. Scores (/5)

| Area | Score | Why (one line) |
|---|---|---|
| **The Chats list** | **2.5 / 5** | Repeating six identical orange `C` avatars creates a wall of orange, non-chat views (`Queue & shipped`, `Rooms`, `Routines`) masquerade as conversations with Unicode glyphs, and the permanent `add an engineer` footer slices the bottom list row in half while impersonating a message composer. |
| **A thread** (bubbles, chips, quotes, pictures, attachments) | **3.0 / 5** | Every speaker's reply bar is the same orange regardless of who is talking, attachments split one turn into three disconnected right-aligned blocks with a broken glyph (`▯`) and blue body text, and expanding tool chips makes the summary handle vanish and shifts the log. |
| **The composer and its states** (typing, sent, working, Stop, error+Retry) | **2.5 / 5** | The focused input has an inset glow and rounded border outline, `sending...` stays stuck while `working` appears in three places at once, engineer pending bubbles fade by opacity without status text, and server errors show raw `exit 1` code in monospace with no Retry button. |
| **The question card** | **2.0 / 5** | Single-select and multi-select choices look identical (the recommended tint reads as already selected), a redundant `SEND` button sits inside the card directly above the composer's `SEND` button, and a raw resizable textarea sits between two stacked input areas. |
| **The desk dock** | **2.0 / 5** | The list panel and open windows float directly over the reader and journal list column, 340px window headers mangle names to `LT. RE...` and drop status lines, composer placeholders clip mid-word (`— E`), and the second `Escape` press in `desk.mp4` fails to close or collapse the remaining window. |
| **The empty states** | **2.0 / 5** | The empty list truncates its own header tagline (`the computer, the crew, the r...`) and shows truncated developer jargon (`give the engineer key to talk to the engin...`), while the missing-thread state (`empty-thread-*.png`) is not a thread view at all but a dim toast (`that chat is not on this device`) over the list. |
| **The split at 669** | **2.0 / 5** | `RECEPTIONIST` wraps onto its own row so the left and right LCARS header bars misalign by ~40px vertically, both panes show redundant `<` back buttons side by side, row text truncates after 2–3 words, and the footer input clips its own placeholder to `add an enginee`. |

---

## 2. Numbered Findings

### 1. Six identical orange `C` blocks dominate the list's visual hierarchy
- **Files:** `list-phone.png`, `list-desk.png`, `list-split.png`, `dock-list-desk.png`, `phone.mp4` (0:01–0:06)
- **What I see:** The eye lands first on a vertical stack of six large, bright-orange D-shaped `C` avatar pills down the left margin before reading any conversation title; on the 520px-high dock panel (`dock-list-desk.png`), those six orange `C` rows push the entire `CREW` section (including Number One's urgent red `ANSWER` badge) completely below the fold.
- **Rule or principle broken:** Messaging-app inbox hierarchy (Messages, WhatsApp, Telegram) and `chat.md` §2.2 (which specified pinning the newest Computer thread and Number One at the top so active crew work is never buried under old history threads).
- **Certainty:** High.
- **Change in one sentence:** Show the newest Computer thread and any `ANSWER` / active Crew rows above the fold, and either fold older Computer threads under a compact history list without repeating the full 44px orange `C` avatar on every row or give past threads a quieter visual weight.

### 2. Non-chat views masquerade as chat conversations using banned Unicode glyphs
- **Files:** `list-phone.png`, `list-crew-phone.png`, `list-crew-desk.png`, `empty-phone.png`, `empty-desk.png`
- **What I see:** `Queue & shipped` (`≡`), `Rooms` (`#`), `Routines` (`↻`), and `The crew` (`⚒` in `empty-phone.png`) are rendered as full chat rows with avatar pills and fake message preview lines (`working: Lt. Mendez`, `no routines yet: tap for New routine`), using Unicode characters instead of the console's drawn 1.75px stroke SVG icon set.
- **Rule or principle broken:** `ui-rules.md` **Icons** and **Named tells** (*"No Unicode glyphs standing in for icons... pinned by name in `GLYPHS_LEFT`: the chats' ⚒ ◆ ⚙ ✎"*), plus messaging-app convention (navigation doors to dashboards or settings are header/segmented controls, not fake contacts in the message list).
- **Certainty:** High.
- **Change in one sentence:** Move `Queue & shipped`, `Rooms`, and `Routines` out of the conversation rows into a compact navigation strip or header pills with proper drawn SVG icons, leaving the list rows strictly for actual conversations.

### 3. Permanent `add an engineer` footer clips the bottom row and looks like a chat composer
- **Files:** `list-phone.png`, `list-desk.png`, `list-split.png`, `dock-list-desk.png`, `phone.mp4` (0:01–0:03, 0:06, 0:28)
- **What I see:** Every Chats list view pins a full-width dark pill input (`add an engineer`) and button (`ADD ENGINEER`) to the bottom edge; in `list-phone.png` and `phone.mp4` (0:01–0:03), that bar slices horizontally right through `Number One`'s row (`watching the seat` and the red `ANSWER` pill are cut in half), and at 669px (`list-split.png`, `thread-split.png`) the input is so narrow that the placeholder clips mid-letter to `add an enginee`.
- **Rule or principle broken:** `ui-rules.md` **The phone's frame** / **One control per choice** (a rare administrative action should not permanently occupy the primary thumb zone of the inbox or impersonate the thread composer, and `+` is already in the header per `chat.md` §2.2: *"A `+` in the header: New computer chat, New engineer…"*).
- **Certainty:** High.
- **Change in one sentence:** Remove the permanent `add an engineer` footer bar from the Chats list and trigger adding an engineer from the header `+` action (or an inline row inside the `CREW` section when needed).

### 4. Unlabeled `84%` in crew list rows reads as a mystery number next to the time
- **Files:** `list-crew-phone.png`, `list-crew-desk.png`, `list-crew-split.png`, `phone.mp4` (0:04–0:05)
- **What I see:** On Number One, Lt. Reyes, and Lt. Mendez, the top-right meta line reads `84%  now`, `84%  10m`, and `84%  20m` in the same dim colour and size, with no unit word saying what `84%` measures.
- **Rule or principle broken:** `ui-rules.md` **Words** (numbers without human labels force the reader to guess whether `84%` is progress, battery, or context window fullness).
- **Certainty:** High.
- **Change in one sentence:** Drop the context percentage from the list row (keeping it in the thread header where `CTX 84%` is labeled), or show it in the list only when an engineer crosses the warning threshold with a clear word like `84% full`.

### 5. Outlined yellow circle around `<` and bordered pills violate "No outlines on rounded elements"
- **Files:** `list-phone.png`, `computer-phone.png`, `engineer-phone.png`, `question-phone.png`, `thread-split.png`
- **What I see:** The `<` back button in `list-phone.png` and phone thread headers is a dark circle traced by a bright orange-yellow stroke ring (while in `computer-desk.png` and the right pane of `thread-split.png`, `<` has no circle at all), and the `RECEPTIONIST` pill, question card, and composer input all carry visible 1px borders around rounded corners.
- **Rule or principle broken:** `ui-rules.md` **No outlines on rounded elements** (*"No line is drawn round anything with a radius: no border, outline or box-shadow ring... A button is a filled block"*).
- **Certainty:** High on the `<` ring and question-card/input borders; medium on `RECEPTIONIST` (appears to be a 1px dark stroke or strong bevel around a rounded rect).
- **Change in one sentence:** Replace the outlined `<` circle and all stroked rounded boxes with solid panel or accent fills (`--raised` / `--panel2`) using one consistent `<` button style across phone, split, and desk.

### 6. Every speaker's reply bar in a thread is the same orange regardless of who is speaking
- **Files:** `computer-phone.png`, `engineer-phone.png`, `engineer-working-phone.png`, `question-phone.png`, `dock-windows-desk.png`
- **What I see:** In `computer-phone.png` (Computer, orange avatar), `engineer-phone.png` (Lt. Reyes, blue avatar), `engineer-working-phone.png` (Lt. Mendez, blue avatar), and `question-phone.png` (Number One, gold avatar), the vertical 4px left stripe on every reply is the exact same orange/amber hue.
- **Rule or principle broken:** `chat.md` §2.2 & §2.9 (*"Their bubbles left, black with a 4 px left bar in their colour... colour carries who is who (left bar of a reply, avatar pill)"*).
- **Certainty:** High.
- **Change in one sentence:** Color each respondent's 4px left reply bar to match their kind colour (orange for Computer, blue for Engineers, gold for Number One, purple for Roles).

### 7. Phone threads use database slugs (`REYES-A1`, `thread sid-1`) where desk threads use names (`LT. REYES`)
- **Files:** `engineer-phone.png` vs `engineer-desk.png`, `engineer-working-phone.png` vs `engineer-working-desk.png`, `phone.mp4` (0:25–0:27, 0:30–0:46)
- **What I see:** On the phone (`engineer-phone.png`, `engineer-working-phone.png`), the header title and composer placeholder use raw engineer slugs (`REYES-A1` / `message reyes-a1`, `MENDEZ-B2` / `message mendez-b2`), whereas on the desk (`engineer-desk.png`, `engineer-working-desk.png`) they use human names (`LT. REYES` / `message Lt. Reyes`, `LT. MENDEZ`); and in `phone.mp4` at 0:25–0:27, sending a message to the Computer changes the header subtitle from `reads the journal new thread` to the raw session identifier `reads the journal thread sid-1`.
- **Rule or principle broken:** `ui-rules.md` **Words** and **Named tells** (*"Show the captain's words, not the database's... a slug or an id where a name belongs"*), plus phone/desk consistency.
- **Certainty:** High.
- **Change in one sentence:** Always display the participant's human name (`Lt. Reyes`, `Lt. Mendez`) in both the thread header and composer placeholder on every device, and never expose internal session IDs like `thread sid-1` in the subtitle.

### 8. Thread header subtitles and status lines cram unseparated facts or comma strings together
- **Files:** `computer-phone.png`, `engineer-phone.png`, `question-phone.png`, `thread-split.png`
- **What I see:** In `computer-phone.png` and `thread-split.png`, `reads the journal` and `new thread` run together on one baseline with barely a space (`reads the journal new thread`), while in `engineer-phone.png` and `question-phone.png` four distinct facts are joined by commas into a long wrapping string (`waiting on your answer, watching the seat, eng/number-one, 1 commit to deploy`), and `CTX 84%` is wedged tightly between `VOICE` and `OPUS ▾` with no horizontal padding.
- **Rule or principle broken:** `ui-rules.md` **Facts apart, never dotted** (each fact belongs in its own `.facts` span separated by a clear flex gap) and spacing rhythm.
- **Certainty:** High.
- **Change in one sentence:** Set header subtitle facts apart as distinct `.facts` spans with a clear gap (hiding worktree branch names behind `CODE` or `⋯` on narrow screens) and give `CTX 84%` proper spacing or fold it into the header facts line on phones.

### 9. Tool-step chip uses a Unicode gear and monospace label, then vanishes when expanded
- **Files:** `computer-phone.png`, `computer-tools-phone.png`, `computer-tools-desk.png`, `phone.mp4` (0:11–0:13, 0:35–0:36)
- **What I see:** The collapsed tool pill `⚙ 2 steps` uses the Unicode `⚙` character and sets the English label `2 steps` in `--mono`; when tapped (`phone.mp4` 0:12 and 0:36), the `⚙ 2 steps` summary chip disappears completely and is replaced in-place by multiple rows of raw command pills (`lcars-cli list --kind ride`, `lcars-cli search bike`), causing the entire answer below it to jump downwards with no visible fold/collapse button remaining.
- **Rule or principle broken:** `ui-rules.md` **Faces, one role each** (*"Mono (`--mono`) only for code... Not for labels or prose; a small mono label is the review's 'costume'"*), **Icons** (`⚙` in `GLYPHS_LEFT`), and layout stability / affordance for collapsing.
- **Certainty:** High.
- **Change in one sentence:** Draw the tool summary chip in `--sans` with the SVG gear icon and a fold caret (`2 steps ▾`) that stays visible as the toggle header above the monospace command chips when expanded.

### 10. A single message with attachments splits into three disconnected blocks with a missing-glyph icon and blue prose
- **Files:** `engineer-phone.png`, `engineer-desk.png`, `phone.mp4` (0:30–0:46)
- **What I see:** In Lt. Reyes's thread, one turn from the captain renders as three separate right-aligned items (a huge standalone image, a separate `notes.pdf / 88 KB` card whose file icon is a broken missing-glyph rectangle `▯` with a tiny text `↓`, and a third bubble holding the quote and `Can you fix this? Here is what I see:`), with the captain's own words painted in light blue link colour instead of white and saying *"Here is what I see:"* at the bottom while the image sits two blocks *above* it.
- **Rule or principle broken:** `ui-rules.md` **Icons** (drawn SVG symbol `#i-doc` / `#i-download` instead of a broken Unicode box `▯` and text `↓`), `chat-dock.md` §2.5 (*"Images inline in the captain's bubble"*), and visual grouping / who-said-what legibility.
- **Certainty:** High.
- **Change in one sentence:** Group a turn's quote, text (in standard white `--txt`), file tile (with drawn SVG document and download icons), and inline image inside one cohesive bubble container so they read as a single message.

### 11. Opening an engineer thread with images flashes a half-rendered jump frame
- **Files:** `phone.mp4` (0:28–0:30)
- **What I see:** When tapping Lt. Reyes in the Chats list at 0:28, frame 0:29 paints a black void across the top half of the screen with `high. The picture shows the jump:` and a blank dark-grey rectangle at the bottom before the header and top image pop in at 0:30 and jump the scroll position.
- **Rule or principle broken:** `ui-rules.md` **No entrance motion** and `chat-dock.md` §2.8 (*"the image's box reserved at once... so the log does not jump when it loads"*).
- **Certainty:** High (clearly visible at `phone.mp4` 0:29).
- **Change in one sentence:** Reserve image aspect boxes before initial paint and scroll the thread container to its anchor before revealing the view so opening an image thread never flashes a half-laid-out frame.

### 12. Composer input has an inset glow and border ring, while disabled `SEND` has low contrast
- **Files:** `composer-phone.png`, `composer-desk.png`, `computer-phone.png`, `computer-desk.png`, `phone.mp4` (0:18–0:20)
- **What I see:** When focused in `composer-phone.png` and `composer-desk.png`, the rounded input field shows a soft inner amber glow/vignette and a 1px border outline around its pill shape; when empty (`computer-phone.png`), the `SEND` button is a dark muddy brown fill with black text that looks dim and low-contrast.
- **Rule or principle broken:** `ui-rules.md` **No glow** (*"A field being typed in is a brighter fill, never a ring: its panel warmed by a little amber"*), **No outlines on rounded elements**, and contrast on disabled controls (*"drawn dim and unlit, not faded by opacity: off, and still readable at 4.5:1"*).
- **Certainty:** High.
- **Change in one sentence:** Give the composer input a flat, borderless fill (`--panel3` at rest, flat amber-warmed fill on focus with no inset blur or stroke) and draw disabled `SEND` as an unlit neutral pill (`--panel2` with `--dim` text at 4.5:1) that turns solid orange only when ready to send.

### 13. Redundant `working` indicators collide with stuck `sending...` and faded engineer bubbles
- **Files:** `working-phone.png`, `working-desk.png`, `engineer-working-phone.png`, `engineer-working-desk.png`, `phone.mp4` (0:21–0:25, 0:43–0:46)
- **What I see:** While the Computer is answering (`working-phone.png`, `working-desk.png`, `phone.mp4` 0:21–0:24), `working...` appears in the header, `working ▮` appears on a left bar in the log, `• • •` animates on the list row, and `sending...` stays stuck under the captain's bubble the entire time until the answer finishes (never showing `delivered`); conversely, when sending to an engineer (`phone.mp4` 0:43–0:46), the captain's bubble (`Thanks, ship it`) just sits at faded opacity with no `sending...` or `queued` label at all.
- **Rule or principle broken:** `ui-rules.md` **One control per choice** (*"A state is said once, in one place"*), **The phone's month** (*"never faded by opacity"*), and `chat.md` §3 Immediate feedback.
- **Certainty:** High.
- **Change in one sentence:** Clear `sending...` as soon as the request is accepted, show the active `working ▮` indicator in one place in the thread, and give pending engineer messages full-opacity text with an explicit status label (`sending…` → `queued` or `delivered`) instead of fading the bubble.

### 14. Server error shows raw `exit 1` code in monospace without a Retry button, while send-failure Retry is a tiny text link
- **Files:** `error-phone.png`, `error-desk.png`, `phone.mp4` (0:59–1:02)
- **What I see:** Under the interrupted reply `Reading the week`, a red monospace line reads `the computer stopped: exit 1 (no answer)` with no Retry button anywhere on that turn; below the next bubble (`try again`), `✕ not sent: offline  Retry` renders `Retry` as a tiny underlined inline text link rather than a button.
- **Rule or principle broken:** `ui-rules.md` **Buttons say what happens** (*"An error says what to do next, with no code and no apology"*), **Every touched view has its states** (*"failed (with Retry where it failed)"*), and **Targets** (44×44px touch controls).
- **Certainty:** High.
- **Change in one sentence:** Replace raw `exit 1` process strings with plain language and attach a visible 44px `Retry` pill directly to both failed assistant turns and unsent captain messages.

### 15. Question card mixes single-select and multi-select appearances and stacks a second input + `SEND` over the composer
- **Files:** `question-phone.png`, `question-desk.png`, `phone.mp4` (0:49–0:56)
- **What I see:** The question card (`NUMBER ONE ASKS, 1 OF 3`) shows bordered choice pills where the first choice (`main RECOMMENDED`) has a warm brown fill that looks identical in single-select (`1 OF 3`, `phone.mp4` 0:50, where tapping submits immediately) and multi-select (`2 OF 3`, `phone.mp4` 0:53, where tapping toggles and requires tapping `DONE`); below the pills sit a full-width resizable `<textarea>` (`Other: your own words` with a browser resize grip) and a `SEND` button directly above the thread composer's own input box and `SEND` button.
- **Rule or principle broken:** `ui-rules.md` **One control per choice**, **No outlines on rounded elements**, **A segment says it is lit** (a recommended badge must not look like a selected/pressed state), and `chat.md` §2.2 (answering should fold into a right-aligned captain bubble rather than a dim centred system line).
- **Certainty:** High.
- **Change in one sentence:** Differentiate multi-select choices with an explicit check/tick mark, collapse `Other…` and the card's `SEND` button until the user taps an `Other…` chip (or hide the bottom thread composer while a question card is active), and fold the submitted answer into a right-aligned captain bubble.

### 16. Desk dock panels and windows float over the journal list and reader, truncate names to `LT. RE...`, and ignore a second `Escape`
- **Files:** `dock-list-desk.png`, `dock-windows-desk.png`, `dock-min-desk.png`, `desk.mp4` (0:05–0:29)
- **What I see:** Opening the dock list (`dock-list-desk.png`) covers the reader's Standby pane, and opening two windows (`dock-windows-desk.png`, `desk.mp4` 0:17) covers the journal's `LIST` column (`SAT 28 NOV 2026 TODAY` and its entries); inside the 340px windows, the engineer's name truncates to `LT. RE...` with no status line, the composer placeholder clips mid-word (`message Lt. Reyes — E`), and in `desk.mp4` at 0:27–0:29 pressing `Escape` twice minimises the first window at 0:27 but leaves the second window and the dock list open through 0:29.
- **Rule or principle broken:** `ui-rules.md` **Headers** (*"Nothing floats over content"*), `chat-dock.md` §1.2 & §1.8 (window header hierarchy and `Escape` focus chain), and `ui-rules.md` **Words** (never clip placeholders into broken fragments).
- **Certainty:** High.
- **Change in one sentence:** Dock chat as a single right-hand drawer/column that pushes or shares space with the reader (or allow at most one compact dock pane with short placeholders like `Message Lt. Reyes`, a two-line header that preserves the full name and status, and an `Escape` chain that reliably steps focus to the next open window or list).

### 17. Empty states display truncated taglines, developer jargon, and a toast instead of an empty thread view
- **Files:** `empty-phone.png`, `empty-desk.png`, `empty-thread-phone.png`, `empty-thread-desk.png`
- **What I see:** In `empty-phone.png` and `empty-desk.png`, the header subtitle truncates to `the computer, the crew, the r...` / `the computer, the ...`, and `The crew` row reads `give the engineer key to talk to the engin...` with a `⚒` glyph; in `empty-thread-phone.png` and `empty-thread-desk.png`, no thread screen is shown at all—only the Chats list (and on desk, the big black void) with a low-contrast red toast reading `that chat is not on this device`.
- **Rule or principle broken:** `ui-rules.md` **Words**, **Icons**, and **Every touched view has its states** (an empty or missing thread should present a clear empty state with an action, never truncated configuration instructions).
- **Certainty:** High.
- **Change in one sentence:** Remove the truncated header tagline, replace the truncated engineer-key jargon with a plain one-line status and setup action, and give an empty or missing thread a dedicated centered empty state in the thread pane with a `Start new chat` button.

### 18. At 669px split width, `RECEPTIONIST` wraps and breaks header alignment while `<` appears twice
- **Files:** `list-split.png`, `list-crew-split.png`, `thread-split.png`, `computer-desk.png`
- **What I see:** At 669×867 (`list-split.png`, `thread-split.png`), `RECEPTIONIST` wraps onto its own full-width line in the left pane, pushing the left orange LCARS bar ~40px lower than the right pane's orange LCARS bar (`thread-split.png`); both the left list header and the right thread header show a `<` back chevron simultaneously; and the 1280px full-screen desk view (`list-desk.png`) leaves ~940px of dead black space on the right (`pick a conversation — or + for a new one`) while truncating every row title in the 340px left column.
- **Rule or principle broken:** `ui-rules.md` **The pane's layouts** (in a two-pane split, the detail pane does not carry a mobile `<` back chevron when the list is beside it) and grid alignment across split panes.
- **Certainty:** High.
- **Change in one sentence:** Keep the left and right LCARS header bars at the exact same height in split views by moving `RECEPTIONIST` out of the header wrap, hide the thread pane's `<` back chevron whenever the list pane is visible beside it, and auto-open the top or most urgent thread on desktop instead of showing a blank black canvas.

---

## 3. Special Judgements Requested

1. **The dock's list panel sitting over the journal list (`dock-list-desk.png`, `dock-windows-desk.png`; `ui-rules.md` says nothing floats over content):**
   It breaks the console's spatial integrity. While moving the trigger pill into the top header (`CHATS 1` in `dock-closed-desk.png`) fixed the closed state, opening the dock immediately drops floating 340px cards over the reader (`dock-list-desk.png`) and right across the journal's `LIST` column (`dock-windows-desk.png`, `dock-min-desk.png`). When two windows and the list are up at 1280px, 1,020px of floating chat chrome covers the journal entries and `READ DAY` toolbar—the exact Messenger pileup that `ui-rules.md` (**Headers**: *"Nothing floats over content"* and **One control per choice**: *"Nothing covers the bar"*) forbade elsewhere in the console.
2. **Whether a stranger could tell the Computer, an Engineer, a Role, and Number One apart in the list and in a thread:**
   **Not reliably.** In the **list**, Computer threads repeat six identical orange `C` avatars, while non-chat navigation views (`Queue & shipped`, `Rooms`, `Routines`) share the exact same purple D-pill avatar colour and row structure as actual Role chats (`The Operations Officer`), and Engineers/Number One show an unlabeled `84%` beside the time. In a **thread**, the distinction collapses further: **every single speaker's reply uses the exact same orange 4px vertical left bar** (`computer-phone.png`, `engineer-phone.png`, `question-phone.png`), and on a phone an engineer's header shows a worktree slug (`REYES-A1`, `MENDEZ-B2`) instead of their rank and name (`Lt. Reyes`).
3. **Whether the composer reads as the place to type:**
   **Only partially, and it faces competition on every screen.** Inside a normal thread, the bottom pill with `SEND` is recognizable by position, though its rounded border and focus glow violate `ui-rules.md` and its desktop placeholder is overloaded with keyboard instructions (`— Enter sends, Shift+Enter is a new line`, clipped to `— E` in dock windows). Worse, the **Chats list** pins an almost identical bottom bar (`add an engineer` + `ADD ENGINEER`) in the exact same spot, and on a **Question thread** (`question-phone.png`, `question-desk.png`) the question card stacks a second text box (`Other: your own words`) and a second `SEND` button immediately above the composer, leaving the user staring at two text boxes and two `SEND` buttons within 120px of each other.
4. **The question card's buttons:**
   **Confusing and visually overloaded.** First, the card gives no visual distinction between a **one-tap immediate answer** (1 of 3 in `phone.mp4` 0:50–0:53, where tapping `main RECOMMENDED` fires immediately even though a `SEND` button sits at the corner of the card) and a **multi-select toggle** (2 of 3 in `phone.mp4` 0:53–0:56, where tapping toggles options and requires tapping `DONE`). Second, coloring the entire first pill brown-amber for `RECOMMENDED` makes it look **already selected/pressed** before the captain has touched anything. Third, every button and field inside the card has a visible 1px border outline around a rounded shape.

---

## 4. What Is GOOD and Must Survive the Redesign (Max 5)

1. **The LCARS structural framing and dark contrast:** The black field, warm orange header elbow bar, uppercase Antonio chrome, and high-contrast white reading text (`--sans`) anchor the chat unmistakably inside the console rather than looking like a generic consumer clone.
2. **Rich markdown rendering inside replies:** Entry reference chips (`#1`, `#2` with dotted underline), compact tables (`week / km`), and syntax/code blocks (`kind: ride count: 2`) inside `computer-phone.png` and `computer-desk.png` are crisp, scannable, and immediately useful.
3. **Collapsed tool steps and quiet three-fact meta line:** Folding tool calls into a single compact step pill above the answer and placing `sonnet  4.2s  $0.01` (without middle dots) in quiet dim type below the reply keeps the reading flow clean while preserving full transparency.
4. **Instant optimistic turn transitions on Send and Stop:** In `phone.mp4` (0:21), tapping `SEND` immediately clears the box, posts the captain's bubble, and morphs `SEND` into a high-visibility 44px+ red `STOP` pill in the same frame.
5. **Colour-coded D-pill avatars and urgent state badges (`ANSWER`, `• • •`, unread count):** The distinct avatar colours by participant kind (orange Computer, gold Number One, blue Engineers, purple Roles) and the unmistakable red `ANSWER` pill on Number One's row give the inbox a strong visual vocabulary once the impostor rows and repetition are cleaned up.

---

## 5. Top Three Changes with the Biggest Payoff (Ranked)

1. **Unify speaker identity and list hierarchy (one kind colour everywhere, real names, no impostor rows or bottom `add an engineer` bar):** Color each respondent's 4px thread reply bar to match their avatar kind colour (blue for Engineers, gold for Number One, purple for Roles, orange for Computer), always show human names (`Lt. Reyes`, never `REYES-A1` or `thread sid-1`), remove the permanent `add an engineer` footer bar and non-chat views (`Queue & shipped`, `Rooms`, `Routines`) from conversation rows, and keep active `CREW` / `ANSWER` rows above the fold.
2. **Redesign the Question Card and Composer as a single, unambiguous bottom interaction zone (no stacked `SEND` buttons, no borders/glows, clear single- vs multi-select states):** Hide or collapse the general thread composer and the `Other…` textarea while a question card is up (revealing the text input only when an `Other…` chip is tapped), separate the `RECOMMENDED` badge from the selected/checked fill so multi-select choices are unmistakable, strip all rounded borders and focus glows from inputs and pills, and attach a real 44px `Retry` pill to every error state.
3. **Stop the desk dock and split views from colliding with content and headers:** Replace the multi-window Messenger pileup that floats over the journal list (`dock-windows-desk.png`) with a single clean dock pane or docked side panel whose header preserves the speaker's name and status without truncating placeholders (`— E`), align the left and right LCARS header bars at 669px by removing the wrapped `RECEPTIONIST` row and redundant right-pane `<` button, and auto-select the active thread on desktop instead of opening `/ui/chats` to a 940px black void.
