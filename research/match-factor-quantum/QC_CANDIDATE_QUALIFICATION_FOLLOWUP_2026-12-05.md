# QC Candidate Qualification Follow-up — 2026-12-05

This document records the result of the next qualification pass. Commercial strategy is unchanged. No account, vendor contact, trial, key, purchase, download, import, migration, deployment or merge was performed.

## Decisions reached

### NHL and NBA — MySportsFeeds is a real candidate, but not legally cleared

**Technical independence evidence:** MySportsFeeds says it is its own data source. It uses subscriber-submitted play reports reviewed by moderators, while its own staff enter live plays and reconcile those submissions; it derives statistics from the in-game plays. This is a credible distinct collection path from the league-stat vendor path, at least for initial play capture.

**Correction convergence:** MSF itself says many discrepancies arise from league updates made overnight or days after games finish. Therefore QC must distinguish:
- initial MSF observation;
- subsequent MSF internal revision;
- later league-driven correction;
- final settled value.

Do not count two vendors' final values as independent if both have converged on the same official league correction.

**Commercial scope and price clarification:** The provider's public pricing page labels amounts as Canadian dollars (CAD), not USD. It lists commercial non-live CORE starting prices of CAD 25/month for NHL and CAD 29/month for NBA. CORE is schedules/scores/venues; STATS is game logs/stat totals; DETAILS is boxscores/lineups/play-by-play. The actual feature-bearing package will cost more than the displayed CORE starting price. The page advertises historical seasons as one-time purchases in the CAD 19–69 range, with availability by sport/season/add-on.

**Legal gate remains closed:** The public Terms of Use are explicitly website-use terms and restrict site content to personal use / prohibit competitive use. They do not establish the necessary API commercial rights for Match-Factor. A separate API agreement is required for internal storage, commercial model training/backtesting, derived prediction products, betting analytics/decision support, QC comparison and retention, and any disclosure to a separate QC operator. No registration/contact/trial was initiated.

**Disposition:** technical_candidate_legal_blocked. Do not ingest.

### KHL — no independent QC source found; official wrappers are rejected

The SportsDataverse KHL package documents its source endpoints as KHL site REST (www.khl.ru/rest) and the KHL Webcaster API (khl.api.webcaster.pro). Its helper functions wrap those endpoints. This is a useful access path to official KHL records, but not an independent collection source.

Goalserve and Statorium still have unknown field-level lineage. Their separate vendor identities do not establish independent capture. The KHL's own statistics crews, STM and Statistics Commission remain the authoritative collection/correction chain already documented in the main source-lineage audit.

**Disposition:** qc_gap_open. Do not label Goalserve vs Statorium or SportsDataverse vs either one independent. The only defensible future control paths are (a) an independently documented third-party event-capture workflow with rights, or (b) a controlled manual/video audit on a reproducible sample, explicitly labelled as human audit rather than an independent data feed.

### Major football — Wyscout is a concrete technical QC candidate; Opta is not a universal control against FIFA-aligned events

A peer-reviewed study comparing football event/tracking datasets identifies Wyscout as the source of event data in one evaluation set. Researchers manually checked event timing and corrected missing/duplicate events against broadcast video; approximately 3% of events were added or removed. This demonstrates that Wyscout event data can be evaluated through a distinct observation/review workflow, but it does not prove Wyscout's upstream lineage for every competition or field.

Stats Perform describes Opta as collected by its own analysts, in-stadium analysts and proprietary technology. However FIFA publicly states that Stats Perform is its Official Betting Data & Betting Streaming Distributor and that key match events are aligned between Stats Perform and FIFA and validated by FIFA. For those key events, Opta and FIFA are not independent controls after alignment/correction.

FIFA also describes a separate tracking/video automated event-data process, with operator validation for selected key events. This is useful as a technical reference, but not a general Match-Factor historical commercial feed licence.

StatsBomb Open Data provides match events, lineups and selected 360 files for research/public football analytics. Its stated purpose is research and genuine interest; it is not cleared for this commercial project. Do not ingest it into the commercial corpus.

**Disposition:** Wyscout advances to technical_qc_candidate_rights_lineage_unverified, only for competitions where its event capture path is documented separately from the primary source. Opta remains a strong premium primary candidate, not an automatic control against FIFA-aligned key events. No football source pair is approved.

## Updated decision table

| Sport | QC finding | State |
|---|---|---|
| NHL | MySportsFeeds has a credible distinct initial play-capture workflow; league correction convergence and API commercial rights unresolved | Technical candidate; legal gate blocked |
| NBA | Same as NHL | Technical candidate; legal gate blocked |
| KHL | No independent vendor/control feed established; SportsDataverse is official KHL REST/Webcaster wrapper | QC gap open |
| Major football | Wyscout is a concrete separate event-data candidate for competition-specific review; FIFA/Opta key-event alignment rules out assuming independence there | Technical candidate; lineage/rights gate open |
| MLB | Retrosheet remains usable for selected historical QC with attribution and direct-vs-deduced stratification | Historical QC candidate, subject to field/season checks |
| NFL | Sportradar remains conditional by era/field; official NFL sourcing/corrections limit independence | Conditional |
| Tennis | No independent commercial QC source approved | QC gap open |
| Volleyball | No independent commercial QC source approved | QC gap open |

## Evidence and sources

- MySportsFeeds data collection method and league correction convergence: https://www.mysportsfeeds.com/faq/
- MySportsFeeds website-use terms (not an API commercial licence): https://www.mysportsfeeds.com/terms-use/
- MySportsFeeds commercial pricing, currency, feed tiers and historical season access: https://www.mysportsfeeds.com/feed-pricing/
- KHL REST/Webcaster source mapping in SportsDataverse: https://py.sportsdataverse.org/docs/0.2.0/khl/
- KHL REST/Webcaster function references: https://fastrhockey.sportsdataverse.org/reference/khl_player_stats.html
- Stats Perform / Opta collection methodology: https://www.statsperform.com/faqs/stats-perform-faqs-opta-brand-data-products/
- FIFA statement on official betting-data distributor and aligned/validated key events: https://inside.fifa.com/innovation/innovating-the-game/football-data-ecosystem
- FIFA automated event collection and manual validation model: https://inside.fifa.com/innovation/innovating-the-game/automated-event-data-collection
- Peer-reviewed study of football event/tracking datasets and manual Wyscout event corrections: https://pmc.ncbi.nlm.nih.gov/articles/PMC11025972/
- StatsBomb Open Data scope and research purpose: https://github.com/statsbomb/open-data

## Operational status

- No primary or control source newly approved.
- No account/key/trial/payment/provider contact.
- No data downloaded/imported.
- No Supabase migration, production ingest, deployment or merge.
- PR #52 remains Draft.
- Previous commit 4b57548a89b71ba8505ea710ea743ffd7667e776 passed CI (run 47524298229). This follow-up document requires its own CI result.
