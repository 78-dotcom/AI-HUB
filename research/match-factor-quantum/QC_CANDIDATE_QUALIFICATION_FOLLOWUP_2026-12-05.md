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


## Second qualification pass — API rights, revision windows and KHL fallback

### MySportsFeeds — independence strengthened; commercial API rights still not established

The current FAQ gives unusually specific provenance evidence: MSF describes itself as its own data source, combining subscriber-submitted play reports (reviewed by moderators) with its own staff's live play entry and reconciliation. It says statistics are derived from those plays. This is stronger evidence of a distinct initial capture path than a generic aggregator claim.

The same FAQ says discrepancies often arise from league changes made overnight or days after a game. The QC protocol must therefore preserve the first MSF-observed version separately from subsequent MSF edits and league-driven corrections. Final settled values alone cannot establish independent capture.

The public commercial pricing page confirms NHL/NBA availability and separate CORE, STATS and DETAILS feed tiers. CORE alone is not enough for Match-Factor's game-level player/team histories; the relevant STATS and DETAILS feeds must be priced and qualified separately. The public website Terms of Use expressly govern use of the website and its content, not a sufficiently detailed commercial API data licence. The public material reviewed does not expressly grant Match-Factor's required model training/backtesting, betting decision-support, QC sharing or audit-retention rights.

**Disposition remains:** technical_candidate_legal_blocked. Do not register, trial, download or ingest. If this provider is ever advanced, require its API agreement and field-level rights schedule before any sample data is retained.

Evidence: https://www.mysportsfeeds.com/faq/ ; https://www.mysportsfeeds.com/data-feeds ; https://www.mysportsfeeds.com/feed-pricing/ ; https://www.mysportsfeeds.com/terms-use/

### Wyscout — technical depth is real; API licence and durable point-in-time history remain blockers

The current Wyscout API reference documents match events with event types, timestamps, locations and possession context; match- and player-level advanced statistics; fixtures and historical season match lists. This is technically relevant to football QC and model features.

However, the API's updated-objects endpoint only allows polling back up to 168 hours (one week). That is an update-discovery window, not a durable immutable revision archive or arbitrary as-of-time reconstruction. It is not sufficient by itself to recreate what the API showed before a historical kickoff.

The public individual Platform Terms (last version 21 Aug 2023) make the applicable commercial offer part of the contract and state that offer prevails over general terms. They do not expressly grant the requested Match-Factor rights to retain raw API records for model training/backtesting, betting decision support, independent QC comparisons and post-termination audit retention. They also prohibit transfer/sublicensing of service access. Hudl's current Data API marketing describes Database, Stats, Events and Physical Data packs, but marketing is not a licence schedule.

**Disposition:** retain Wyscout as a high-value football technical candidate only. No rights clearance, no reliable historical point-in-time proof, and no independent-control approval until a signed API/commercial schedule resolves those items by competition and field.

Evidence: https://apidocs.wyscout.com/ ; https://p-cms-1.hudl.com/products/wyscout/data-api ; https://static.hudl.com/craft/legal/Wyscout-Platform-Individual-Terms-and-Conditions_2023-08-21.pdf

### KHL — define a manual video audit instead of pretending another feed is independent

The 2025 KHL Sports Regulations identify the official statistics chain: KHL Statistics and Analytics Department, approved club statistics crews and STM. The Statistics Commission can correct official reports using STM data and/or competition video, with corrections published by KHL. The league's 2026/27 seminar confirms that match actions are captured live by club crews both manually and with automated counting.

This means a second vendor that republishes KHL's official report is not an independent control. Until an independently collected and rights-cleared KHL feed is demonstrated, the defensible fallback is a separately labelled manual_video_audit, not a second API source:
1. Draw a reproducible random sample of completed matches and stratify by season, home/away club and stat category.
2. Use a lawfully accessible video source whose licence permits internal analysis and evidence retention; do not copy KHL API/stat records into the audit input.
3. Two reviewers independently code only directly observable fields (for example goals, timing, credited participants where visible, and selected shots); retain reviewer, video source/timecode, observation timestamp and disagreement record.
4. Adjudicate disagreements with a third reviewer and preserve both original observations plus adjudication.
5. Mark unobservable/ambiguous fields not_auditable; do not force a pass. Do not treat video as a reliable independent measure for every hit, faceoff, blocked shot or on-ice shift.
6. Compare the resulting audit against the primary record only after the independent coding is locked. Track field-specific agreement and error rates.

This closes part of the QC-method gap without falsely claiming a second data vendor. It does not create historical data rights or authorize production ingestion.

Evidence: https://www.khl.ru/documents/KHL_sports_regulations_2025_eng.pdf ; https://www.khl.ru/news/2026/08/24/564336.html

## Revised next gate — stop vendor browsing and qualify actual samples only after authorization

The public-source discovery pass has reached diminishing returns. Further vendor-name searches are not a substitute for signed rights schedules or observed sample records. The remaining blockers are now concrete:
- NHL/NBA: MSF commercial API agreement + first-observed/revision sample.
- KHL: manual video-audit protocol and lawful video source, unless an independently collected provider proves lineage.
- Major football: Wyscout API commercial schedule + competition/field lineage + revision/PIT sample; keep FIFA/Opta alignment exclusions.
- Remaining sports: retain existing source-specific decisions; do not relax rights or independence gates to fill the matrix.

No account, key, free trial, provider contact, purchase, download, data import, migration, deployment or merge was performed in this pass.


## Third qualification pass — Hudl/Wyscout explicit AI restriction

A review of Hudl's current User Terms of Service (crawled 2026-12-05) materially changes the Wyscout disposition. The terms prohibit automated means (including bots, scrapers, crawlers or AI tools) to access, collect or extract service data, and prohibit using Hudl Content or service data to train, fine-tune or develop ML/AI models, except where the terms expressly provide otherwise or Hudl gives written permission. The current Organization EULA is even narrower for organization content: it restricts copying, downloading, derivative works and ML/AI training/development, and limits content to internal organization use in the amateur sports industry unless expressly permitted.

Hudl's Wyscout FAQ says content is supplied under rights agreements with leagues, clubs and rights-holders for professional purposes and a B2B audience. That describes Hudl's distribution rights and intended customer market; it does not override the explicit customer-side AI/data-use restrictions.

**Revised disposition:** Wyscout is commercial_model_use_blocked_without_explicit_written_exception, not an active technical QC candidate for Match-Factor. Reopen only if a signed order form/data licence expressly overrides the restrictions and permits: commercial predictive-model training/backtesting; betting analytics/decision support; automated API retrieval; internal raw-data retention; independent QC comparison and audit retention; and the required competition/field-specific coverage and revision history. No account or contact initiated.

Evidence:
- https://www.wyscout-apps.hudl.com/terms
- https://www.wyscout-apps.hudl.com/eula
- https://www.hudl.com/en_gb/products/wyscout/faq

## Updated disposition and stopping rule

- NHL/NBA MySportsFeeds: technically credible separate initial play-capture path, but no API commercial rights schedule or revision sample; legal gate closed.
- Football Wyscout: explicit Hudl AI/data-use restrictions; blocked unless an express written exception is part of the signed commercial schedule.
- KHL: no independent vendor feed demonstrated; manual video audit remains a distinct QC method only, subject to lawful video access and evidence-retention rights.
- Do not spend further cycles searching generic vendor lists. The public evidence now supports a finite qualification checklist. Next useful work requires either (a) an already-authorized rights-cleared sample, or (b) user's explicit authorization to approach providers for written terms. Until then, no provider is promoted and no data enters the commercial corpus.
