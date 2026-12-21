# Match-Factor sport-engine register

This register separates implemented research prototypes from missing engines.
A normalized importer or shared history builder is not a sport-specific model.
No engine below is approved for live betting; all probability outputs require
walk-forward calibration against genuinely archived pre-match predictions.

| Direction | Existing research components | Missing before a defensible engine |
|---|---|---|
| Football | Low-score team history prototype and Poisson Monte Carlo (features.py, monte_carlo.py) | xG/xGA, opponent-adjusted chance creation/prevention, lineups, injuries, tactical matchup, home/away splits, league calibration and market-specific settlement |
| NHL | Low-score history and Poisson score Monte Carlo prototype | Licensed historical feed, confirmed starting goalies, shots/chances, special teams, player availability, rest/travel, overtime/shootout settlement and calibration |
| KHL | Low-score history and Poisson score Monte Carlo prototype | Rights-cleared KHL feed, confirmed goalies, special teams, roster availability, schedule/travel and league-specific calibration |
| NBA | Separate score Monte Carlo prototype (sport_models.py) | Licensed stats, pace/possessions, opponent-adjusted offense/defense, player minutes/availability, rest/travel, lineup effects and calibration |
| Tennis | Serve-point Monte Carlo prototype (sport_models.py), with game/set/tiebreak service order, return-point conversion and randomized opening server when the toss result is unknown | Rights-cleared point/match data, surface-specific serve/return, opponent quality, fatigue, injury, competition-specific tiebreak formats and format-specific calibration |
| American football (NFL/NCAA) | Event-based scoring Monte Carlo prototype (`american_football.py`): safeties, field goals, touchdowns and PAT success are modeled as separate inputs; league label is explicit | Independently calibrated NFL/NCAA event rates, opponent-adjusted drive/play efficiency, quarterback/player availability, down/red-zone/special-teams features, league-specific overtime and chronological calibration |
| Volleyball | Rally-level match Monte Carlo prototype (`volleyball.py`): separate team-1 rally-win rates while serving and receiving; best-of-three/five set scoring with a deciding set to 15 | Licensed rally/rotation data, competition-specific serve order and scoring rules, lineup/rotation availability, side-out and break-point strength, opponent quality and chronological calibration |
| MLB | Overdispersed run Monte Carlo prototype (`mlb.py`): separates expected starter-allowed and bullpen-allowed runs, models run variance with a Gamma-Poisson mixture, and simulates extra innings with top/bottom halves and a home walk-off cap | Licensed pitch/batter data, verified starting pitchers, pitcher workload, bullpen availability, batting order, park/weather context, opponent-adjusted run inputs, chronological calibration, and regulation inning-by-inning modeling for the home team's 8.5-inning exposure |

## Shared history contract

The team_history.py module provides a descriptive history layer for all eight directions:
- each side/participant gets its own last-N completed-event sample (default 20);
- histories are isolated by sport and strictly cut off before the target start;
- opponent pre-event Elo and time since prior appearance are retained;
- missing games are reported, never imputed;
- score fields remain generic and must not be interpreted across sports without
  the correct sport-specific model.

For tennis, the two participants are the players, not clubs. For team sports,
they are the competing teams. The shared Elo is only a chronological baseline;
it does not replace sport-specific ratings or player-level modeling.

## Readiness rules

1. A direction is not marked implemented because it appears in the importer.
2. A feature is not used if its source, capture time, missingness or rights are
   unknown.
3. No model is calibrated on pooled sports or on post-match information.
4. A probability engine must be compared with transparent baselines using
   chronological out-of-sample data, calibration and uncertainty intervals.
5. The final betting selector may return NO BET; it must not force a selection.
