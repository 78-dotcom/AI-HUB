# Match-Factor research data QC — 2026-12-07

## Runtime connection

The protected Supabase research RPC is live on Render service `mfq-quantum-lab`. The final startup smoke passed for all eight directions. Every returned bundle and row is stamped `prediction_eligible=false`.

| Direction | Research observations | Entity history rows |
|---|---:|---:|
| NHL | 241 | 11,236 |
| NBA | 92 | 9,679 |
| KHL | 37 | 835 |
| Football | 1,387 | 7,248 |
| Tennis | 35 | 10 |
| American football (NFL + NCAA) | 81 | 2,190 |
| Volleyball | 5,200 | 52 |
| MLB | 35 | 1,528 |

These are accessible research records, not verified prediction inputs.

## Independent-source audit

The required historical-data standard is at least three genuinely independent upstream owners for the same canonical event/fact. Mirrors, wrappers and republishers are not separate sources.

- **Zero** canonical entity-match history groups currently have three mapped independent owners.
- **Zero** research fact groups remain at three owners after excluding explicitly provisional owner mappings.
- The initial 29 football fact groups that appeared to have three owners were all Bundesliga final-score records for Borussia Mönchengladbach. Their third owner was `wikipedia_community`; the owner registry explicitly says its row-level independence review is provisional and it must not enter verified views. They therefore have only two eligible owner groups at present.
- Football currently has 294 fact groups with two mapped owners, 624 with one mapped owner, and 19 with no mapped owner. The increase in one-owner groups includes the newly mapped Football Charts Chinese Super League dataset; its owner identity is recorded, but its upstream lineage is still provisional and it does not count toward the three-source threshold.
- American football combines source labels `NFL` and `NCAA_FOOTBALL` into one Match-Factor direction; the RPC returns 81 observations and 2,190 history rows for that combined direction. Football also includes the legacy `MAJOR_FOOTBALL` observation label.\n- Volleyball has 5,200 research observations, but 5,178 come from one UW-Madison-hosted 2019 NCAA women's dataset whose upstream owner is not yet mapped. This is not multi-source corroboration.
- `quality_status='cross_checked'` is not equivalent to the three-independent-owner standard. Several such groups have only one or two distinct owner mappings, or have missing lineage.

## Source-owner corrections

- The OpenFootball England 2025–26 source is mapped to the existing `openfootball_project` owner because its repository is within the OpenFootball GitHub project. It is not counted as a second OpenFootball source.
- The Football Charts Zenodo dataset is mapped to its identified creator/publisher, Damir Devetak / Football Charts. Dataset identity and CC BY 4.0 attribution are recorded; row-level upstream match-data lineage remains unverified, so this owner is **not** counted toward independent-source quorum until reviewed.
- Wikipedia's owner remains provisional and excluded from verified-source quorum.

## Eligibility decision

**No historical row is promoted to the verified prediction/backtest set by this audit.** Keep the fail-closed gate in place until:
1. canonical event/fact identity is complete;
2. source URL and retrieval/capture timestamps are present;
3. each source is mapped to an upstream owner;
4. source dependency/lineage is reviewed for the specific data field;
5. three independent owners agree on the exact fact;
6. discrepancies and date/timezone conflicts are resolved.

Live match research may use a single reliable primary source where appropriate, but must be labelled with its actual provenance and must not be confused with verified historical training data.
