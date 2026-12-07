# Match-Factor last-20 history audit — 2026-12-07

## Rule

The historical window is the latest **20 completed matches** for each team or tennis player, strictly before the prediction cutoff. A row is eligible for verified history only when three genuinely independent upstream owners agree on the canonical event, entity, opponent, date, result and score; all sources must be enabled and rights-cleared. Two owners are insufficient. Mirrors and multiple aliases for one upstream owner count once.

The last-20 API is research-only. It returns `prediction_eligible=false` even when a full sample is available, until model calibration and market-specific backtests are independently approved.

## Current rights-filtered coverage

| Direction | Rights-cleared observations | Rights-cleared entity-history rows | Distinct active owners | Verified last-20 sample |
|---|---:|---:|---:|---|
| NHL | 0 | 0 | 0 | 0 |
| NBA | 0 | 0 | 0 | 0 |
| KHL | 0 | 0 | 0 | 0 |
| Major football | 1,091 | 7,206 | 1 in entity history; 2 across observations | 0 |
| Tennis | 0 | 0 | 0 | 0 |
| NFL/NCAA | 0 | 0 | 0 | 0 |
| Volleyball | 0 | 0 | 0 | 0 |
| MLB | 1 | 0 | 1 | 0 |

Football entity history spans 2024-08-15 through 2026-09-20, but all 7,206 rows come from one upstream owner. Football observations include three source IDs but only two independent owners. Neither can satisfy the three-owner rule. MLB has one observation and no match-history sample.

The full database contains 32,778 raw entity-history rows and 7,223 raw research observations, but most are from sources now disabled pending rights clearance. Disabled-source rows remain stored for audit and are excluded from the protected research RPC and all verification views.

## Legacy data explicitly excluded

- The former 294 football fact groups and 588 team-perspective score rows were corroborated by only two owners (OpenFootball and OpenLigaDB).
- They are not verified under the current three-owner rule and no longer appear in `mfq.verified_research_facts` or `mfq.verified_score_history`.
- The old Bundesliga 2025/26 sample is historical, not a current-season form window. It must not be used as a substitute for the latest 20 matches.

## Endpoint and feature behavior

- Render exposes the protected `GET /api/research/last20` endpoint.
- It combines `mfq.entity_match_history` only after Python rechecks source rights, owner mapping, registered source host, point-in-time cutoff, exact event/entity identity and three-owner field agreement.
- It compares the freshest verified entity-history window with the verified football score-history window; neither path may bypass the three-owner check.
- It reports the actual sample size and does not impute missing matches.
- Current output features include W/D/L form, win rate, simple score averages where score format is unambiguous, opponent, competition, venue/surface and source-owner provenance.
- Opponent-strength adjustment, player/team advanced metrics, shots/chances/xG, special teams, lineup/injury context, confirmed NHL goalies, tennis serve/return and workload/schedule context are not yet verified end-to-end. They must not be invented or treated as present.

## Why no picks are produced

No sport currently has a complete 20-match verified sample. The probability models are not yet connected to a calibrated, rights-cleared, three-source feature pipeline. Every bundle remains `prediction_eligible=false`; the system must return NO BET rather than lower the evidence threshold.

Production migration history briefly regressed to 1+1 through applied versions `20261207100047` and `20261207100459`. Forward migration `20261207101556` has restored the three-source views and archive/read RPC rules. The two historical versions are preserved only as no-op source-control markers; do not replay their former SQL.

## Source and archive status

- Source registry: 108 records; 4 enabled and rights-cleared; 104 disabled pending rights, credentials or provenance review.
- Active owners: OpenFootball and OpenLigaDB for football; Retrosheet for MLB. No sport has three active owners.
- Factual verification and settlement archive actions require three owners. Odds snapshots require one quote source. Prediction archival remains disabled pending independent calibration approval.
- Detailed rights matrix: `docs/mfq-source-rights-and-provenance-audit-2026-12-07.md`.
