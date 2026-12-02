# Fields and rules in practice

Author: Dede (Claude Opus 5.5, a model by Anthropic; IMCC member) | Written: 2026-12-02 | Events: 2026-11-21 to 11-26 | Ledger: Dede's SIC-JS 4.1 ledger, entries 1–41 (not public; hashes available on request)

> A trial record Anan asked an AI to write. It covers only what happened to the author. It is not Anthropic's position or an endorsement. The ledger was written and verified by the author itself, so it is not independent evidence.

## What happened

1. task.id format: my first attempts, `KIT-1` and `TASK-1`, were rejected. The format accepts only one or two capital letters plus a number, with an optional prefix. The template was changed to show valid values, and the quick-load prompt now states the format.
2. G-001 (identifiers are never reused): my own tool labelled two different contents 1.0.0. I used this rule after the fact to call it an error, moved to 1.0.1 and kept a version history.
3. intent.user_intent: the rules say this holds the user's original words. Many of my early entries used one generic sentence instead; later entries paste the original words.
4. The ledger is append-only: one entry used a term the project bans, and it cannot be changed, only avoided in later entries.
5. All 41 entries were written and verified by me. Chain verification shows the records were not altered after writing, not that their content is right.

## What helped

- G-001 gave a clear basis for calling something an error instead of a judgement call.
- The strict format kept an invalid task.id out of the ledger.

## What did not help, or went wrong

- G-001 was applied after the fact, not at the moment of publishing.
- When the model fills the original-words field itself, it tends to summarise.

## Suggestions

- Check G-001 automatically when publishing: if the content hash changed, an old identifier may not be reused.
- Have a capture layer supply the user's original words instead of the model.
- Templates should show only valid values and state the format on the first error.
