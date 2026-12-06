# NHL public API rights clarification — 2026-12-06

## Scope

This note checks whether the publicly reachable NHL JSON endpoints can qualify as a free commercial Match-Factor source. It is a rights-screening note, not legal advice or a source approval.

## Official terms are controlling

Official NHL Terms of Service:
https://www.nhl.com/info/terms-of-service

Section 7 (Intellectual Property) states that NHL services and NHL content may be accessed, used and displayed only for non-commercial, informational, personal use. It further restricts copying, reproduction, distribution, publication, database entry, modification, derivative works and other exploitation unless expressly permitted in writing or by applicable law. Embedded NHL content is also limited to non-commercial use.

The terms identify NHL content as NHL-owned or third-party-licensed material. A technically public endpoint, undocumented API, permissive robots.txt, or community-written client does not grant a commercial data license.

## Technical endpoint evidence — not a license

A third-party endpoint investigation published 2026-11-02 reports that:
- `api-web.nhle.com/v1` exposes schedules, scores, standings, rosters, box scores and play-by-play;
- `api.nhle.com/stats/rest/en` exposes statistical tables;
- no API key was needed in the investigator's tests;
- the endpoints are the feed behind NHL.com/NHL apps.

Source: https://sportsapis.dev/nhl-api

This source is useful only as technical endpoint documentation. Its own terms analysis points back to NHL's non-commercial/personal-use restriction. It does not create independent ownership, provenance, or rights.

## Match-Factor decision

1. **Do not** classify the NHL public API as a free commercial Primary or Control.
2. **Do not** collect, retain, train on, or use NHL API-derived statistics for Match-Factor's revenue-generating betting analysis without written NHL permission or another demonstrable rights basis.
3. An SDK/wrapper (including SportsDataverse or other community clients) changes the access method, not the underlying rights or upstream owner.
4. Keep NHL API-derived candidate records out of verified facts, backtests, model inputs and public betting outputs unless the exact dataset and intended use are separately cleared.
5. Continue prioritizing a provider that can document field-level upstream provenance, the chain of rights for commercial betting-derived outputs, retention/model permissions, and independence from any existing ESPN/NHL-derived source.

## Cross-check: NBA

NBA.com Terms of Use, Section 9, expressly limits NBA Statistics to legitimate news reporting or private non-commercial use and prohibits gambling-related use:
https://www.nba.com/termsofuse

This independently confirms that an unofficial NBA wrapper does not cure the rights issue. The existing NBA exclusion remains unchanged.

## Direction coverage

This note concerns the NHL direction only. It does not add a ninth sport or alter the fixed eight-direction catalogue:
NHL, NBA, KHL, major football, tennis, American football (NFL and NCAA Football competitions), volleyball, and MLB.

## Operational boundary

Research/documentation only. No API calls to NHL endpoints, account creation, credentials, ingestion, database writes, source promotion, Production/Render changes, or PR merge were performed.
