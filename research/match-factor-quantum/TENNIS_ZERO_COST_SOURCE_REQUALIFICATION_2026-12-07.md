# Match-Factor — tennis zero-cost source requalification (2026-12-07)

## Decision

Two materially interesting tennis datasets surfaced:
1. **Valuebetennis open dataset:** 482,062 ATP/WTA singles matches from 2021-01-01 through 2026-12-06, CC BY 4.0 as declared by publisher, including opening/last pre-match Pinnacle odds and UTC match time. This is a **promising bounded Primary candidate / not promoted**. Upstream field-level rights and provenance still need review; no independent Control has been qualified.
2. **Cito / tennisdataset.com 30-day sample:** zero-signup public sample declares CC BY 4.0 and exposes match results, Elo, serve stats and bookmaker odds. This is an **unqualified discovery lead only**. Full archive, historical odds and live services require paid plans; upstream source lineage and rights chain for the sample are not sufficiently documented.

No data files were downloaded, no API endpoints were called, no account or key was created, and no paid service was used.

## 1. Valuebetennis — promising recent tennis Primary candidate, not an independent Control

### Public dataset facts

The publisher's open-data page states:
- 482,062 settled ATP and WTA singles matches since 2021-01-01.
- One CSV per season (2021–2026), updated through 2026-12-06.
- Fields: stable match ID, UTC date/time, tournament ID/name/category, tour, surface, round, player IDs, opening odds, last odds before match, winner, final score and duration.
- Opening and closing odds are identified as Pinnacle prices; the publisher says these are the odds it recorded and that they may differ from other sources depending on recording time.
- The files are published under CC BY 4.0, with explicit commercial reuse, redistribution and modification permitted subject to attribution.

The methodology page says matches since 2021 are imported live as they are scheduled and played. It distinguishes this from pre-2021 retrospective bulk imports, whose reliability is not guaranteed; those older matches are not in the public dataset and are used for training only. It also says the public corpus covers ATP and WTA singles, while alerts cover ATP singles only.

### Rights and provenance caveats

- The dataset-level CC BY 4.0 is a clear positive statement by the publisher for its published files. Preserve the exact attribution and version/date.
- The methodology lists separate upstream source categories: tennis-data.co.uk, Jeff Sackmann's CC BY-NC-SA 4.0 repositories, ATP/WTA official ranking publications, and Pinnacle Betting Resources for odds/margin/closing-price reference.
- The public documentation does not yet provide per-field/per-row upstream provenance for the final results, player identities, rankings, duration and Pinnacle odds. It is therefore not yet established which fields are the publisher's own live observations versus derived from or copied from upstream datasets.
- The publisher's statement that it records odds does not by itself establish the rights to commercially redistribute Pinnacle-origin price observations. The same applies to official ranking data and any third-party source used for player/match fields.
- The site's corporate terms identify the digital services as offered under the Valuebetennis trade name by VBTech Limited (Hong Kong). This identifies a legal operator for follow-up, but is not a legal opinion on the scope of its CC BY grant or upstream rights.
- The dataset is a single provider's compilation and therefore cannot be its own independent Control. It may be a bounded Primary candidate only after field-level rights and reproducibility are cleared.

### Match-Factor disposition

**PROMISING BOUNDED PRIMARY CANDIDATE — NOT PROMOTED.**
Do not ingest, mirror, or use in model training yet. Next gates:
1. Obtain or inspect the dataset's per-field source/provenance statement without downloading files.
2. Determine whether Pinnacle odds are the provider's own observations, and whether redistribution under CC BY 4.0 is supported by its upstream terms or another legal basis.
3. Establish the exact source for final results and whether it is independently captured from ATP/WTA official match records or copied from a third-party feed.
4. Pin release date, file hashes, correction/version history, UTC capture timestamps and match ID stability.
5. Find a separate, rights-cleared source family for Control, then compare identical matches/fields and calculate disagreements.
6. Do not treat Jeff Sackmann or tennis-data.co.uk as an automatically permissible control: Sackmann is non-commercial; tennis-data.co.uk is governed by its own site terms.

Sources:
- Open data and explicit CC BY 4.0 grant: https://www.valuebetennis.com/en/donnees.htm
- Methodology and upstream source list: https://www.valuebetennis.com/en/methodologie.htm
- Guide comparing datasets and stated licences: https://www.valuebetennis.com/en/guide/base-de-donnees-tennis.htm
- Legal operator (VBTech Limited): https://www.valuebetennis.com/en/cgv.htm

## 2. Cito / tennisdataset.com — public 30-day sample is not a free full archive

### Public claims

The site advertises:
- A zero-signup 30-day ATP/WTA sample in CSV/Parquet, declared CC BY 4.0.
- Preview tables for results/Elo/odds, serve and break-point statistics, per-set statistics, surface Elo and opening/closing bookmaker odds.
- A 2.1M+ match archive and additional historical odds/REST/real-time products.
- Free plan at $0 with 30-day samples and 500 API calls/month; full archive and bulk CSV require a $299/month Business plan; other historical/live tiers are paid.

The visible sample rows include Pinnacle and other bookmaker labels with UTC timestamps, but sample rows and a repository licence label do not alone establish the underlying rights chain.

### Match-Factor disposition

**UNQUALIFIED DISCOVERY LEAD ONLY.**
- The free sample is potentially useful for schema inspection if a later approved task explicitly allows a no-signup sample download; no download or API request was made in this pass.
- The full historical archive, historical odds and live services are excluded by the strict zero-budget rule.
- The site does not provide sufficient source-by-source provenance for the match facts, serve statistics, Elo calculations and bookmaker odds on the reviewed pages. Do not promote the CC BY 4.0 sample until this is documented.
- Do not create a Cito account or API key. Do not start a paid tier or trial.

Sources:
- ATP dataset overview and sample claims: https://tennisdataset.com/atp-tennis-dataset/
- Pricing, free-sample limits and paid full-archive details: https://tennisdataset.com/schema-and-pricing/

## 3. Existing tennis sources reconfirmed as blocked

- TennisMyLife offers broad ATP/WTA historical CSVs and live updates, but its terms limit use to personal, educational and non-commercial research. Commercial model training/validation and commercial prediction publication require prior express written permission.
- Live Tennis API public point-by-point sample is CC BY-NC 4.0.
- Jeff Sackmann ATP/WTA/Grand Slam datasets and mirrors remain CC BY-NC-SA 4.0.
- The one-season ATP 2015 CC BY 4.0 sample remains a narrow historical test fixture only, not a broad/live source or independent Control.

Sources:
- TennisMyLife terms: https://stats.tennismylife.org/tennis-match-database
- Live Tennis sample: https://doi.org/10.5281/zenodo.23018680
- Sackmann mirror terms: https://github.com/Aneeshers/tennis-sackmann-archive
- ATP 2015 sample: https://datasetcatalog.nlm.nih.gov/dataset?q=0003342454

## Eight-direction status — no change to global readiness

1. **NHL** — HSP historical candidate; Hockey Databank is partly sourced from HSP and cannot be counted as independent Control.
2. **NBA** — BLOCKED; NBA-origin rights restrictions remain.
3. **KHL** — BLOCKED; no independently sourced, rights-cleared Control.
4. **Major football** — WFD historical candidate; Proyecto Libero remains unqualified pending per-edition upstream rights.
5. **Tennis** — Valuebetennis is a promising bounded recent Primary candidate pending field-level rights/provenance; Cito sample unqualified; no independent Control.
6. **American football (NFL + NCAA Football)** — bounded historical candidates only; Spalding's guide is a narrow early-NCAA archival cross-check lead, not broad Control.
7. **Volleyball** — BLOCKED; no independent zero-cost commercially cleared pair.
8. **MLB** — Retrosheet conditional historical candidate; no independent same-field Control.

**Global conclusion:** no production-ready, commercially/betting-cleared independent Primary/Control pair is qualified for any of the eight directions.

## Audit boundary

Strict zero budget. No purchases, subscriptions, paid trials, paid APIs, account/key creation, downloads, API requests, ingestion, database writes, source promotions, Render/Production changes, deployments or merges.
