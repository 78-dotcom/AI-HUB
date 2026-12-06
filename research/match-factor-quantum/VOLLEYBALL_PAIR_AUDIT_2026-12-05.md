# Volleyball independent-owner and rights audit — 2026-12-05

## Decision

**No volleyball source pair is admitted to verified research, backtests, or predictions in this pass.** FIVB VIS is the official public-data interface, and FIVB / Volleyball World websites are jointly governed under the same terms ecosystem; they cannot be treated as two independent owners. Genius Sports has official NCAA volleyball data relationships, but this covers NCAA competitions rather than automatically corroborating FIVB international or professional club matches. Independent commercial APIs exist, but the reviewed public material does not prove event-level upstream independence and the complete Match-Factor model-use rights at the same time.

No API keys, free trials, subscriptions, sales enquiries, or imports were initiated. No Supabase migration or source-rights decision was made.

## Required gate

For every factual input, Match-Factor requires two genuinely independent upstream owner groups. FIVB, Volleyball World and official event interfaces must not be counted as separate owners where they share the same rights-holder ecosystem or official event source. Indoor, beach, national-team, professional club, NCAA and lower-division competitions require separate coverage checks. Rights are evaluated separately for collection, storage, model training, prediction generation, public derived outputs and commercial use.

## Provider findings

### FIVB VIS Web Service

FIVB VIS provides third-party applications access to public data about volleyball, beach volleyball and other events, with additional access for registered users. The API documentation includes match lists, live scores, player and team registrations, match statistics and other event information. Public API availability is not a licence for unrestricted commercial model training or betting use.

FIVB event regulations separately define data rights as the right to compile and exploit statistics and other data relating to an FIVB competition. This confirms that data rights are a distinct controlled category; the public VIS technical documentation does not itself grant the six Match-Factor scopes.

- VIS introduction: https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- VIS request list: https://www.fivb.org/VisSDK/VisWebService/RequestList.html
- FIVB Event Regulations: https://www.fivb.com/wp-content/uploads/2024/03/FIVB-Event-Regulations-2023_clean_23062023.pdf
- Owner group: FIVB / relevant competition rights holders.
- Decision: **official-source candidate, not rights-cleared** for commercial model training and betting predictions. No automated extraction or imports.

### Volleyball World

Volleyball World SA operates volleyball.world and related VBW websites. The published terms explicitly identify FIVB and Volleyball World as joint parties to the terms and refer to their websites collectively. FIVB and Volleyball World are distinct legal entities, but the websites and content are governed in a shared rights-holder ecosystem; the public materials do not prove that Volleyball World supplies a separate independently collected event-statistics feed from FIVB VIS.

- Terms of service: https://www.volleyballworld.com/terms-of-service
- Owner group: Volleyball World SA and FIVB rights-holder ecosystem.
- Decision: **do not count as a second independent owner beside FIVB VIS** without a source-by-source provenance statement demonstrating separate event capture and rights.

### Genius Sports / NCAA LiveStats

Genius Sports provides volleyball APIs through its developer platform and states that its NCAA LiveStats relationship covers real-time data across more than 70,000 NCAA games annually, including volleyball across Divisions I, II and III. Its NCAA partnership was extended through 2032; Genius is the official provider of NCAA data to licensed sportsbooks for March Madness and postseason tournaments. Its broader corporate disclosures describe acquiring event data rights from leagues/federations, including professional volleyball, and collecting, distributing and monetizing official sports data.

This is strong evidence of an independent collection/rights operation for specific NCAA competitions, but NCAA coverage does not corroborate FIVB national-team or professional club events. The exact feed's permitted use, storage, model training, betting predictions, derived publication, retention and event coverage must be established by the customer contract.

- Developer Centre: https://developer.geniussports.com/
- NCAA partnership: https://www.geniussports.com/newsroom/ncaa-and-genius-sports-expand-partnership-through-2032/
- Genius official data rights disclosures: https://www.sec.gov/Archives/edgar/data/1834489/000119312526110749/geni-20251231.htm
- Owner group: Genius Sports for its contracted feeds; underlying event rights holders remain relevant.
- Decision: **NCAA volleyball candidate only; not a universal FIVB/Volleyball World second source**. No contract or trial was initiated.

### Volleyball API (DeveloperData.net)

Volleyball API offers indoor and beach volleyball results, set scores, rally-by-rally points and player figures. Its archive advertises historical matches since 2001 for indoor international events, league/cup results since 2009, rally-by-rally data since 2019 and player figures since 2009. Paid plans advertise commercial use, betting/fantasy products and archive/research plans.

Its terms permit using API output in the customer's own work, apps and sites, but prohibit reselling or redistributing the raw data, bulk database reconstruction and building a competing product. The public terms do not expressly authorize model training or internal retention of a historical model-training corpus, and the public documentation does not disclose event/field-level upstream sources. Product-page labels such as "for models" do not replace the operative terms or prove upstream rights.

- API coverage/pricing: https://volleyballapi.com/
- Terms (last updated 2026-10-10): https://volleyballapi.com/terms
- Owner group: DeveloperData.net.
- Decision: **commercial-use candidate, but model-training rights and upstream provenance are not proven**. No account or trial was opened.

### Outlier AS

Outlier advertises 164 volleyball competitions per year, with fixtures, schedules, live set/point scores, event timelines, team/player stats, head-to-head and historical results. Its terms permit API access but prohibit resale, redistribution or sublicensing without prior written consent. The reviewed public materials do not identify upstream data owners for volleyball facts or explicitly grant all Match-Factor model-training and commercial betting-prediction scopes.

- Coverage: https://outliertech.io/coverage/volleyball
- Terms: https://outliertech.io/terms
- Owner group: Outlier AS.
- Decision: **candidate only; event-level provenance and exact model-use rights unresolved**.

### Statorium

Statorium says its multi-sport feeds are collected by its own scouting team using its own software and that it does not buy statistics from third parties. Its public API portfolio includes volleyball. The terms license data to one domain/mobile app and prohibit resale or redistribution without approval. The terms do not expressly establish internal model training, betting prediction generation, derived commercial output and post-termination retention rights. The public coverage pages reviewed do not prove the exact volleyball competitions and event-stat fields required by Match-Factor.

- API and collection methodology: https://statorium.com/
- Terms: https://statorium.com/terms-of-use
- Pricing: https://statorium.com/pricing
- Owner group: JB SOFT LLC / Statorium.
- Decision: **independent-collection candidate, but not rights-cleared or competition-complete on public evidence**.

### VoleInfo

VoleInfo describes itself as an independent information product and says it normalizes records from official federation, competition, confederation and tournament sources. Its own ratings are derived metrics, but the underlying match actions remain sourced statistics. It is therefore a potentially useful normalization/analytics layer, not automatically a second independent source for the underlying event facts. Its public data policy does not itself establish a licence for Match-Factor commercial model training.

- Data policy: https://voleinfo.com/data-policy
- Owner group: VoleInfo for its derived methodology; underlying match facts remain from the cited official sources.
- Decision: **not a second independent factual owner** unless specific independently collected facts and corresponding rights are demonstrated.

### API-Sports and other aggregators

API-Sports, Goalserve and other broad providers advertise volleyball coverage. Their public summaries do not establish, for each KHL-style event/field-level record, who collected the underlying score, rally, player statistic or lineup. An API vendor's separate legal identity is insufficient to prove independent upstream ownership. Require a written source map and exact API licence before considering them.

## Pair assessment

| Candidate pair | Independent upstream evidence | Rights for Match-Factor | Result |
|---|---|---|---|
| FIVB VIS + Volleyball World | Joint terms and same rights-holder ecosystem; independent event capture not established | FIVB data rights are separately controlled; website terms do not grant full model use | Reject as independent pair |
| FIVB VIS + Genius Sports | Distinct collection/rights group for covered NCAA events, but not equivalent competition coverage | Genius contract must specify exact NCAA/volleyball rights; FIVB VIS commercial/model scope unresolved | Not proven for common events |
| Genius Sports + Volleyball API | Separate operators; Volleyball API field-level upstream provenance undisclosed | Genius contract-specific; Volleyball API terms do not expressly grant model-training corpus rights | Not proven |
| Statorium + Volleyball API | Separate operators; API provider's upstream sources unknown | Statorium terms lack explicit model/betting scope; Volleyball API terms restrict bulk database rebuild | Not proven |
| Statorium + Outlier | Separate operator identities, but Outlier volleyball upstream provenance unknown | Both have unresolved model-training / commercial derived-output scopes | Not proven |
| VoleInfo + FIVB VIS | VoleInfo's underlying match actions are sourced from official organizers | VoleInfo policy does not establish independent raw event capture or commercial model rights | Not independent |
| API-Sports / Goalserve + any official source | Upstream data sources not mapped per event/field | Contract and third-party rights unresolved | Not proven |

## Coverage and data-quality requirements

Before any future admission, require competition-by-competition coverage proof for:
- FIVB senior national-team events, World Championships, Nations League and Olympic events;
- continental confederation competitions;
- professional club leagues and cups;
- NCAA divisions I, II and III;
- beach volleyball tours and events;
- men's, women's and youth competitions.

Required event facts include canonical tournament/match/team/player IDs, match date and local timezone, venue, indoor/beach classification, best-of format, set scores, rally-by-rally point sequence where available, player rotations, substitutions, timeouts, service/attack/block/dig/receive statistics, match status and corrections. Distinguish abandoned, forfeited, walkover and completed matches. Missing data must remain missing, not be coerced to zero. Preserve source-specific IDs, raw payload hashes, capture timestamps, point-in-time corrections and missingness by field.

## Required next evidence

1. Request FIVB written permission / API licence covering collection, storage, model training, prediction generation, public derived outputs and commercial use for each competition category.
2. Request a Genius Sports volleyball feed schedule identifying the exact competitions, event fields, rights scope, retention, model use, betting analytics and derived publication rights.
3. Request Volleyball API field-level upstream provenance and written clarification that paid Archive/Complete plans permit internal retention, model training, backtesting, betting predictions and commercial derived outputs; clarify third-party rights.
4. Request Statorium's competition list and written volleyball order form explicitly covering all six Match-Factor rights scopes.
5. Request Outlier's volleyball field-level provenance, historical correction semantics and model/betting/commercial rights.
6. Only after written evidence, reconcile exact event-level facts between two proven independent upstream owner groups for the same competitions. Do not seek a third source.
7. Keep all current volleyball sources excluded from verified research, backtests and predictions pending authorized human rights review.

## Final status

**Volleyball: no approved pair. No data admitted. No imports run. No rights decision entered.** This is a research assessment of published materials, not legal advice or a formal rights approval.


## Architecture update — primary source plus independent QC control

This audit was originally written under the earlier rule requiring two independent owners for every verified fact. Match-Factor's current proposed architecture is now **one rights-approved primary source plus a separate independent control source used for scoped QC audits**. Accordingly, the earlier pair tables and "no pair admitted" conclusions are historical candidate assessments, not the current ingestion contract.

Do not infer that any provider in this audit is now approved. Re-evaluate each candidate for its role:
- primary feed: exact rights for collection, storage, model training, prediction generation, derived commercial outputs and retention;
- control feed: independent upstream provenance for the audited fields, plus rights to perform QC comparison and retain audit evidence.

Use `INDEPENDENT_QC_CONTROL_CANDIDATES_2026-12-05.md` and `SPORTSDATAIO_PROVIDER_QUALIFICATION_2026-12-05.md` for the current candidate assessment. All sources remain fail-closed pending written rights review, field-level provenance, feed-depth validation and human approval.
