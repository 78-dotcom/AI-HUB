# Match-Factor — Proyecto Libero rights requalification (2026-12-07)

## Decision

**Downgrade Proyecto Libero from “promising bounded football Control candidate” to “UNQUALIFIED / RIGHTS-REVIEW HOLD”. Do not promote it to Primary, Control, or production ingestion.**

This is a correction to the 2026-12-07 independent-Control discovery addendum. The earlier assessment correctly identified the dataset-level CC BY 4.0 statement, but it did not yet resolve the underlying-source rights for the edition inspected.

## What was verified

1. The public release index identifies release `2026.10`, as-of date `2026-10-12`, and publishes JSON paths and per-edition coverage metadata. The index lists five football competitions: Balkan Cup, UEFA European Championship, FIFA Confederations Cup, Nordic Championships and FIFA World Cup.
2. The site's methodology says each datum is tied to an identified source and retrieval date; each edition identifies a primary source, discarded alternatives and coverage state (complete, partial or absent).
3. The site's licence page says the data and compilation are CC BY 4.0 and may be reused commercially with attribution. It separately says verbatim match sheets reproduce cited sources and are **not relicensed**; rights remain with their original authors.
4. The inspected FIFA World Cup 1930 edition page reports 18/18 match sheets and names RSSSF as the sole primary source. It explicitly says no alternative sources are recorded. The three cited source documents are RSSSF pages.
5. RSSSF's own Charter states that the archive data are subject to copyright. It also says the foundation's goal is not to make a profit; this is not itself a precise commercial-use licence or permission for third-party commercial reuse.

## Consequence for Match-Factor

- A CC BY 4.0 statement for Proyecto Libero's compilation does not automatically clear verbatim source sheets or upstream RSSSF material.
- The 1930 World Cup edition cannot currently be used as a rights-cleared Control merely because the Proyecto Libero catalogue is CC BY 4.0.
- It may still be a useful *discovery and reconciliation index*. That does not authorise copying, hosting, redistributing, or commercial model use of source-derived records.
- Do not infer that all 76 editions have the same upstream source or rights state. Each edition and each field must be checked independently.
- Do not infer source independence from the different repository/domain. For the inspected 1930 edition, RSSSF is the sole declared source. WFD rows sourced from openfootball/aisteve may have a different upstream family, but the rights and same-match overlap must be tested separately before any Control qualification.
- The public JSON/HTML availability does not establish a right to mirror or ingest source material. No JSON dataset was downloaded and no API or data endpoint was called in this audit.

## Required qualification gates before reconsideration

1. Enumerate all 76 editions and extract only their declared source metadata and coverage flags.
2. Group editions by upstream source family; do not treat different RSSSF pages/authors as independent sources if they belong to the same archive.
3. Inspect the rights terms for each primary and alternative source. A source without an explicit commercial reuse grant or otherwise documented legal basis remains blocked.
4. Separate normalized facts/compilation from verbatim sheets and any expressive source text; preserve required attribution and do not redistribute verbatim material absent permission.
5. For only those editions that pass rights review, map stable match keys to the WFD v1.0.0 subset and quantify overlap, unmatched records, score disagreements, date discrepancies and duplicate/alias team names.
6. Establish correction/version history, retrieval timestamps, completeness and record-level provenance before any field is eligible.
7. Only then assess whether a genuinely independent same-field Control exists. No majority vote and no repository-level licence shortcut.

## Eight-direction status — unchanged except football lead downgraded

1. **NHL** — BLOCKED for commercial/betting model use pending written rights or a separately sourced and rights-cleared alternative. HSP remains a historical research lead, not a qualified Control.
2. **NBA** — BLOCKED; NBA-origin statistics remain subject to the gambling-related restriction absent express consent.
3. **KHL** — BLOCKED; KHL REST and Webcaster remain one source family; publication and commercial rights unresolved.
4. **Major football** — WFD remains a bounded historical-results candidate under its per-row CC0 upstream filter. Proyecto Libero is now an unqualified rights-review lead, not a qualified Control. No independent pair.
5. **Tennis** — BLOCKED for broad/live commercial use; the large reviewed archives remain non-commercial or otherwise unqualified.
6. **American football (NFL + NCAA Football)** — exact nflverse CC BY 4.0 releases remain bounded candidates; FiveThirtyEight NFL and James Howell NCAA remain historical research candidates, not proven independent same-game Controls.
7. **Volleyball** — BLOCKED; no independently observed, zero-cost, commercially cleared source pair qualified.
8. **MLB** — Retrosheet remains a conditional historical Primary candidate with its mandatory notice; no independent zero-cost same-field Control qualified.

**Global conclusion:** no production-ready Primary/Control pair is qualified for any of the eight directions.

## Sources reviewed

- Proyecto Libero release index: https://proyectolibero.org/index.json
- Proyecto Libero methodology: https://proyectolibero.org/en/metodologia/
- Proyecto Libero licence: https://proyectolibero.org/en/licencia/
- FIFA World Cup 1930 edition: https://proyectolibero.org/es/futbol/copa-del-mundo/1930/
- RSSSF Charter: https://www.rsssf.org/charter.html
- WFD historical results dataset: https://huggingface.co/datasets/mattcrawford/world-football-match-results

## Audit boundary

Research/documentation only. Zero budget. No paid services, paid API calls, account/key creation, dataset downloads, API requests, ingestion, database writes, source promotions, Render/Production changes, deployments or merges.
