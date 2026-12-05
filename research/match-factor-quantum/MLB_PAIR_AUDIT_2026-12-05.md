# MLB source-pair audit — 2026-12-05

## Scope and decision

The Match-Factor MLB history path requires two genuinely independent upstream owners for the same event and fact, with rights covering collection, storage, model training, prediction generation, public output and commercial use. No third source is being sought.

**Decision: Retrosheet is a strong historical rights candidate, but no second rights-cleared and provenance-confirmed owner is established. No MLB source pair is approved and no data was imported.**

## Candidate review

### Retrosheet — historical owner candidate

- Retrosheet's official download pages publish game-level, team-level and player-level data, including line scores, batting, pitching, fielding and parsed play-by-play.
- The current CSV downloads page says its compiled game-level CSV files cover 1897–2025. Its main game collection page lists complete AL/NL play-by-play for 1908–2025 and box-score coverage through 2025 for AL and through 2024 for NL.
- Retrosheet explicitly permits desired use of its supplied information, including commercial products, subject to a prominent attribution/copyright statement. It disclaims accuracy warranties and notes that corrections can be made as additional information is received.
- Its 2026 semi-annual release announcement does not change the stated CSV game-history boundary: the reviewed CSV download page still identifies 1897–2025.
- Sources:
  - https://www.retrosheet.org/downloads/csvdownloads.html
  - https://www.retrosheet.org/downloads/csvoverview.html
  - https://www.retrosheet.org/
  - https://www.retrosheet.org/downloads/othercsvs.html

Status: **strong historical candidate, not approved in the project registry**. Attribution and exact field/file scope must be recorded by an authorized human reviewer. The current published CSV coverage does not provide a verified 2026 current-season history feed. It may support a historical backtest only after a second owner is independently cleared and exact event/fact reconciliation is completed.

### SportsDataIO — possible second owner, provenance and licence unresolved

- SportsDataIO's licensing FAQ says a commercial agreement can permit ingestion, caching, storage and use of data as inputs to statistical/ML models and derived analytics, subject to the exact feeds and licensed use case.
- Discovery Lab is for personal, non-commercial use; a public-facing, revenue-generating or business-operated product requires a commercial licence. Commercial prices are quoted by league, feed and use case.
- Its historical-data guide says the archive is built from live coverage rather than retroactive collection. It retains outcomes but not prior versions, correction logs or point-in-time snapshots.
- Its MLB integration materials document schedules, scores, box scores, player/team stats, odds and lineups, but the reviewed public materials do not disclose the upstream origin of each MLB feed sufficiently to establish independence from MLB/MLB Stats.
- Sources:
  - https://sportsdata.io/help/data-rights-and-licensing-questions
  - https://sportsdata.io/terms-of-service
  - https://sportsdata.io/help/historical-data-integration-guide
  - https://sportsdata.io/help/sports-data-integration-guide
  - https://sportsdata.io/developers/api-documentation/mlb

Status: **commercially licensable candidate only**. Written feed-level permission and upstream provenance are required before it can count as a second owner. No API key, free trial, paid subscription, sales enquiry or import was made.

### MLB Official Stats / Baseball Savant — same upstream owner group

MLB Official Stats and Baseball Savant are both MLB-owned properties. They cannot corroborate one another as independent owners. MLB's published terms restrict automated collection and commercial reuse absent the necessary permission. Do not treat different MLB-branded interfaces or endpoints as separate owners.

Source: https://www.mlb.com/official-information/terms-of-use

Status: **not a second independent owner** for Retrosheet or for MLB Official Stats. Any direct MLB feed would require a separate authorized rights review.

### Sports Reference / Stathead — not cleared for commercial model training

Sports Reference's data-use policy restricts use of its materials to build competing databases or train/fine-tune AI and predictive models without permission.

Source: https://www.sports-reference.com/data_use.html

Status: **not eligible for the current commercial Match-Factor training/backtest pipeline absent written permission**.

## Pair conclusion

| Candidate pairing | Owner independence | Rights / coverage status | Decision |
|---|---|---|---|
| Retrosheet + MLB Official Stats / Baseball Savant | Distinct owner groups, but MLB use is not cleared | Retrosheet historical candidate; MLB automated/commercial use requires permission | Not approved |
| Retrosheet + SportsDataIO | Potentially distinct providers, but feed-level upstream independence is unproven | SportsDataIO requires commercial agreement; its history has no point-in-time correction trail | Candidate only; not approved |
| MLB Official Stats + Baseball Savant | Same MLB owner group | Same owner | Reject as a two-owner pair |
| Retrosheet + Sports Reference | Distinct publishers | Sports Reference terms do not clear commercial model training | Not approved |

## Operational safeguards

- No third provider was searched for this pair; the minimum remains two.
- No source was marked approved, restricted or rejected.
- No raw MLB facts may enter verified features, backtests or forecasts until two independent owners are cleared and agree on the same event/fact.
- Retrosheet's published historical data is not to be silently extended into the 2026 season; missing coverage remains missing.
- MLB's 1,528 existing raw history rows with no canonical event keys remain quarantined from the verified path pending doubleheader-safe identity reconciliation.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
