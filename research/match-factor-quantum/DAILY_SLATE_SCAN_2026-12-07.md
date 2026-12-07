# Match-Factor daily slate scan — 2026-12-07

## Decision summary

**No confirmed bet is issued in this scan.** One conditional NBA candidate is retained for price monitoring only. The available quote sources conflict materially, and the production hybrid evidence/calibration gate is not satisfied.

This is a same-day research scan, not a validated production forecast, placed bet, or archived pre-match prediction.

## Methodology supersession — last-20 standard

This historical scan cites external last-ten form snapshots. It predates the MFQ standard changed on 2026-12-07 to **20 completed matches per team and 20 completed matches per tennis player**. Therefore this scan is not compliant with the current form-window standard and must not be used as a current model output, training example or qualifying backtest row. Its WATCH / NO BET disposition remains historical only.

## Conditional candidate — NBA

**Miami Heat ML at Indiana Pacers**

- Fixture: Monday 7 December, 7:00 PM ET (00:00 UTC on 8 December).
- Current team context: Miami 14–7, Indiana 8–14; last ten Miami 9–1, Indiana 4–6.
- Season scoring/defence: Miami 118.9 scored / 117.5 allowed; Indiana 112.2 scored / 114.9 allowed.
- Availability: Indiana — Tyrese Haliburton and Ben Sheppard out; Quenton Jackson out; T.J. McConnell day-to-day. Miami — Pelle Larsson day-to-day.
- Rest: Miami 3 days; Indiana 4 days.
- Database cross-check: latest eligible cross-checked result rows include Miami wins over Atlanta (105–100, Dec 1) and Washington (125–121, Dec 3), and Indiana wins over Cleveland (124–107, Dec 1) and Atlanta (127–119, Dec 2). NBA.com was used only for official score/date reference, not as a statistical feature source. Sportsleader/ESPN-derived stat payloads were excluded.

### Model run

A bounded normal-score Monte Carlo approximation was run with 20,000 iterations per implementation, using season scoring blended with opponent defensive allowance and reported absence adjustments:
- Indiana expected points: 112.25
- Miami expected points: 116.40
- Standard deviation: 12 points per team

Independent numerical implementations:
- Pure Python: Miami win 59.83%
- NumPy: Miami win 59.55%
- Difference: 0.28 percentage points

These raw outputs are not calibrated and are not adopted directly as the decision probability. Two external pre-match models published 55% and 56% for Miami. A conservative working probability of **55.5%** is used for price evaluation.

- Fair odds at 55.5%: **1.80**
- 5% EV price threshold: **1.90**
- Bookmaker quote: Miami -101 = **1.99**, Pacers -116. At 1.99, model EV is approximately **+10.4%**.
- A separate multi-source market aggregator reports Miami -122 / Pacers +113 (Miami decimal approximately **1.82**). At 1.82, the same conservative model gives only about **+1.0% EV**.

**Status: WATCH / NO BET until the actual executable price is independently confirmed at 1.90 or better and final availability is checked.** The 1.99 quote is a single-book outlier against the other market snapshot. Do not treat it as confirmed value until the discrepancy is resolved.

## Other directions — no qualifying selection

| Direction | Slate / candidate checked | Reason for passing |
|---|---|---|
| NHL | 4 fixtures; Columbus–Tampa examined | Tampa model estimate 61% against -162 (decimal 1.62), negative EV; NHL goalie board shows zero confirmed starters. |
| KHL | No Dec 7 fixture | League is in the Channel One Cup break after the Dec 6 matchday. |
| Major football | Sevilla–Málaga, Fiorentina–Cagliari, Venezia–Sassuolo | Market prices do not show a robust positive edge against the available model estimates; recent-form/model sources conflict. |
| Tennis | 12 calibrated-scope singles checked | Valuebetennis published zero model selections for the day; no sufficiently supported independent serve/return parameter set for the local tennis simulator. |
| American football | Cowboys–Seahawks (NFL) | Seattle win estimate 69.9%; market moneyline around -320 to -329 (decimal 1.30–1.31), negative EV. No NCAA FBS game today. |
| Volleyball | Aras Kargo–Beşiktaş women | Model 57%, fair 1.76; indicative market price 1.70, negative EV. |
| MLB | No fixtures | Off-season; zero games scheduled. |

## System-use and integrity notes

- Supabase was queried read-only. The latest cross-checked NBA score rows were used only as results/reference. NBA.com statistical metrics were not used to calculate the probability.
- Current database team-form snapshots have NULL `valid_for_utc` and stale last-primary-game dates; they were excluded from current pre-match features.
- The current service's probability API accepts supplied parameters; it does not fetch the research tables. The Monte Carlo run above was performed as a separate bounded research calculation, not through a claimed Supabase-to-model production adapter.
- The two numerical implementations were run on the same conditional NBA parameter set as an independent calculation check. The deployed NumPy/Pure-Python quantum state-vector dual backend remains a separate simulator; it does not predict sports outcomes.
- The portfolio QUBO/local-QAOA stage was not used to manufacture a pick. The hybrid API requires complete six-factor evidence and declared calibration provenance; this candidate does not yet satisfy those release gates.
- No picks journal entry was created, no wager was placed, no Supabase write was made, and no production deployment or PR merge occurred.

## Source URLs reviewed

- NBA team form, ratings and matchup: https://www.probetrics.com/nba/2026-12-07
- NBA matchup model, last-10, injuries and projected score: https://hoopmetrics.app/games/miami-heat-vs-indiana-pacers-2026-12-07
- Independent NBA simulation projection: https://www.sportsbookguys.com/picks?date=2026-12-07&sport=nba
- Bookmaker quote: https://lines.bookmaker.eu/en/sports/basketball/nba/miami-heat-vs-indiana-pacers/
- Separate odds consensus and line movement: https://betwatch.io/odds/nba/miami-heat-vs-indiana-pacers-2026-12-07
- NHL goalie status: https://valuepuck.com/predictions/goalies?date=2026-12-07
- NHL odds / matchup: https://www.probetrics.com/nhl/2026-12-07
- NFL moneyline: https://statverge.com/odds/0db4646c964ecdff19957373fe707546
- Football odds and form: https://www.odds1x2.com/football/spain-la-liga/odds/sevilla-vs-malaga
- Volleyball model: https://antonisnikolitsopoulos.com/volleyball/games/2026-12-07-aras-kargo-besiktas/
- Tennis calibrated model slate: https://www.valuebetennis.com/en/pronostics/2026-12-07.htm
- KHL break context: https://en.khl.ru/news/2026/12/06/575531.html
- MLB schedule: https://www.mlbdb.com/schedule?anchor=2026-12-07
