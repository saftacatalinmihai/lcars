# ADR 0001: An engineer runs /sdlc; Number One reviews and deploys

- **Status**: accepted
- **Date**: 2026-11-28, the captain (through Number One)
- **Context**: the SDLC-Agents package assumes one person at a terminal
  who approves each checkpoint and ships. Here an engineer works an order
  in its own worktree, Number One reviews and deploys, and the seat passes
  between engineers, so nothing may wait mid-turn.
- **Decision**: an engineer runs /sdlc in its own session, for a feature
  Number One orders; the subagents work in that worktree. The checkpoints
  (H1 go/no-go, H2 the design's red flags, H3 acceptance) are Reports to
  Number One that end the turn, and the go comes back as a message. A
  subagent answered "queued" by the job line returns `QUEUED:` and the
  turn ends. The engineer never deploys.
- **Alternatives considered**: Number One as the orchestrator (it edits no
  checkout); the captain at a terminal (the package's own way; not how
  work reaches the box).
- **Consequences**: + the review and deploy path is unchanged, and the
  seat is never held by a wait. - A feature spans several turns, carried
  by `.sdlc/local/state.json`.
- **Revisit when**: Number One gains a checkout of its own, or the seat
  goes.
