# Review: chat-edit-copy

Round 1 (code-reviewer, main...HEAD): **CHANGES REQUESTED**, 0 Blocker, 3
High, 5 Medium, 2 Nit, 2 questions. All answered in the commit after it.

| # | severity | finding | answer |
|---|---|---|---|
| 1 | High | an engineer's log folded again while the edit is open (an earlier page read): the correction changed an object no longer drawn | the message is found again by its event's key at Send |
| 2 | High | Retry on a failed correction emptied the draft and took the waiting files | the bubble remembers it was sent beside the box (`aside`) |
| 3 | High | Cancel had no spoken order | "cancel the edit" |
| 4 | Medium | Edit on a question the page itself answered, sent to nobody | no key, no Edit |
| 5 | Medium | a dictated edit marked the next typed message as spoken | the mark is the draft's own, kept with it |
| 6 | Medium | Hold to talk into an edit ran the quick answers | an edit is sent as the edit |
| 7 | Medium | "edit my last message" opened an older one when the last could not be edited | it says so |
| 8 | Medium | four clauses of AC-2 and AC-4 had no check | three have one; a room's edit queued offline is QA's |
| 9 | Nit | an emptied edit could not say why | Send stays pressable while editing |
| 10 | Nit | a `key:: value` line copied with no gap | "key: value" |

Questions: the crew's longer prefix is Number One's word at H1 (the spec
says so now); a message from before a clear is an earlier conversation, so
its Edit says it is read-only (before a compaction is the same one).

Round 2: **CHANGES REQUESTED**, round 1's fixes confirmed; 0 Blocker, 1
High, 4 Medium, 2 Nit, all fixed with a check each but the last.

| # | severity | finding | answer |
|---|---|---|---|
| 1 | High | Cancel 38px tall under a finger | 44px, measured by qa_chat.py |
| 2 | Medium | Edit on a standing instruction, which the chat was never sent | no Edit |
| 3 | Medium | an edit starting with "/" opened the recipes, and Enter ran one | no list while editing |
| 4 | Medium | two edits of one room message: the older could be written last | an overtaken edit writes nothing |
| 5 | Medium | no check on the offline queue, the page's own answers, Hold to talk | added |
| 6 | Nit | "edit my last message" passed over one of files alone | it says it cannot be edited |
| 7 | Nit | Copy on Number One's room message had the tag the bubble drops | dropped |

Round 3: **APPROVE**, round 2's fixes confirmed; 1 Medium, 3 Nits, all
taken: a check that a press on a link copies nothing; the Copy chip and the
quote handle leave together; "list the recipes" ends an edit first; an edit
left open over a /clear is refused at Send, its words kept.
