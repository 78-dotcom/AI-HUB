# KHL zero-cost technical feasibility and provenance audit — 2026-12-06

## Executive finding

SportsDataverse's current public documentation provides a much more detailed KHL interface than previously recorded. It documents:
- 14 KHL site REST wrappers;
- 9 KHL Webcaster mobile API wrappers;
- 2 additional helper wrappers;
- public unauthenticated access in the documented function map;
- schedule/results, game protocols, play-by-play, shot maps, player/goalie statistics, roster and standings.

This is a potentially rich **technical** source for the KHL direction. It is not yet a qualified Match-Factor source. The same documentation explicitly warns that KHL and its Webcaster platform are run by Russian operators, some clubs are owned by sanctioned state companies, and publication/hosted mirroring/redistribution requires owner and sanctions/legal sign-off. This warning must be treated as a hard pre-publication blocker, not ignored because the endpoints are public.

No live KHL API call was made in this audit. No data was fetched, cached, published, or ingested.

## 1. KHL interface inventory

Official SportsDataverse docs:
- Module overview: https://sportsdataverse-py.sportsdataverse.org/docs/khl/
- KHL site REST reference: https://sportsdataverse-py.sportsdataverse.org/docs/khl/reference/khl_rest
- KHL Webcaster reference: https://sportsdataverse-py.sportsdataverse.org/docs/khl/reference/khl_webcaster

### KHL site REST: 14 functions

| Function | Endpoint | Purpose / coverage |
|---|---|---|
| khl_schedule | POST /rest/calendar/list/ | Season schedule/results, one row per game |
| khl_roster | POST /rest/clubs/team/ | Current-season club roster |
| khl_stat_filters | POST /rest/filters/statplayers/ | Season, tournament, position and club filters |
| khl_game_header | POST /rest/game/header/ | Game header, status, teams, score, arena |
| khl_game_protocol | POST /rest/game/protocol/ | Goal events, scorers, assists, strength, on-ice jerseys |
| khl_game_info | POST /rest/game/text/ | Game metadata, officials and starting goalies |
| khl_player_box | POST /rest/game/text/ | Skater box score by period |
| khl_pbp | POST /rest/game/text/ | Play-by-play: shots, faceoffs, hits, blocks, giveaways, takeaways, penalties, goals |
| khl_shots | POST /rest/game/text/ | Shot coordinates |
| khl_player_profile | POST /rest/players/profile/ | Player bio/profile |
| khl_player_career | POST /rest/players/stats/ | Player career by season/tournament |
| khl_player_stats | POST /rest/stat/players/ | Tournament player statistics; goalies are paginated |
| khl_standings | POST /rest/standings/regular/ | Regular-season tables |
| khl_playoff_bracket | POST /rest/standings/playoff/ | Playoff series bracket |

The two remaining helper functions are documented separately by SportsDataverse; they should not be mistaken for separate source providers.

### Webcaster: 9 functions

| Function | Endpoint | Purpose |
|---|---|---|
| khl_webcaster_stages | GET /api/khl_mobile/data.json | Season/stage map and cross-system tournament IDs |
| khl_webcaster_event | GET /api/khl_mobile/event_v2.json | One match: officials, team totals, player match stats, goals, penalties, lineups |
| khl_webcaster_events | GET /api/khl_mobile/events_v2.json | Stage schedule, 16 games per page |
| khl_webcaster_leaders | GET /api/khl_mobile/leaders_v2.json | Stage statistical leaders |
| khl_webcaster_players | GET /api/khl_mobile/players_v2.json | Stage player statistics |
| khl_webcaster_players_light | GET /api/khl_mobile/players_v2_light.json | Player and team ID mapping |
| khl_webcaster_tables | GET /api/khl_mobile/tables_v2.json | League tables across seasons |
| khl_webcaster_team | GET /api/khl_mobile/team_v2.json | Team roster, stats and news feed |
| khl_webcaster_teams | GET /api/khl_mobile/teams_v2.json | Teams in a stage |

These two endpoint families are not demonstrated to be independent. The docs explicitly show cross-system identifiers:
- KHL site game_id equals Webcaster event khl_id / match_id.
- KHL site tournament_id equals Webcaster stage khl_id.
- KHL site player_id equals Webcaster player khl_id.
- KHL site club IDs join to Webcaster team khl_id.

Therefore assign both to one source family: KHL_OFFICIAL / KHL-authorized delivery. Do not count KHL REST and Webcaster as Primary + independent Control.

## 2. Data-field usefulness for Match-Factor

### Schedule and result
The schedule endpoint documents:
- stable game_id;
- tournament_id and season/stage;
- date and time in Moscow time;
- home/away club IDs and names;
- final score and period scores;
- overtime/shootout decision;
- winner club ID;
- arena;
- approved flag (1 means result confirmed by league).

Important data-quality rules:
- Preserve source timezone and convert explicitly; do not treat Moscow-local time as UTC.
- Use approved=1 as a possible final-result confirmation flag, but test semantics and corrections before relying on it.
- Schedule is documented by season end-year, with season 2026 meaning 2025-26.

### Starting goalies
The game-info endpoint documents:
- home and away starting goalie jersey numbers;
- resolved KHL player IDs for each starting goalie.

However, the documentation does **not** define a status field distinguishing announced/confirmed starters from probable, expected, or retrospectively recorded goalies. It also does not prove when those fields become available relative to puck drop.

Therefore Match-Factor must not treat a populated goalie ID as a confirmed pre-match starter without an explicit pre-game timestamp/status test. For now the goalie field is **unqualified** for pre-match decisions.

### Player/team box scores
The KHL site player box score exposes per-period player statistics including:
- goals, assists, points;
- shots on goal;
- penalty minutes;
- faceoffs taken/won and faceoff percentage;
- blocked shots, hits, takeaways, interceptions;
- total and situational time on ice;
- attacking-zone time;
- tracking metrics such as top speed, distance, average speed and puck-control duration.

Some units or semantics are explicitly marked unverified by the docs (for example puck-control duration). Do not use fields with unverified units until independently validated.

### Play-by-play
The KHL PBP endpoint is documented from **2008-09 onward** and includes:
- event order index;
- period and game elapsed time;
- faceoff, shot, block, action, penalty and goal event types;
- result categories such as goal, saved, miss, hit, giveaway, takeaway and interception;
- player IDs, jersey numbers, event side and score after goals.

This is sufficient in principle to build detailed match-level features and opponent-adjusted recent-form metrics, subject to rights, actual availability and validation.

### Shot maps
The KHL shot map is documented only from **2024-25 onward**, with x/y coordinates on a 1000 x 500 rink grid. This is not a long historical source and must not be used to imply older seasons have equivalent spatial data.

### Rosters and player statistics
- Club roster endpoint is explicitly current-season only.
- Player career endpoint is one row per season tournament.
- Tournament player stats require pagination; goalies are paginated on every page.
- Current-season roster alone is insufficient to reconstruct historical lineups; player IDs and season-level roster membership need historical validation.

### Webcaster event data
The event endpoint documents:
- game state;
- per-team shots, goals, power-play goals, short-handed goals, penalties/PIM, faceoffs won;
- puck-control time and team distance travelled;
- offensive blue-line crossings;
- top players;
- starting fives and game rosters;
- goals and penalties in nested JSON fields.

Some field semantics are explicitly marked unverified (e.g. team penalty-count field). The docs say the raw Webcaster JSON has betting fields and caller IP removed; no betting-market data should be assumed available or permitted from this interface.

## 3. Rights, sanctions and publication boundary

The KHL REST documentation includes an explicit owner warning:
- KHL and its Webcaster platform are run by Russian operators;
- some clubs are run by sanctioned state companies;
- fetching on one's own machine is described as possible;
- any published data release, hosted mirror or redistribution requires owner and sanctions/legal sign-off first.

This means:
1. A local technical investigation is not the same as authorization to publish or host data.
2. Do not mirror KHL records into a public GitHub release, Render service, Supabase database or public channel based only on endpoint accessibility.
3. Do not treat SportsDataverse's MIT software licence as a licence to republish KHL data.
4. The KHL's separate statistical database rights remain relevant.
5. The sanctions warning needs a jurisdiction-specific assessment before any public or hosted use. Match-Factor has an international/public-facing objective, so the exposure cannot be dismissed as a private local script.

**Current decision:** no KHL production, public release, hosted cache, model dataset, public forecast publication, or automated ingest. Keep the interface as a research-only technical reference pending rights and sanctions clearance.

## 4. Data sufficiency against Match-Factor requirements

| Requirement | Documented availability | Current status |
|---|---|---|
| Last 10 completed matches per team | Schedule + PBP since 2008-09 | Technically plausible, not live-tested or rights-cleared |
| Opponent strength at match date | Historical standings / schedule | Need point-in-time standings, not current table retroactively |
| Starting goalies | Game info has goalie IDs/jersey | Confirmation/probable status and pre-game timing unverified |
| Shots/chances | PBP shots; shot maps 2024-25 onward | PBP historical; shot map short history |
| Special teams | PBP strength codes and penalties | Technically plausible; validate event completeness |
| Player usage / TOI | Player box score includes total and situational TOI | Validate historical coverage and units |
| Injuries/suspensions | Not established by this KHL module map | Separate source required |
| Line movement / odds | Not part of approved public data output | Separate odds source and rights required |
| Corrections / revisions | A changes field in one game header is observed as zero and unverified | No dependable revision protocol established |
| Independent Control | KHL REST and Webcaster IDs cross-reference | Not independent; a separate upstream needed |

## 5. Engineering recommendations if rights are later cleared

Do not write a connector yet. First create a local-only, no-network schema contract and test fixtures with synthetic data:
- canonical game identity: KHL game_id;
- cross-system stage identity: tournament_id and stage_id;
- canonical team/player identity with explicit namespace;
- original event timestamp, source timestamp, retrieval timestamp and timezone;
- result approval state;
- starting-goalie identity plus announcement/status timestamp;
- PBP event index, period, game clock, event type and score state;
- field-level provenance and licence reference;
- correction/version history;
- source-family identifier KHL_OFFICIAL;
- no field promoted as independently controlled.

Any future fetch must remain disabled until a rights decision is documented and the user explicitly authorizes live access. Any public/hosted publication requires the additional sign-off called out in the docs.

## 6. Sources
- KHL module overview: https://sportsdataverse-py.sportsdataverse.org/docs/khl/
- KHL REST endpoint reference: https://sportsdataverse-py.sportsdataverse.org/docs/khl/reference/khl_rest
- KHL Webcaster endpoint reference: https://sportsdataverse-py.sportsdataverse.org/docs/khl/reference/khl_webcaster
- KHL REST endpoint root: https://www.khl.ru/rest/
- KHL regulations and rights background: https://www.khl.ru/documents/
- SportsDataverse package licence and code: https://github.com/sportsdataverse/sportsdataverse-py

## Audit boundary

Research and documentation only. No API requests, account creation, credentials, data downloads, database writes, public releases, Render changes, deployments, source promotions, or merges.
