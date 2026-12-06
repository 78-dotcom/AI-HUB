# Free-tier source rights recheck — 2026-12-06

## Purpose and decision rule

This is a focused recheck of newly surfaced free-tier providers for Match-Factor's eight directions. It is a qualification note, not an approval, source assignment, or ingestion instruction.

A free API key is not enough. A source must also permit the intended automated collection, retention, historical analysis, model use, betting-related commercial output and QC role. Its upstream lineage must be sufficiently disclosed to establish whether it is genuinely independent from the other source in a Primary/Control pair.

## New leads and dispositions

### NHL — PuckAPI

- Product: https://puckapi.com/
- Timing and rights: https://puckapi.com/docs/timing-and-rights
- Current published free tier: 500 credits per month, no payment card; calls cost 1–25 credits depending on endpoint.
- Coverage advertised: NHL schedules, stats, play-by-play, odds and historical play-by-play back to 2010-11.
- Provider terms state that data may be stored while the account is open, used for research/backtesting/model training and used in commercial products, including betting-related forecasts and derived probabilities. Raw/bulk feed redistribution is prohibited.
- Important qualification gap: PuckAPI says it combines public sources, archives and its own models, but does not publish a source list per dataset. It explicitly does not grant league rights. Its commercial-use permission therefore does not, by itself, prove rights to every underlying third-party field or establish independence from ESPN/NHL-derived data already held by Match-Factor.
- **Disposition:** strongest newly surfaced no-card/free-tier NHL lead for a narrowly scoped technical qualification. Do not assign Primary or Control yet. First request written field-level upstream provenance and confirmation that its rights chain covers storage, model inputs and betting-related commercial derived outputs for the exact endpoints. Do not count it as independent from ESPN or official NHL data until that lineage is established.

### Volleyball — Volleyball API

- Product: https://volleyballapi.com/
- Pricing: https://volleyballapi.com/pricing
- Terms: https://volleyballapi.com/terms
- Published free tier: 50 calls/day, 10/minute, no card; free access is for trying the service and hobby projects. Commercial use is listed for paid tiers, beginning at $39/month.
- Paid plans advertise historical results since 2001, rally-by-rally data and player figures. The free tier does not provide the commercial permission needed for a revenue-generating Match-Factor channel.
- Terms prohibit bulk replication, redistribution of the data itself and building a competing data product.
- **Disposition:** useful coverage lead, but not a qualifying free commercial source. Do not use the free tier for Match-Factor production, betting output or model training. No paid plan is authorized by this review.

### KHL — SportStatsAPI

- KHL coverage: https://sportstatsapi.com/coverage/hockey/russia/khl/
- Terms: https://sportstatsapi.com/legal/terms/
- Published free tier: 100 requests/day, email verification, no card; the free tier is expressly non-commercial, delayed and limited. Paid hockey coverage is advertised from $79/month.
- **Disposition:** not eligible for the current no-paid commercial workflow. A free technical trial would not qualify for production, model or public betting use. Keep KHL automated ingestion blocked until an appropriate rights basis and independent Control are documented.

### NBA — NBA Stat

- FAQ: https://nbastat.io/faq
- The provider says its API and data are for personal, non-commercial entertainment; commercial extraction or use in another product requires a prior written agreement and any third-party permissions.
- Separately, NBA.com terms prohibit gambling use of NBA Statistics. An unofficial wrapper or API does not cure underlying rights restrictions.
- **Disposition:** do not use NBA Stat or NBA.com as a Match-Factor Primary or Control without written rights that specifically cover the underlying data and the intended use. Keep NBA.com-derived legacy rows excluded from model/betting use.

## Existing candidate status carried forward

- **MLB / Retrosheet:** remains the strongest documented historical commercial-use candidate, subject to mandatory attribution. It is not a live 2026 feed and does not provide an independent Control by itself.
- **NFL / nflverse:** candidate only at the exact dataset/release level. Verify the licence and underlying provenance for every dataset; isolate FTN CC-BY-SA material from CC-BY 4.0 datasets.
- **NCAA football / CFBD:** commercially promising under its published terms, but upstream completeness, field-level lineage and independent Control still need evidence.
- **Major football / OpenLigaDB:** ODbL 1.0 can permit commercial use with attribution/share-alike obligations, but community-entered data, uneven coverage and no immutable historical snapshots limit it to a non-decisive score cross-check until qualified.
- **Tennis:** newly surfaced free datasets remain research/non-commercial or require a paid commercial plan. Live Tennis API's public research sample is CC BY-NC 4.0; TennisMyLife states personal/educational/non-commercial use only. Neither is approved for Match-Factor commercial betting output.
- **KHL and volleyball:** no qualifying free commercial Primary/Control pair identified in this recheck.

## Operational conclusion

1. Do not ingest any of these new leads automatically.
2. Do not weaken the database rights gate to fit a free tier.
3. PuckAPI is the only new no-card free-tier lead in this pass worth prioritizing for a written, field-level provenance/rights clarification; it remains unapproved.
4. No Primary/Control pair is created by this document. The model remains blocked wherever the live verified-data gates and source qualification requirements are not met.
5. Keep all Production, Render and provider-account state unchanged during this research pass.
