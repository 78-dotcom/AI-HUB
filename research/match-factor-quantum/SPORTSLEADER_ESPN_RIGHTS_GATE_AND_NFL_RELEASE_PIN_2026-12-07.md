# Match-Factor — ESPN/Sportsleader rights gate and NFL schedule release pin (2026-12-07)

## 1. Sportsleader MCP correction

Current repository README (checked 2026-12-07) documents:
- 43 tools, not 54.
- 4 resources, 7 resource templates, 5 prompts.
- 30 verified leagues across 11 sports.
- Live data is primarily fetched from ESPN.
- Historical exports cover MLB, NBA, NFL, NHL, NCAA FBS football and men's NCAA basketball.
- Historical exports do not include KHL, volleyball, tennis or major football.
- The source repository is MIT-licensed as software, but its data repository explicitly states that no additional data licence is granted and underlying source terms continue to apply.

References:
- https://github.com/WalrusQuant/sports-leader-mcp
- https://github.com/WalrusQuant/sportsleader-data

## 2. Rights decision

Disney Terms of Use (US, last updated 2024-05-24), Section 2, grant a limited personal/noncommercial consumer licence and expressly restrict, absent permission:
- automated access, monitoring, copying or extraction using robots, scripts or other automated means;
- compiling/building/contributing to datasets or databases;
- AI tool/model development, modification, fine-tuning, training, testing, benchmarking or validation;
- commercial/business use or enabling third parties to do so.

Official terms: https://disneytermsofuse.com/english/

sportsleader-data separately says its files are convenience copies of upstream data, no additional licence is granted, and underlying source terms remain applicable.

**Disposition:** Sportsleader/ESPN data must not be ingested into, used to train/validate, or used as an automated source for the Match-Factor betting model or commercial product unless express permission covering the intended use is obtained from ESPN/Disney and all other named upstream owners. The MIT software licence does not license the underlying sports data.

The private ChatGPT plugin package remains a technical integration artifact only. Its connection state is not confirmed, and no MCP calls were made. Do not connect/use it for Match-Factor collection pending rights clearance.

## 3. NFL source candidate pinned

GitHub release API for nflverse/nflverse-data, tag schedules, was inspected on 2026-12-07.

Asset:
- games.csv
- size: 2,193,433 bytes
- SHA-256: 509fa922cbc879922b7e443c31eba50ff66b07c640d2010ca96d12190d60e262
- asset updated: 2026-12-06T21:26:50Z
- URL: https://github.com/nflverse/nflverse-data/releases/download/schedules/games.csv
- release: https://github.com/nflverse/nflverse-data/releases/tag/schedules
- release body says schedule data is maintained in Lee Sharpe's nfldata.

nflverse states the majority of its data (excluding FTN datasets as of October 2026) is CC BY 4.0 and may be used commercially with attribution to nflverse and the named upstream provider. FTN datasets are CC BY-SA 4.0 and are excluded from a proprietary/commercial model unless share-alike obligations are accepted.

Licensing reference: https://github.com/nflverse

**Disposition:** bounded NFL schedule/results dataset candidate. Exact release metadata pinned in mfq.research_observations; file has NOT been downloaded or ingested. NCAA FBS remains separately labelled within the American-football direction and is not included in this schedule asset.

## 4. Current eight-direction working status

1. NHL — Sportsleader/ESPN path blocked pending rights. HSP historical candidate remains available for 1917-18–2008-09 with mandatory attribution; still requires file-level validation.
2. NBA — Sportsleader/ESPN and NBA-origin stats blocked absent rights for betting-model use. BoxScore Lab/PBP Stats remain candidate sources pending exact rights and provenance checks.
3. KHL — KHL REST/Webcaster and IceStat are dependent KHL-family sources; user allows dependency, but public/hosted reuse rights and sanctions/legal conditions remain unresolved. Do not publish/mirror data pending clearance.
4. Major football — WFD historical results candidate (CC BY 4.0, row-level upstream source/licence) remains pending archive hash/schema validation; no advanced or live fields.
5. Tennis — Valuebetennis ATP/WTA singles 2021+ remains a bounded CC BY 4.0 candidate, pending per-field upstream rights review, especially Pinnacle-origin odds; no independent Control required.
6. American football — NFL: nflverse schedule release pinned above; broader exact CC BY 4.0 release assets can be added after release-level review. NCAA FBS requires its own candidate source.
7. Volleyball — no broad historical source cleared yet. Free scoreboard aggregator may be used for daily fixtures; FIVB/commercial API restrictions remain.
8. MLB — Retrosheet historical archive remains the preferred candidate with mandatory attribution; actual file pin and validation still pending.

## 5. Next data work

- Download and verify the pinned NFL CSV using a permitted client path; recompute SHA-256, inspect schema, duplicates, date range, nulls and corrections before any score-history rows are inserted.
- Pin WFD, Retrosheet, HSP and Valuebetennis assets at exact release/version/hash level.
- Keep a source dependency graph and field-level provenance. A dependent aggregator is acceptable under the user's policy, but it must not be labelled independent.
- Do not use Sportsleader/ESPN data for MFQ model collection until express rights are confirmed.
- No paid API, account/key creation, Render change, deployment, source promotion or PR merge in this pass.
