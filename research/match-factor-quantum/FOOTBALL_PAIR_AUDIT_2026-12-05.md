# Football source-pair audit — 2026-12-05

## Scope

Read-only audit of the existing Match-Factor Supabase observations for:

- OpenLigaDB Community Match Results
- OpenFootball Public Domain Results and Fixtures

No source-rights decisions were inserted, no sources were approved, no migrations were applied, and no data was changed.

## Live database result

The exact canonical event/fact comparison returned:

| Check | Result |
|---|---:|
| OpenLigaDB distinct canonical events | 294 |
| OpenFootball distinct canonical events | 294 |
| Exact matching event + fact + value pairs | 294 |
| Conflicting values among matched pairs | 0 |
| OpenFootball-only events | 0 |
| OpenLigaDB-only events | 0 |

All 294 matched events are in **Bundesliga (Germany), season 2025/26**, dated **2025-08-22 through 2026-05-16**. The stored OpenLigaDB endpoint is the 2025 Bundesliga season endpoint; the OpenFootball source is the Germany 2025-26 dataset. No 2026/27 matched events were present in this live comparison.

This is strong exact-score reconciliation for this one competition-season. It is not proof of correctness: both feeds could share a mistaken score through an independent common real-world reporting error, and neither source supplies an immutable original capture for every historical row in this database.

## Ownership and rights assessment

### OpenLigaDB

The provider's official ODbL 1.0 license permits commercial use subject to attribution and database share-alike where a modified database is publicly redistributed. It states that data is user-entered, not editorially reviewed, and carries no accuracy, completeness or timeliness warranty. It also states that no public change history or immutable historical snapshots are available.

Separately, its API Terms say not to use the data for purposes where an incorrect entry could cause harm. Applying that clause to Match-Factor's betting-oriented analysis is unresolved and requires an authorized human review. Therefore OpenLigaDB is **not approved** for collection, model training, prediction generation, public output or commercial use in this project at this time.

Official evidence:
- https://openligadb.de/en/license
- https://openligadb.de/en/terms-of-use
- https://api.openligadb.de/index.html

### OpenFootball

The football.json repository identifies its data as CC0 and says generated JSON is built from upstream Football.TXT country repositories. The Germany 2025-26 source file is available here:

- https://github.com/openfootball/football.json
- https://github.com/openfootball/deutschland/blob/master/2025-26/1-bundesliga.txt
- https://github.com/openfootball/deutschland/blob/master/LICENSE.md

The public CC0 declaration is a strong reuse basis, but CC0 itself is made only to the extent the affirmer holds the relevant rights and disclaims warranties and responsibility for clearing third-party rights. The available repository-level evidence does not establish row-level provenance for every Bundesliga result. OpenFootball therefore remains **candidate / rights review pending**, not approved.

A separate GitHub file-history check for
`2025-26/1-bundesliga.txt` returned 19 commits, all attributed in the
repository history to the same maintainer account (`geraldb`). That history
shows file-level maintenance, not the original contributor/source for each
match row. It therefore does not close the row-level provenance gap. Commit
history reviewed:
https://api.github.com/repos/openfootball/deutschland/commits?path=2025-26/1-bundesliga.txt&per_page=100

## Independence finding

OpenLigaDB states that its match data is entered by its own registered users and is not imported from third-party databases. OpenFootball describes its own Football.TXT contribution repositories as the upstream source for its generated JSON. This supports treating the two projects as distinct upstream owner groups for this candidate comparison. It does not replace event-level provenance review.

## Decision

- Keep the 294-event comparison as **candidate reconciliation evidence only**.
- Do not count these rows as formally verified facts or include them in a prediction/backtest sample.
- Do not insert an `approved` or `restricted` rights review on behalf of an authorized human reviewer.
- Keep the source-rights migration and prediction eligibility gate fail-closed.
- Before any approval, an authorized reviewer must resolve the OpenLigaDB accuracy-risk clause and record the six required scopes, and complete OpenFootball row-level provenance review.
- Do not seek a third source merely to satisfy the verification threshold; the project standard is two genuinely independent owners.

## Technical note

The audit was read-only against the live database. The pending rights-gate migration was not applied. The GitHub PR remains draft and unmerged.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
