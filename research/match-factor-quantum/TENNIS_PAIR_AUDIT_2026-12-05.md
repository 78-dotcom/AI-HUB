# Tennis independent-owner and rights audit — 2026-12-05

## Decision

**No tennis source pair is admitted to verified research, backtests, or predictions in this pass.** The ATP, WTA and ITF have separate governing/rights-holder groups, but their public sites are not open commercial data feeds. Licensed providers exist, yet the reviewed public materials do not establish two providers with both independent match-level upstream provenance and the full Match-Factor rights scope. A provider's claim of being independent is not enough where it does not identify the upstream source of each dataset.

No API keys, free trials, subscriptions, sales enquiries, or imports were initiated. No Supabase migration or source-rights decision was made.

## Required gate

For every factual input, Match-Factor requires two genuinely independent upstream owner groups. Mirrors, aggregators and vendors using the same tour feed count once. For tennis, each ATP, WTA, Challenger, ITF and lower-tour competition must be evaluated separately; coverage of one circuit does not establish a second source for another. Rights are evaluated separately from ownership and match-level agreement.

## Tour and governing-body sources

### ATP Tour

ATP's terms restrict website content to individual non-commercial informational use. Commercial, gambling and wagering use requires express prior written permission. Systematic retrieval of scores, statistics and rankings to compile a database is prohibited without prior written permission.

- Terms: https://www.atptour.com/en/terms-and-conditions
- Ownership group: ATP Tour.
- Decision: **not eligible on public website terms** for automated commercial model use. Publicly visible match pages are not permission to ingest them.

### WTA

WTA terms prohibit automated or mass collection absent separate written permission. Stats Perform is identified as the official WTA data supplier and holds an exclusive official WTA data/live-video partnership. The published WTA-specific terms for licensed Stats Perform data restrict sublicensing and onward supply, impose match/player discontinuation requirements in integrity cases, and distinguish official WTA Data from unofficial data.

- WTA terms: https://www.wtatennis.com/terms-and-conditions
- Stats Perform / WTA partnership: https://www.wtatennis.com/news/3812740/stats-perform-extends-exclusive-official-rights-partnership-with-the-wta
- Stats Perform WTA overview: https://www.statsperform.com/wta/
- WTA data terms: https://www.statsperform.com/legal/wta-terms-conditions/
- Ownership group: WTA; Stats Perform is its official data partner.
- Decision: **not eligible on public website terms**. A separate Stats Perform agreement must be inspected for storage, model training, derived betting outputs, commercial publication, retention, and any restrictions on mixing official and unofficial data.

### ITF

ITF public terms reserve copyright/database rights and prohibit systematic extraction, reuse, redistribution and database creation absent express written consent. The ITF also operates licensing arrangements for live scoring rights, sometimes via appointed third parties. Tournament-level PAT (player analysis technology) data has separate internal coaching-only constraints and must not be used or supplied for betting/gambling absent written pre-approval.

- ITF player support terms: https://playersupport.itftennis.com/Help/TermsOfUse
- ITF World Tennis portal terms: https://contentportal.itftennis.com/terms_and_conditions
- ITF tournament rules example: https://www.itftennis.com/media/8993/itf-masters-regulations.pdf
- Ownership group: ITF / relevant tournament and rights holders.
- Decision: **not eligible on public terms** for this automated commercial pipeline. ITF event-level and tournament-specific rights must be resolved separately.

### Tennis Data Innovations (ATP results portal)

The official Tennis Data results portal is operated by Tennis Data Innovations Operations (UK) Limited. Its terms state that the Tennis Data database is jointly owned by affiliated Tennis Data Innovations Database entities. Commercial use requires a licence. The terms expressly prohibit scraping/text-data mining for betting, odds feeds, statistical model or AI development/training/validation without permission.

- Terms: https://results.tennisdata.com/en/terms-and-conditions
- Ownership group: Tennis Data Innovations affiliated entities / ATP data rights ecosystem.
- Decision: **exclude absent a specific written licence**. Do not count this portal as an independent provider from ATP for the same ATP match records.

## Licensed and independent provider candidates

### Sportradar Tennis

Sportradar states it collects tennis data independently; its documentation says official data is supplied for ATP tournaments only. Coverage levels vary by match. This is useful evidence of a separate collection operation for ATP, but it does not automatically grant the rights needed for Match-Factor. Sportradar's current general terms restrict copying, derivatives and uses outside authorized display on contracted properties; they also restrict use of its AI models/outputs and related IP to develop or train AI/ML systems. A specific tennis order form and any sport-specific addendum would need review.

- Tennis API FAQ: https://developer.sportradar.com/tennis/v2/reference/faq
- General terms: https://developer.sportradar.com/sportradar-updates/page/terms-and-conditions
- Ownership group: Sportradar, with ATP official-data status for ATP tournaments.
- Decision: **independent collection candidate for ATP event facts; rights not cleared for Match-Factor model training and commercial predictions on public terms**. Do not infer the same coverage for WTA, Challenger or ITF.

### TennisData.App

The provider's API exposes ATP and WTA match lists, statistics, point-by-point data, odds movements and player history. Its current terms expressly allow users to store, process, combine and analyze lawfully obtained API data for commercial purposes and to train/test/evaluate statistical and machine-learning models; original derived outputs may be commercially exploited. It prohibits raw dataset redistribution and does not transfer third-party rights it does not own or license.

The public terms do not identify upstream data owners or provenance by event/field. This prevents a finding that its records are independent of Sportradar, tour feeds, Tennis Data Innovations or another vendor. API terms and permitted use do not cure unknown third-party source rights.

- API docs: https://tennisdata.app/tennis-api/docs/
- Terms: https://tennisdata.app/terms/
- Ownership group: TennisData.App operator (exact corporate legal entity and upstream source chain still to be verified).
- Decision: **promising rights candidate, but upstream provenance and third-party rights are unverified**. No data admitted.

### AcesAPI

AcesAPI describes itself as independent and unaffiliated with ATP/WTA. It says results, draws, player records and rankings come from public data, while surfaces and derived metrics are maintained/calculated by the provider. Public materials do not identify exact source endpoints or upstream owners for individual records, nor provide enough rights detail for each third-party data element.

- Provider overview: https://acesapi.com/
- Ownership group: AcesAPI operator.
- Decision: **candidate only**. Need field-level provenance, source rights, retention and model-use terms. Do not count as an independent second source beside another aggregator whose source chain is equally opaque.

### TennisData / results.tennisdata.com

This is an official ATP results portal operated by Tennis Data Innovations Operations and its affiliates. Its terms prohibit scraping, data mining and model development/training/validation for betting absent a licence. It is not a separate independent owner from ATP's own data-rights ecosystem.

- Terms: https://results.tennisdata.com/en/terms-and-conditions
- Decision: **exclude absent written licence; not an independent second owner for ATP facts**.

### TennisDB / Jeff Sackmann datasets

TennisDB states that some historical ATP/WTA material originates from Jeff Sackmann's open datasets under CC BY-NC-SA 4.0. That licence is non-commercial and share-alike; it cannot be used as a commercial Match-Factor source without separate permission or a different qualifying licence. TennisDB is therefore not a general-purpose commercially reusable second source. The upstream dataset's own owner/author and provenance must also be preserved.

- TennisDB terms: https://tennis-db.com/terms
- Jeff Sackmann ATP dataset: https://github.com/JeffSackmann/tennis_atp
- Jeff Sackmann WTA dataset: https://github.com/JeffSackmann/tennis_wta
- Decision: **exclude from commercial prediction pipeline on the stated CC BY-NC-SA basis**.

### Tennis Explorer and other result aggregators

Public result pages or no-login endpoints do not establish rights for systematic collection, storage, model training or commercial betting use. They also commonly aggregate data from undisclosed sources. Do not treat them as independent owners without a documented upstream source map and an applicable licence.

## Pair assessment

| Candidate pair | Independent upstream evidence | Rights for Match-Factor | Result |
|---|---|---|---|
| ATP site + Tennis Data Innovations | Same ATP data-rights ecosystem | Both require written commercial/data-mining permission | Reject |
| WTA site + Stats Perform | Stats Perform is official WTA data partner | WTA site blocks automation; vendor-specific licence not reviewed for all scopes | Not proven |
| Sportradar + TennisData.App | Separate operator identities; TennisData.App event-level source map absent | Sportradar model-use scope unresolved; TennisData.App rights comparatively permissive but third-party rights unresolved | Not proven |
| Sportradar + AcesAPI | AcesAPI says public sources but no field-level upstream map | Sportradar scope unresolved; AcesAPI third-party rights incomplete | Not proven |
| TennisData.App + AcesAPI | Two provider brands, but upstream independence for the same event/fact not documented | TennisData.App rights promising; AcesAPI rights/provenance incomplete | Not proven |
| Jeff Sackmann / TennisDB + any commercial provider | Open datasets carry CC BY-NC-SA 4.0 and are not commercially reusable as-is | Commercial rights absent | Reject |
| ITF site + public result aggregator | Aggregator provenance unknown | ITF prohibits systematic extraction absent permission | Reject |

## Coverage and data-quality requirements

Before any future admission, require event-level coverage proof for ATP Tour, Challenger, WTA, ITF and relevant lower tours separately. Capture:
- canonical tournament, round, match, player and event IDs;
- surface, indoor/outdoor, scheduled and actual start times, retirement/walkover/abandonment status;
- set scores and point-by-point facts where available;
- match statistics and serve/return metrics;
- player identity and historical ranking snapshots as-of the match date;
- source-specific IDs, raw payload hashes, capture timestamps, correction/version history and missingness.

Do not infer missing stats as zero. Distinguish retirement, walkover, default, abandoned and completed matches. Point-in-time ranking and player-form data must not include post-match corrections or future records.

## Required next evidence

1. Obtain written Sportradar tennis terms/order form specifying each circuit, storage/retention, model training, betting prediction generation, public derived outputs, commercial use, correction history and any third-party restrictions.
2. Obtain TennisData.App legal entity details and a field-by-field upstream provenance statement, including rights to use source data for model training and betting-related outputs; clarify whether the licence covers ATP/WTA/Challenger/ITF separately.
3. Obtain equivalent upstream provenance and full commercial/model-use terms from AcesAPI before treating it as a candidate.
4. For every candidate pair, prove two independent upstream owner groups for each specific match/fact and reconcile exact events before any import.
5. Keep all existing tennis sources marked unreviewed/held until an authorized human reviewer records the formal six-scope decision.

## Final status

**Tennis: no approved pair. No data admitted. No imports run. No rights decision entered.** This is a research assessment of published materials, not legal advice or a formal rights approval.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
