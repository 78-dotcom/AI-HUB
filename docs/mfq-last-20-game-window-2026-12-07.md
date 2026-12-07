# Match-Factor last-20 history audit — 2026-12-07

## Rule

The historical window is the latest **20 completed matches** for each team or tennis player, strictly before the prediction cutoff. A row is eligible for verified history only when exactly two genuinely independent upstream owners (one primary and one control) agree on the canonical event, entity, opponent, date, result and score; both sources must be enabled and rights-cleared. A third source is neither required nor counted. Mirrors and multiple aliases for one upstream owner do not count as independent.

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

The 7,206 football entity-history rows currently exposed in the legacy history table come from one upstream owner and therefore cannot form a verified pair. Separately, 294 football final-score event facts have exactly two independent owners (OpenFootball + OpenLigaDB). The protected team-score view remains empty until the forward fact-to-team-history bridge migration is reviewed and applied. MLB has one source/owner and no verified pair.

The full database contains 32,778 raw entity-history rows and 7,223 raw research observations, but most are from sources now disabled pending rights clearance. Disabled-source rows remain stored for audit and are excluded from the protected research RPC and all verification views.

## Legacy data explicitly excluded

- The 294 football event-fact groups are verified under the current exact 1+1 rule (OpenFootball + OpenLigaDB) and appear in `mfq.verified_research_facts`.
- The 588 team-perspective rows have been read-only reconciled against those event facts with 588/588 score and W/D/L agreements, but the production `mfq.verified_score_history` view remains empty pending a reviewed forward migration that joins them while preserving both source records and provenance.
- The old Bundesliga 2025/26 slice is historical, not a current-season form window. It must not be substituted for current 2026/27 form.

## Endpoint and feature behavior

- Render exposes the protected `GET /api/research/last20` endpoint.
- It combines `mfq.entity_match_history` only after Python rechecks source rights, owner mapping, registered source host, point-in-time cutoff, exact event/entity identity and exact 1+1 field agreement.
- It compares the freshest verified entity-history window with the verified football score-history window; neither path may bypass the two-owner check.
- It reports the actual sample size and does not impute missing matches.
- Current output features include W/D/L form, win rate, simple score averages where score format is unambiguous, opponent, competition, venue/surface and source-owner provenance.
- Opponent-strength adjustment, player/team advanced metrics, shots/chances/xG, special teams, lineup/injury context, confirmed NHL goalies, tennis serve/return and workload/schedule context are not yet verified end-to-end. They must not be invented or treated as present.

## Why no picks are produced

No sport currently has a production-connected, rights-cleared last-20 sample. The probability models are not yet connected to a calibrated, exact-1+1 feature pipeline. Every bundle remains `prediction_eligible=false`; the system must return NO BET rather than lower the evidence threshold.

Production migration history briefly regressed to the obsolete three-owner policy through applied version `20261207101556`. Forward migrations `20261207110308` and subsequent exact-pair hardening migrations supersede that state: verified facts, entity history, archive validation and protected readers now enforce exactly 1+1. Do not replay older migrations out of order.

## Source and archive status

- Source registry: 108 records; 4 enabled and rights-cleared; 104 disabled pending rights, credentials or provenance review.
- Active owners: OpenFootball and OpenLigaDB for football; Retrosheet for MLB. Only football currently has an exact 1+1 verified event-fact pair; MLB has one source only.
- Factual verification and settlement archive actions require exactly two independent owners. Odds snapshots retain both source records, with the bookmaker quote belonging to that pair. Prediction archival remains disabled pending independent calibration approval.
- Detailed rights matrix: `docs/mfq-source-rights-and-provenance-audit-2026-12-07.md`.
