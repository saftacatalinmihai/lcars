# ADR 0006: The chat's kinds as data, Rooms a kind, the dock removed

- **Status**: accepted
- **Date**: 2026-11-29, the captain ("drop desktop dock. otherwise go with
  your recommendation", 11:28 ship time, through Number One), on Lt.
  Mendez's design `docs/design/chat-rebuild.md`
- **Context**: the chat is ~10,300 lines of `lcars-ui/index.html` (8,000
  code lines). Copy-paste is rare (0.34%); the cost is the kind written as
  branches - ~220-260 sites testing `t.eng`, `t.nav`, `t.role`,
  `t.person`, `t.arch`, `NO1` - and second copies of whole pieces: Rooms
  a second chat beside the first, two question cards, three Deepgram
  clients, and a window manager in the desk's dock. Every new chat feature
  pays once per kind. The captain asked for less code and less
  specialisation per chat type, every feature he uses kept.
- **Decision**:
  1. **A kind is a row of data.** `CHAT_KINDS` holds each kind's identity
     (initials, title, placeholder, voice, …) and abilities (adapter,
     keep, files, model, stop, fresh, card, queue, home, hooks); a thread
     is `{kind, id, …}` and code reads the row instead of branching. The
     threads saved in `lcars.chats` gain a `kind` field; one saved before
     it gets its kind derived from its old flags on read (nav, role,
     person, the architect's id, else computer), nothing migrated in
     storage.
  2. **Rooms are a kind of conversation**, not a page: the poll adapter
     reading the rooms' source, a sender line on the bubble, a section of
     Chats. The Rooms page and its own log, bubble and composer go.
  3. **The desk's chat dock is removed**, not reshaped: the window
     manager, `#dock`, `.dkwin`, the B key, `lcars.dock`, the dock's
     voice orders and its perf and buttons.py checks. A desk opens the
     chats view, its list and thread side by side as from 600px.
- **Alternatives considered**: the four slices of
  `docs/features/chat-redesign/spec.md` on today's code (+235 to +350
  lines, the branches left); a literal delete and retype (~4,800 function
  lines of voice, transports, uploads, quotes and recipes retyped to the
  same shape, two chats side by side for weeks); the dock as a bounded CSS
  row (-350) or kept as built.
- **Consequences**: + about -1,400 to -1,900 code lines over eight
  stages, each a deploy that removes more than it adds; a new kind is a
  row and at most a hook; one place for each of the look's rules. - The
  saved threads' shape changes (a `kind` the page then relies on), so an
  older page reading a newer `lcars.chats` ignores the field, and a newer
  one must keep deriving kinds for old records for as long as they may
  exist. Rooms' links land in Chats. At a desk, a chat no longer floats
  beside the journal while one answers: the full view, Escape back, the
  answer counted unread on Chats. A device's `lcars.dock` is left unread.
- **Revisit when**: the captain wants a conversation beside the journal
  at a desk again (a pane in the page's flow, a feature of its own, never
  the old window manager back), or a kind needs behaviour no hook can
  carry.
