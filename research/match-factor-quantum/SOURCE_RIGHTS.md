# Match-Factor source-rights clearance

This is a mandatory gate separate from source ownership, source reliability and
the one-Primary plus independent-Control QC policy. A source may be technically public,
enabled in the registry, or owned by an official league and still be ineligible
for a particular use.

## Required scopes for the prediction pipeline

A source is eligible for the Match-Factor prediction views only when its latest
explicit rights review is **approved** and includes every scope below:

- `collection` — the planned retrieval method and frequency are permitted.
- `storage` — retaining the fields and snapshots in the project is permitted.
- `model_training` — using the data to train or update models is permitted.
- `prediction_generation` — using the data to calculate forecasts is permitted.
- `public_output` — publishing derived prediction outputs is permitted.
- `commercial_use` — the intended commercial context is permitted.

`redistribution` is tracked separately and is not required by the prediction
views; raw provider data must not be redistributed unless that scope is also
explicitly approved.

An approval for only some scopes is valid review metadata but does not make the
source eligible for the prediction pipeline. Missing review records are
`unreviewed`, not approved. No source is auto-approved by migration or by its
`enabled` flag.

## Evidence required for each decision

Each append-only review record contains:

- source ID;
- decision: `approved`, `restricted` or `rejected`;
- exact permitted-use scope list;
- timezone-aware review timestamp;
- reviewer identity;
- direct HTTPS terms, licence or written-permission evidence URL;
- concise review notes describing covered dataset/fields, collection method,
  storage, derived use, public output and commercial context.

A URL or a public webpage is evidence to inspect, not proof by itself that the
specific project use is lawful. If the terms are ambiguous, conflicting,
outdated, prohibit the use, or do not cover the actual fields and collection
method, do not approve the source. Seek written permission or use another
provider. Do not infer permission from free access, robots.txt, API availability,
a CC0 label on unrelated material, or an upstream aggregator's claims.

## Current source triage

The feature branch includes an operational-hold migration for nine
sources whose published terms raise material questions about the planned
Match-Factor collection, storage, model-training, prediction and commercial
use. The migration disables ingestion for these sources and preserves the
preliminary terms-risk note and evidence URL in the source limitations field.
**It does not insert an `approved`, `restricted` or `rejected` rights-review
record.** Those are formal decisions and may be entered only by an authorized
human reviewer after reviewing the exact provider terms, dataset, fields,
collection method and intended uses.

Sources placed on operational hold pending that review:

- **NBA Official Injury Report, NBA.com Game Recaps and NBA.com Stats** — NBA.com
  Terms of Use contain specific restrictions on NBA Statistics, gambling-related
  use, commercial products and regularly updated databases absent express
  consent.
- **LiveScores Football Results Archive** — published terms raise concerns
  about commercial reuse, data mining and automated extraction.
- **football-data.co.uk** — its fair-use notice appears to limit free files to
  private individual personal betting or academic research and exclude
  commercial and AI data-training projects.
- **TennisMyLife Match Database** — its public terms appear to limit use to
  personal, educational and non-commercial research; commercial model training
  and monetized predictions may require prior written permission.
- **Volleyball API Free Results Feed** — its terms appear to restrict bulk
  downloads used to rebuild a database or build a competing product.
- **Flashscore / Livesport** — its official Terms of Use raise restrictions on
  commercial use, automated requests, scraping, aggregation/recreation and
  substantial database extraction without express consent. Source:
  https://www.flashscore.com/terms-of-use/.
- **UEFA.com** — its official terms raise restrictions on systematic database
  collection, automated scraping and use of content to develop or train
  software, models, algorithms or AI tools. Source:
  https://www.uefa.com/termsconditions/.

These are conservative operational holds, not legal determinations and not
formal rights-review decisions. The rights status remains `unreviewed` until
an authorized human reviewer records a decision in the append-only review log.
The default rights gate excludes every unreviewed source from prediction
eligibility, regardless of its operational `enabled` flag.

**OpenLigaDB — strong approval candidate, but not yet approved in the project registry.**
Its official data-license page states ODbL 1.0 and explicitly permits commercial
use, including paid products. Public attribution is required. Share-alike applies
if a modified database is publicly redistributed; the provider's FAQ says
internal storage alone does not trigger share-alike and that models, parameters
and forecasts calculated from the data are the application's own work. The
license does not cover club logos, crests or externally hosted icons. The English
license page is a courtesy translation; the German version is authoritative.
The separate API terms currently allow free, unauthenticated access (the API Swagger states no API key or registration and a 60-requests/minute/IP ceiling, which is not a target rate), but require
conservative retrieval: use `getlastchangedate` for cheap polling, fetch full
data only after changes, cache responses, use exponential backoff for 429/5xx,
send a meaningful User-Agent, and keep live polling to at most one request every
30–60 seconds per league (much less often outside live matches). The API Swagger
currently states 60 requests/minute/IP, but that ceiling is not a target rate.
OpenLigaDB says results are user-entered, not imported from third-party
databases, with no editorial review, no accuracy warranty and no public
immutable change history. Its API terms also warn against using the feed where
an incorrect entry could cause harm; applying that clause to betting-related
analysis requires explicit human review, so this source remains unapproved. Our importer stores raw payloads and capture timestamps, does not fetch logos,
now sends a contact-bearing User-Agent and retries 429/5xx responses with
exponential backoff. It remains a one-off historical-season importer, not a
scheduled live poll. Any future recurring/incremental sync must use
`getlastchangedate`, cache responses and maintain per-league request pacing.
Collection remains blocked until the six-scope rights review is recorded. Sources: [ODbL license](https://www.openligadb.de/en/license),
[API terms](https://www.openligadb.de/en/terms-of-use),
[API Swagger](https://api.openligadb.de/index.html).

**OpenFootball — CC0 candidate, but row-level provenance remains to be reviewed.**
The official repositories state that their data and scripts are dedicated to
the public domain under CC0-1.0. The `football.json` README says its generated
JSON is built from upstream Football.TXT datasets in the country repositories;
those generated JSON files and their Football.TXT source repositories are one
OpenFootball owner group, not independent sources. CC0 permits commercial use
to the extent the affirmer holds the relevant rights; the exact provenance of
individual Bundesliga records still needs review. Sources:
[football.json README](https://github.com/openfootball/football.json),
[Germany dataset](https://github.com/openfootball/deutschland),
[CC0 license](https://github.com/openfootball/football.json/blob/master/LICENSE.md).

**Football pair and owner independence.** OpenLigaDB states that its match data
is entered by its own registered users and that it imports nothing from
third-party databases. OpenFootball maintains its own Football.TXT contribution
repositories. This supports treating OpenLigaDB and OpenFootball as distinct
upstream owner groups, while still requiring exact event matching and
row-level provenance checks; it does not make two OpenFootball mirrors or
generated files separate owners. A live Supabase comparison on 2026-12-05 found 294 exact
2025/26 Bundesliga event/fact/value matches, zero conflicting values, and no
2026/27 overlaps in the currently stored observations. This is candidate
reconciliation evidence only, not a rights approval or a verified prediction
sample. The OpenLigaDB API terms' accuracy-risk restriction requires authorized
human review for betting-oriented use; OpenFootball's row-level provenance also
remains to be reviewed. Do not seed an `approved` review automatically: an
authorized human reviewer must record the six scopes and attribution/rate-limit
implementation decision. See
[FOOTBALL_PAIR_AUDIT_2026-12-05.md](FOOTBALL_PAIR_AUDIT_2026-12-05.md).

KHL.ru and KHL Webcaster map to the same owner and no unrestricted bulk-reuse
licence has been confirmed. They remain unapproved.

## Rights-review queue by sport

The live source registry currently maps 21 source records to 15 upstream-owner
groups. These mappings are not rights approvals. The first review queue is:

| Direction | Mapped source groups | Current blocker |
|---|---|---|
| Football | OpenFootball; OpenLigaDB | OpenFootball's CC0 declaration needs upstream Football.TXT provenance review; OpenLigaDB needs ODbL attribution/share-alike and API fair-use implementation review. |
| Tennis | ATP Tour; WTA; ITF | Separate official owners exist, but collection, retention, model use and commercial prediction scopes have not been approved. Match-level coverage also varies. |
| KHL | KHL.ru and KHL Webcaster | Both map to the same owner group; they cannot form an independent Primary-Control pair for overlapping fields. No unrestricted bulk-reuse licence is recorded. |
| NHL | NHL.com Stats and NHL EDGE | Both map to the same owner group; they cannot form an independent Primary-Control pair for overlapping fields. Automated collection permission remains unresolved. |
| MLB | MLB Official Stats and Baseball Savant | Both map to the same owner group; they cannot form an independent Primary-Control pair for overlapping fields. Rights for automated collection and commercial prediction use remain unreviewed. |
| Volleyball | FIVB VIS and Volleyball World | Both map to the same owner group; they cannot form an independent Primary-Control pair for overlapping fields. Public-field access and intended use require review. |
| NBA | NBA-owned sources | Disabled for Match-Factor betting analysis; no eligible alternative owner group is currently mapped. |
| NFL / NCAA | NFL official source; NCAA.com / CFP sources | Different owner groups exist, but coverage is not equivalent: CFP rankings are not a second game-stat/results feed. Source-use rights and second-owner match coverage remain incomplete. |

Priority is to review the two football source licences and actual row-level
provenance, then identify genuinely independent licensed match-data providers
for NHL, NBA, KHL, tennis, volleyball, MLB and American football. Do not treat
multiple brands under one owner as separate sources and do not seek a third
owner.

## Additional independent-owner and rights findings (2026-12-05)

This pass evaluates the other seven directions as well as the football pair.
A candidate is not an approved source merely because it has an API, a free
download, or a separate website. Ownership, row-level provenance, exact use
scopes and event-level agreement remain separate checks.

### American football (NFL and NCAA — one Match-Factor direction)

NFL and NCAA football remain separate competition datasets. A provider for
college football cannot corroborate an NFL event, and vice versa.

- **CollegeFootballData (CFBD), operated by Rad Sports Analytics LLC**, has
  strong NCAA rights terms: its Terms effective 2026-08-12 expressly permit
  commercial applications, private caching/storage, historical analysis,
  backtesting, feature engineering, model training and commercialization of
  independently created predictions. Raw API data may not be redistributed as
  a standalone dataset or feed. Its game and box-score APIs are for college
  football; CFBD is not an NFL second source. API key and quota apply.
  Sources: https://collegefootballdata.com/terms and
  https://api.collegefootballdata.com/data-availability.
- **nflverse** publishes most data releases under CC BY 4.0, while FTN data
  is CC BY-SA 4.0 as of October 2026. The licence is feed-specific. Its
  play-by-play pipelines scrape/curate upstream data and its documentation
  identifies several origins across feeds (including NFL Next Gen Stats,
  FTN and Pro-Football-Reference). It cannot be counted as an independent
  owner for a fact when its feed traces to that same upstream provider.
  Sources: https://github.com/nflverse/nflverse-data and
  https://github.com/nflverse/nflfastR.
- **SportsDataIO** says commercial licences can cover storage, model inputs
  and derived analytics, but its Discovery Lab is personal/non-commercial.
  The intended Match-Factor use requires a commercial agreement. Public
  materials do not disclose sufficient event-level upstream provenance for
  its NFL/NCAA feeds, so it remains a candidate only.
  Sources: https://sportsdata.io/help/data-rights-and-licensing-questions,
  https://sportsdata.io/help/historical-data-integration-guide.
- **GridIron Data** documents ESPN as the source for schedules, stats and
  lines; ESPN/Sleeper for injuries; nflverse for depth charts/inactives; and
  nflverse/Pro-Football-Reference for snap counts. Its commercial licence
  permits certain model and output uses, but it is not an independent second
  owner for those underlying ESPN/nflverse/PFR facts.
  Source: https://www.gridirondata.com/pages/docs.html.
- **NFLMeta** explicitly excludes model training/fine-tuning and systematic
  extraction under its published terms, so it is not eligible for the current
  Match-Factor historical training/backtest pipeline.
  Sources: https://nflmeta.org/api-docs/commercial-use and
  https://nflmeta.org/terms.

CFBD and nflverse are not a pair for the same event: they cover different
competitions. SportsDataIO is a possible second provider for either competition,
but no feed-level provenance or commercial agreement has been established.
No rights-cleared Primary + independent Control assignment is approved for NFL or NCAA football. No API key, free trial,
paid subscription, sales enquiry or import was made. See
[AMERICAN_FOOTBALL_PAIR_AUDIT_2026-12-05.md](AMERICAN_FOOTBALL_PAIR_AUDIT_2026-12-05.md)
for the full feed-by-feed audit.
### MLB

- **Retrosheet** explicitly permits desired use of its supplied information,
  including commercial products, subject to a prominent attribution/copyright
  statement. Its official CSV download page currently identifies game-level
  coverage from 1897–2025; its main collection page lists AL/NL play-by-play
  through 2025 and NL box-score coverage through 2024 (AL through 2025).
  This is a strong historical candidate, but it does not supply a current 2026
  season feed in the reviewed CSV coverage.
  Sources: https://www.retrosheet.org/downloads/csvdownloads.html,
  https://www.retrosheet.org/downloads/csvoverview.html,
  https://www.retrosheet.org/downloads/othercsvs.html.
- MLB Official Stats and Baseball Savant remain the same MLB upstream-owner
  group. They cannot form an independent Primary-Control pair for overlapping fields. MLB.com
  terms restrict automated collection and commercial reuse absent the
  necessary permission. Source:
  https://www.mlb.com/official-information/terms-of-use.
- **SportsDataIO** offers MLB feeds and says commercial licences can cover
  storage, model inputs and derived analytics. Its Discovery Lab is
  non-commercial only; the Match-Factor use requires a commercial agreement.
  Its public materials do not disclose sufficient feed-level upstream
  provenance to establish independence from MLB/MLB Stats. It is a candidate,
  not an approved second owner. Sources:
  https://sportsdata.io/help/data-rights-and-licensing-questions,
  https://sportsdata.io/help/historical-data-integration-guide.
- Sports Reference's data-use policy restricts use of its material to build
  competing databases or train/fine-tune AI and predictive models without
  permission. It is not cleared for the current commercial pipeline.
  Source: https://www.sports-reference.com/data_use.html.

No rights-cleared Primary + independent Control assignment is approved for MLB match history. Retrosheet
plus SportsDataIO is only a possible pairing pending a commercial agreement,
feed-level upstream provenance and event/fact reconciliation. Retrosheet's
historical coverage must not be silently extended into 2026. See
[MLB_PAIR_AUDIT_2026-12-05.md](MLB_PAIR_AUDIT_2026-12-05.md).
### NHL

- NHL.com Terms prohibit unauthorized automated scraping/harvesting and limit
  NHL Content to personal, non-commercial informational use absent written
  permission. The existing NHL.com Stats and NHL EDGE records therefore remain
  one owner group and are not cleared for the planned automated commercial
  pipeline. Source: https://www.nhl.com/info/terms-of-service.
- **Puck Nightly** publishes its own xG, GSAx and other model-derived analytics
  under CC BY 4.0, including commercial reuse with attribution. However, its
  own methodology states that scores, play-by-play, shot locations, box scores,
  shifts, rosters and standings come from NHL public feeds. Therefore it may
  be a separate owner for its own derived analytics only; it is NOT an
  independent second owner for NHL scores, shots or raw box-score facts.
  Sources: https://pucknightly.com/data-license and
  https://pucknightly.com/methodology.
- No second owner for raw NHL game facts is approved in this pass. Keep
  automated NHL collection blocked until written permission or an independently
  licensed feed is documented.

### NBA

- NBA.com Terms identify NBA Media Ventures and related NBA entities as
  operators and prohibit public/commercial reuse of Basketball Content without
  written permission; NBA Statistics have additional restrictions. Source:
  https://www.nba.com/termsofuse.
- Sports Reference's data-use policy expressly prohibits using its material
  to build competing databases or train/fine-tune AI and predictive models
  without permission. Source: https://www.sports-reference.com/data_use.html.
- The large Kaggle NBA history dataset labelled CC0 is described by its
  downstream consumers as derived from NBA.com box scores. It is not a
  separate independent upstream owner from NBA.com. Do not count it as a
  second source. A separately hosted CSV or Kaggle mirror does not change
  provenance.
- No pair of rights-cleared, genuinely independent owners for NBA box-score
  facts is established. Keep the NBA model-data gate closed pending a suitable
  licensed source or written permission.

### KHL

- KHL.ru and KHL Webcaster remain the same upstream owner.
- IceStat explicitly says its schedule, results and box scores come from
  khl.ru. It is an independent analytics project, but not an independent
  upstream owner for those underlying game facts. Source:
  https://icestat.ru/en/.
- Ice Hockey API advertises deep KHL historical coverage, and SportStatsAPI
  advertises a KHL feed; their commercial-use, retention, model-training and
  redistribution scopes have not been established here. SportStatsAPI's free
  tier is described as non-commercial. Do not ingest either without a
  source-specific licence review. Sources: https://icehockeyapi.com/leagues/lg_r92era2x
  and https://sportstatsapi.com/coverage/hockey/russia/khl/.
- No approved independent second owner for KHL game facts is established.

### Volleyball

- FIVB VIS and Volleyball World are mapped to the same FIVB/VBW owner group.
  The Volleyball World terms grant only personal, non-commercial use and
  prohibit scraping, caching, storing or redistributing content absent
  authorization. Source: https://www.volleyballworld.com/terms-of-service.
- Volleybox terms prohibit scraping/harvesting without permission and state
  that platform content is owned by Volleybox or its licensors. It is not an
  approved bulk-history source. Source: https://volleybox.net/terms.
- The Volleyball API free feed prohibits bulk database reconstruction and
  competing-product use (already blocked in the rights queue).
- No second rights-cleared independent owner for persistent volleyball
  match history is established.

### Tennis

- ATP Tour, WTA and ITF are distinct official owner groups, but each must be
  reviewed separately for automated collection, storage, model training,
  derived predictions and commercial use. Public visibility is not approval.
- TennisDataset.com advertises a no-login 30-day sample under CC BY 4.0 and a
  much larger paid archive. This is a candidate for limited sample evaluation,
  not a blanket approval: the exact downloadable file, attribution, source
  provenance and whether its factual rows are independently compiled must be
  inspected before it is counted as a second owner. Source:
  https://tennisdataset.com/.
- Tennis Abstract / Sackmann-derived data carries CC BY-NC-SA 4.0 restrictions
  in the reviewed dataset licence and is not suitable for the intended
  commercial pipeline. Tennis Data's terms expressly prohibit commercial use
  without a licence and prohibit scraping/data mining for betting or model
  training. Sources: https://github.com/ryantjx/tennis-match-data/blob/main/DATA_LICENSE.md
  and https://results.tennisdata.com/en/terms-and-conditions.
- No rights-cleared Primary + independent Control assignment is approved yet for tennis match history.


### Follow-up coverage and source-origin checks (2026-12-05)

- **Retrosheet MLB coverage boundary:** the latest published CSV/game-log collection covers 1897–2025; its play-by-play coverage is listed through 2025, and box-score coverage for the NL through 2024 and AL through 2025. It is a commercially usable historical candidate with required attribution, but it does not currently establish 20 latest 2026 games per MLB team. Keep it as a 2025-and-earlier historical candidate, not a current-season replacement. Sources: https://www.retrosheet.org/ and https://www.retrosheet.org/downloads/csvdownloads.html.
- **NFL/NCAA provenance:** nflfastR describes itself as scraping NFL play-by-play and cites historical JSON play-by-play and other contributors as inputs. Its CC BY 4.0 label therefore must be checked per feed/release and does not by itself prove a second upstream owner distinct from NFL. CFBD's commercial terms are unusually clear, but public downstream methodology confirms some users take all game/drive/play data directly from CFBD; it does not establish CFBD's row-level origin. Use CFBD as a strong rights candidate and require its data dictionary/source lineage before counting it as an independent owner against NCAA/NFL official records. Sources: https://github.com/nflverse/nflfastR and https://collegefootballdata.com/terms.
- **NBA independent analytics:** Hoops Nightly's original analytics are CC BY 4.0 for commercial reuse, but its terms prohibit automated access to the site without written agreement and its licence excludes underlying scores, box scores, play-by-play, schedules, rosters and injury reports. It can only be considered for its own derived metrics through an authorized dataset/API path; it is not a second owner for raw NBA game facts. Sources: https://hoopsnightly.com/data-license and https://hoopsnightly.com/terms.
- **Tennis open data candidate:** Valuebetennis publishes ATP/WTA settled match results and recorded opening/closing Pinnacle prices for 2021–2026 under CC BY 4.0, including commercial reuse with attribution. Its own methodology identifies tennis-data.co.uk, Jeff Sackmann, ATP/WTA rankings and Pinnacle among its inputs. Consequently it is a useful candidate for a licensed odds/compiled-data audit, but not automatically an independent second owner for results sourced from those upstream datasets. Row-level lineage and the publisher's rights to relicense every field must be confirmed. Sources: https://www.valuebetennis.com/en/donnees.htm and https://www.valuebetennis.com/en/methodologie.htm.
- **Tennis Data Innovations official results site:** its terms identify the Tennis Data Innovations database affiliates as owners of the Tennis Data and prohibit commercial use, scraping and data mining for betting or model development without a licence. Do not treat it as an open second source. Source: https://results.tennisdata.com/en/terms-and-conditions.
- **NHL/NBA derived analytics have the same publisher:** Puck Nightly and Hoops Nightly are both published by CR OU OÜ. Their independently calculated analytics may be useful for their own metric classes, but they are one owner group across the publisher's properties and their underlying league-feed facts retain the league's terms. Do not count the two sites as separate owners.


### Cross-sport API provider candidates (2026-12-05)

- **DunkAPI / OWSH Unlimited LLC**: its current terms allow storage, derived use, research, backtesting, model training and commercial products on both free and paid plans, but prohibit raw-feed redistribution. The service provides 500 free monthly credits after email verification. Crucially, OWSH states that it combines public sources and archives but does not publish a source list per dataset and grants no league rights. It is therefore a strong rights candidate but **not eligible as an independent QC Control until dataset-level upstream provenance is supplied**. OWSH also operates PuckAPI, AcesAPI and FastballAPI; these are one owner group, not four. Sources: https://dunkapi.com/terms and https://dunkapi.com/docs/timing-and-rights.
- **SportStatsAPI / Modulout LLC**: its terms permit storage and model use, and commercial use on paid plans; its free API plan is explicitly non-commercial. It has broad NHL/KHL/volleyball coverage, but paid access is not assumed for this project. Even on a paid plan, the upstream source/attribution carried by each dataset must be preserved; the API vendor is not automatically a second upstream owner. Sources: https://sportstatsapi.com/legal/terms/ and https://sportstatsapi.com/docs/coverage/hockey/.
- **Volleyball API**: its Archive plan advertises every match since 2001 and commercial use at USD 39/month; the free tier is limited to current/yesterday matches and is not commercially licensed. Do not bulk-ingest the free tier or silently assume the paid plan. Source: https://volleyballapi.com/.
- For NHL/NBA/MLB/tennis, OWSH's sports-specific APIs may provide a consistent integration path, but all four are one provider-owner group and the undisclosed upstream sources prevent independent-owner counting. A separate licensed provider with independent collection and correction lineage is still required for the QC Control role.

**football-data.org v4 adapter — permission-gated, not approved.** The adapter exists, but the provider's published general terms are dated 2018, require visible attribution, bind an API key to a single application and state that after cancellation the customer may no longer reference the acquired football data on its own site/service. The public terms do not clearly grant the full Match-Factor scopes for long-term private retention, model training, public prediction outputs and commercial use. Keep the adapter disabled for persistent Match-Factor use until current written terms or a provider-specific licence confirms all six scopes. Sources: https://www.football-data.org/about and https://www.football-data.org/documentation/api.

### Current decision

The only promising pair with a plausible commercial-use path is football
(OpenLigaDB + OpenFootball), but it remains blocked pending the OpenLigaDB
accuracy-risk clause review and OpenFootball row-level provenance. Retrosheet
is a strong MLB historical candidate; CFBD is a strong American-football
rights candidate; nflverse is a feed-specific CC BY candidate; Puck Nightly
can supply separately licensed NHL-derived analytics only. None of these
findings automatically approves a source or changes the live database.
No source has been auto-enabled, no raw feed has been ingested, and no
third source is being sought.

## Database enforcement

Migration
`20261205241000_mfq_enforce_structured_source_rights_gate.sql` creates
`mfq.source_rights_reviews` as an append-only, RLS-enabled, service-role-only
review log. A later review supersedes earlier reviews; historical decisions
remain intact. `mfq.source_rights_current` exposes the latest decision for
audit, while `mfq.prediction_eligible_sources` contains only enabled sources
with a mapped upstream owner and all six required scopes.

The verified facts, participant-history and score-history views join
`prediction_eligible_sources`. The two-independent-owner threshold and all
existing identity/value agreement checks remain in force. A source cannot
qualify merely because another source agrees with it.

The migration is pending in the feature branch and has **not** been applied to
live Supabase. Until it is applied and every required source receives an
individual, evidence-backed review, the live database is not rights-gated by
this new mechanism and the prediction pipeline remains blocked.

## Ingestion enforcement

The local ingestion paths also fail closed. Normalized CSV imports require an
exact source name and a separate approved rights-registry record; self-declared
CSV flags such as `rights_for_betting=yes` are not sufficient. The
football-data.org adapter and OpenLigaDB season importer check the same
six-scope approval before making a network request or persisting data. The old
`FOOTBALL_DATA_USE_APPROVED` environment flag no longer grants access and
cannot bypass the registry. NHL automated collection remains hard-disabled
pending written permission.

## Legacy rows and retention gap (live audit, 2026-12-05)

A read-only count of the live raw tables found existing records from sources
that are now restricted or still lack a rights decision:

| Source | Research observations | Participant-history rows |
|---|---:|---:|
| LiveScores Football Results Archive | 0 | 42 |
| NBA Official Injury Report | 6 | 0 |
| NBA.com Stats | 5 | 44 |
| KHL Webcaster Keyless API | 22 | 813 |
| KHL.ru | 3 | 4 |
| OpenFootball Public Domain Results and Fixtures | 415 | 7,206 |
| OpenLigaDB Community Match Results | 294 | 0 |

No rows were found for football-data.co.uk, TennisMyLife or Volleyball API Free
Results Feed. NBA Game Recaps also had no rows.

The pending rights migration and BEFORE INSERT/UPDATE triggers do **not** delete
or rewrite these legacy records. The new verified views will exclude every
source without current approval, but raw rows remain in their original tables.
This is intentional: no destructive live cleanup was authorized. A separate
retention review must determine which legacy rows may lawfully remain stored,
which must be quarantined or deleted, and whether provider-specific retention
or attribution conditions apply. Until that review is completed, legacy
unreviewed/restricted rows are audit-only and must not be used for training,
prediction generation, publication or commercial output.

## Offline audit registry

The offline `source_audit.py` command requires a separate rights JSON file in
addition to the source-owner registry:

```json
{
  "Example Provider": {
    "status": "approved",
    "scopes": [
      "collection",
      "storage",
      "model_training",
      "prediction_generation",
      "public_output",
      "commercial_use"
    ],
    "reviewed_at_utc": "2026-12-05T12:00:00Z",
    "reviewed_by": "reviewer identity",
    "basis_url": "https://provider.example/terms"
  }
}
```

The example is a schema illustration, not a real approval. The rights registry
must be independently reviewed; the tool validates its structure and required
scopes but cannot determine legal entitlement. Missing records or scopes are
excluded from corroboration.

Run:

```bash
python research/match-factor-quantum/source_audit.py \
  --csv observations.csv \
  --registry source_ownership.json \
  --rights-registry source_rights.json \
  --output audit.json
```


### NHL audit update (2026-12-05)

The detailed NHL provider, provenance and rights assessment is recorded in
[NHL_PAIR_AUDIT_2026-12-05.md](NHL_PAIR_AUDIT_2026-12-05.md). No NHL pair is
approved. NHL.com automated/commercial restrictions and the Sportradar NHL
Addendum do not establish the full intended model-training and commercial
prediction scope. SportsDataIO has commercially licensable model/betting use,
but NHL feed-level upstream provenance remains unverified. MySportsFeeds
describes its own crowd-sourced and staff-entered event collection, but its
publicly reviewed API terms do not establish all required Match-Factor scopes.
PuckAPI permits model use but does not publish per-dataset source provenance;
onice derives advanced statistics from NHL public play-by-play/shift data and
is therefore not an independent event source. Elite Prospects prohibits AI/ML
and betting use absent a separate written licence. No accounts, trials,
subscriptions, enquiries or imports were initiated. Keep NHL data excluded
from verified research, backtests and predictions pending written rights and
field-level provenance evidence for two genuinely independent owner groups.


### Tennis audit update (2026-12-05)

The detailed circuit/provider, provenance and rights assessment is recorded in
[TENNIS_PAIR_AUDIT_2026-12-05.md](TENNIS_PAIR_AUDIT_2026-12-05.md). No tennis
pair is approved. ATP, WTA and ITF public terms restrict automated extraction
and commercial reuse absent permission; Tennis Data Innovations terms expressly
reserve data-mining/model and betting uses absent a licence. Sportradar collects
tennis independently and states official ATP data coverage, but its public
general terms do not establish Match-Factor model-training and commercial
prediction rights. TennisData.App has comparatively permissive commercial and
ML terms, but event/field-level upstream provenance and third-party rights are
not disclosed. AcesAPI also lacks field-level source mapping. Jeff Sackmann
historical datasets are CC BY-NC-SA 4.0 and are not admitted for commercial use.
No accounts, trials, subscriptions, enquiries or imports were initiated. Keep
tennis data excluded from verified research, backtests and predictions pending
written rights and a rights-cleared Primary and independent Control for each relevant
circuit and match fact.


### KHL audit update (2026-12-05)

The detailed provider, provenance and rights assessment is recorded in
[KHL_PAIR_AUDIT_2026-12-05.md](KHL_PAIR_AUDIT_2026-12-05.md). No KHL pair is
approved. KHL.ru and its Webcaster platform are one owner group; the official
KHL notice prohibits automated extraction absent permission. Statorium is the
strongest independent-collection candidate, publicly claiming its own scouts
and software, but its terms limit data to a licensed domain/app and prohibit
redistribution without approval; they do not expressly grant Match-Factor model
training, betting prediction and commercial derived-output rights. Goalserve
states that its feeds mix stadium/TV reporting, statistics collection and data
exchange with other providers, without KHL field-level source mapping. Outlier
and DeveloperData.net/Ice Hockey API lack field-level upstream provenance and
full model-use clearance; Ice Hockey API terms prohibit bulk replication and
do not expressly authorize a model-training corpus. Sportradar Global Ice
Hockey's reviewed public materials do not confirm KHL coverage. No accounts,
trials, subscriptions, enquiries or imports were initiated. Keep KHL data
excluded from verified research, backtests and predictions pending written
rights for the Primary and independent QC Control.


### NBA audit update (2026-12-05)

The detailed provider, provenance and rights assessment is recorded in
[NBA_PAIR_AUDIT_2026-12-05.md](NBA_PAIR_AUDIT_2026-12-05.md). No NBA pair is
approved. NBA.com terms limit NBA Statistics to news reporting/private
non-commercial use and expressly prohibit gambling-related and commercial use
without consent. Sportradar is the official NBA statistics provider and collects
on-venue data under the NBA relationship, so it is not an independent second
owner. SportsDataIO has commercial licensing options for storage, ML and betting
analytics, but its NBA field-level upstream provenance remains undisclosed.
Goalserve aggregates stadium/TV reporting, collection and data exchange without
an NBA field-level map. No NBA data is admitted to verified research, backtests
or predictions pending written rights for the Primary and independent QC Control.

### Volleyball audit update (2026-12-05)

The detailed provider, provenance and rights assessment is recorded in
[VOLLEYBALL_PAIR_AUDIT_2026-12-05.md](VOLLEYBALL_PAIR_AUDIT_2026-12-05.md). No
volleyball pair is approved. FIVB VIS and Volleyball World operate within a
shared rights-holder terms ecosystem and are not proven independent sources.
Genius Sports has a strong NCAA volleyball data relationship, but this does not
provide equivalent coverage for FIVB/international and pro-club events.
Volleyball API (DeveloperData.net) advertises commercial/archive plans, but its
terms prohibit bulk database rebuilding and do not expressly grant model-training
corpus rights; field-level upstream provenance is undisclosed. Outlier and
Statorium are independent-operator candidates but lack complete public upstream
provenance and/or full model-use rights. No volleyball data is admitted to
verified research, backtests or predictions pending written rights and two
independent upstream owners for the same competition and facts.


## Binding source-role clarification — 2026-12-05

The source-role rule is **one Primary data source plus one independent QC Control**, not two feature sources and not a per-record two-owner corroboration threshold. Primary must be rights-cleared for feature ingestion and the model's actual uses. Control must be independently owned and rights-cleared for collection plus quality validation; Control observations remain audit evidence and are never merged into model features. No third source is required. The source-owner comparisons above are used only to establish whether a candidate Control is genuinely independent of its assigned Primary for the overlapping sport, competition and fields.
