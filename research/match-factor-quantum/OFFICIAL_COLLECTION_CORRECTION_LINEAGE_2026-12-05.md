# Official collection and correction lineage — NHL, NBA, KHL, NFL, Volleyball — 2026-12-05

## Purpose

This document records official-source lineage established by public league, federation and provider documentation. It does not approve any provider or declare an independent control pair.

A source can be technically detailed and legally usable while still sharing the same event collection or correction lineage as another source. Evaluate collection and correction lineage separately, at field and competition level.

## NHL

### Established
- Sportradar's NHL API documentation says its NHL data is supported by the league as the official source; on-venue statisticians collect data and Sportradar's in-house data-entry team monitors it.
- Sportradar says NHL historical API coverage begins in 2013 and transitioned to official NHL data in 2015.
- SportsDataIO says it is not the official data provider and that its feed follows multiple verification layers and reflects league revisions as published. It states official league scorers decide final correct statistics and that post-game corrections can still occur after a game is closed.

### Implication
For final official box-score and event fields, Sportradar NHL and SportsDataIO are not demonstrated independent controls: the latter explicitly follows league revisions, while the former is on the official NHL collection path. Different vendors do not remove shared official correction lineage.

### Disposition
- Sportradar: technically deep official-source candidate, rights/contract review still required.
- SportsDataIO: deep-feed candidate, rights/contract review still required.
- Pairing them as independent final-stat QC: **not established; treat as shared/overlapping official correction lineage unless field-level evidence proves otherwise**.
- A separate independently collected video-coded or manual source could be tested for limited fields, but it must have commercial/model/QC rights and a documented independent collection path.

Sources:
- https://developer.sportradar.com/ice-hockey/docs/nhl-ig-api-basics
- https://developer.sportradar.com/ice-hockey/docs/nhl-ig-historical-data
- https://sportsdata.io/help/stat-corrections-faq

## NBA

### Established
- Sportradar says NBA statistics are collected by on-venue statisticians and monitored by its in-house data-entry team, supported by the NBA as official source.
- Sportradar's historical guide says NBA data is ingested from the NBA and converted into Sportradar's API format; its historical API transitioned to official NBA data in 2017.
- SportsDataIO says league official scorers decide final correct statistics and that its feed reflects league revisions as published.

### Implication
For final official NBA statistics, Sportradar and SportsDataIO cannot be assumed independent. SportsDataIO may have a separate real-time verification workflow, but later final values can converge on the same NBA scoring/correction authority.

### Disposition
- Do not use Sportradar vs SportsDataIO as a presumed independent final-stat control pair.
- Any QC comparison must record event-time capture, vendor availability-time, official correction state and audit timestamp.
- Independent initial collection may still be useful for latency/early-event QA, but it is a different audit objective from final-stat correctness.

Sources:
- https://developer.sportradar.com/basketball/docs/nba-ig-api-basics
- https://developer.sportradar.com/basketball/docs/nba-ig-historical-data
- https://sportsdata.io/help/stat-corrections-faq

## KHL

### Established
- KHL Sports Regulations (2025) state that the KHL Statistics and Analytics Department is responsible for official championship statistics and oversight of club statistics crews.
- Game statistics are recorded by the STM system and trained/approved club statistics crews, including designated statisticians for shots, blocks, faceoffs and hits.
- The KHL Statistics Commission reviews official game reports, can use STM data and/or video footage to correct errors, and publishes corrections on the official KHL site.
- KHL's 2026/27 preseason seminar confirms that club statistics commissioners and crews receive instruction on recording assists, faceoffs, blocked shots, hits, giveaways and takeaways; live recording uses manual and automated methods.
- KHL's smart-puck telemetry is a separate instrumented data stream for selected advanced tracking fields; do not conflate this with all official box-score/event fields.

### Implication
KHL.ru, Goalserve and Statorium may expose the same official KHL event/protocol values or later commission corrections. Public evidence reviewed does not establish whether Goalserve or Statorium directly ingest KHL's official feed, collect independently, or mix both by field.

### Disposition
- KHL official statistics are a technical reference and official correction authority, not automatically an independent QC source for vendors distributing KHL official stats.
- Goalserve/Statorium independence remains **lineage_unknown** per field until written upstream and correction maps are obtained.
- For smart-puck telemetry, qualify separately from manually recorded shots/hits/faceoffs; verify venue, season, team and player coverage. Do not infer universal sensor coverage or rights from KHL publicity.

Sources:
- https://www.khl.ru/documents/KHL_sports_regulations_2025_eng.pdf
- https://www.khl.ru/news/2026/08/24/564336.html
- https://www.khl.ru/news/2019/09/02/455532.html

## NFL

### Established
- NFL GSIS documentation describes a system deployed at each NFL stadium to capture play-by-play game data and generate official game books and statistical reports for media, clubs and league offices.
- The NFL says Genius Sports remains its exclusive distributor of real-time official play-by-play statistics, Next Gen Stats and official betting data through the 2027/28 season.
- NFL Next Gen Stats uses in-venue RFID tracking infrastructure and operators to validate the tracking system.

### Not established
- Public evidence reviewed does not identify SportsDataIO's exact upstream collection/correction path for each NFL field.
- It is not established whether SportsDataIO's NFL play-by-play, box-score, snap-count, injury and advanced fields are independently collected, derived from GSIS/Genius, or sourced from different licensors.
- NFL GSIS official event capture, Genius distribution and Next Gen Stats tracking are distinct systems/rights scopes; do not assume one proves lineage for all NFL fields.

### Disposition
- Genius is the official real-time distribution path, not an independent control for other feeds using the same official GSIS/NGS source.
- SportsDataIO remains **lineage_unknown** by field until an upstream map is obtained.
- NCAA Football/CFBD must be assessed separately; NFL evidence cannot be generalized to college football.

Sources:
- https://www.nflgsis.com/gsis/Documentation/StadiumGuides/Non-data_Entry_User_s_Guide.pdf
- https://www.nfl.com/news/nfl-extends-strategic-partnership-with-genius-sports
- https://operations.nfl.com/game-operations-logistics/technology/performance-tracking-data-next-gen-stats

## Volleyball / FIVB VIS

### Established
- FIVB VIS documentation exposes live events, event identifiers and offsets, match/team/player/referee information, set-start lineups, player/ball positions, score, set statistics, rally lineups, rally scores and match statistics.
- FIVB's official rules assign the scorer responsibility for recording the scoresheet and registering/checking each set's starting lineup.
- FIVB VIS procedures describe Data Volley preparation and state that the VIS live-score connection is powered by the primary computer on which primary statistics (serve, reception, attack, block) are collected.
- VIS public API documentation says third-party applications can access public volleyball and event data; this is technical access documentation, not a commercial data licence.

### Implication
VIS is a high-value official technical reference, but not an independent control against another provider whose data comes from the same match scorer, Data Volley system, scoresheet or official event feed. Independence must be tested by field:
- score/lineup/rally events: likely common official scorer/scoresheet path;
- manual player/team stats: likely common Data Volley/primary scorer path where VIS is powered by that computer;
- player/ball coordinates or telemetry: separately establish sensor source, event coverage and correction process.

### Disposition
- FIVB VIS remains a technical reference candidate, not an approved commercial primary/control.
- No vendor may be treated as independent from VIS without field-level evidence of a separate collection path.
- Obtain rights for model use, betting decision support, QC comparison, audit retention and post-termination handling.

Sources:
- https://www.fivb.org/VisSDK/VisWebService/Introduction.html
- https://www.fivb.org/VisSDK/VisWebService/VolleyLiveExportOption.html
- https://dataprojectwebsoftware.blob.core.windows.net/servizi/FIVB/procedure_vis_dv%202015.pdf
- https://inside.prod.cev.eu/media/5lumegf3/fivb-volleyball_rules2025_2028-en.pdf

## Status vocabulary and next evidence

Use:
- `verified_independent`: documented separate collection and correction path for exact field/scope, plus rights.
- `shared_upstream`: common official event/scoring feed or correction authority.
- `lineage_unknown`: insufficient field-level evidence.
- `rights_blocked`: legal scope does not permit planned use.
- `not_checked`: no QC audit yet.

Current decisions:
- NHL: Sportradar vs SportsDataIO final stats — do not presume independent; official correction lineage overlaps.
- NBA: Sportradar vs SportsDataIO final stats — do not presume independent; official correction lineage overlaps.
- KHL: KHL official stats vs Goalserve/Statorium — lineage unknown; official league commission corrections are authoritative.
- NFL: GSIS/Genius official path established; SportsDataIO lineage unknown by field.
- Volleyball: FIVB VIS official scorer/Data Volley connection established; vendor independence unknown and must be tested per field.

No source is approved. No provider contacted, no account/key/trial/payment, no import, no migration, deployment or merge was performed.
