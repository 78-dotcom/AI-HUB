"""Leakage-aware team form features for pre-match research.

Features are computed only from completed games whose start time is before
the target kickoff. Elo ratings are reconstructed chronologically and the
opponent rating is captured before each historical game.
"""
from __future__ import annotations
import argparse, json, sqlite3
from datetime import datetime, timezone
from pathlib import Path

K_FACTOR = 20.0
BASE_ELO = 1500.0

def parse_dt(value):
    if not value: return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None: raise ValueError("Database timestamps must include timezone")
    return dt.astimezone(timezone.utc)

def expected_score(rating, opponent):
    return 1.0 / (1.0 + 10.0 ** ((opponent - rating) / 400.0))

def load_events(db_path, sport):
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT * FROM events WHERE sport=? AND start_time_utc IS NOT NULL ORDER BY start_time_utc, event_id",
            (sport.upper(),))]

def build_team_features(events, target_event_id, n=10):
    if n < 1: raise ValueError("n must be >= 1")
    target = next((e for e in events if e["event_id"] == target_event_id), None)
    if target is None: raise KeyError(f"Unknown event_id: {target_event_id}")
    kickoff = parse_dt(target["start_time_utc"])
    if kickoff is None: raise ValueError("Target event has no kickoff time")
    home, away = target["home_name"], target["away_name"]
    if not home or not away: raise ValueError("Target event is missing team names")
    history = []
    for e in events:
        dt = parse_dt(e.get("start_time_utc"))
        captured = parse_dt(e.get("captured_at_utc"))
        # A final score is usable only if the result was actually captured
        # after that event began and strictly before the target kickoff.
        # This prevents retrospective imports from leaking future knowledge.
        if (dt is None or captured is None or dt >= kickoff
                or captured < dt or captured >= kickoff
                or e["event_id"] == target_event_id):
            continue
        if e.get("status", "").upper() not in {"FINISHED", "FINAL", "OFF", "COMPLETED"}: continue
        if e.get("home_score") is None or e.get("away_score") is None: continue
        history.append((dt, e))
    history.sort(key=lambda x: (x[0], x[1]["event_id"]))
    ratings = {}
    team_games = {home: [], away: []}
    for dt, e in history:
        h, a = e["home_name"], e["away_name"]
        if not h or not a: continue
        rh, ra = ratings.get(h, BASE_ELO), ratings.get(a, BASE_ELO)
        hs, as_ = int(e["home_score"]), int(e["away_score"])
        actual_h = 1.0 if hs > as_ else 0.5 if hs == as_ else 0.0
        margin = abs(hs - as_)
        # Mild margin adjustment; avoid letting blowouts dominate ratings.
        mov = min(1.5, 1.0 + margin / 10.0)
        delta = K_FACTOR * mov * (actual_h - expected_score(rh, ra))
        ratings[h], ratings[a] = rh + delta, ra - delta
        for team, opponent, gf, ga, venue, opp_elo in (
            (h, a, hs, as_, "home", ra), (a, h, as_, hs, "away", rh)):
            if team in team_games:
                result = "W" if gf > ga else "D" if gf == ga else "L"
                team_games[team].append({"date": dt.isoformat(), "opponent": opponent,
                    "goals_for": gf, "goals_against": ga, "result": result,
                    "venue": venue, "opponent_pre_game_elo": round(opp_elo, 2),
                    "rest_days_before_match": None})
    output = {}
    for team in (home, away):
        games = team_games[team][-n:]
        for i, g in enumerate(games):
            prev = parse_dt(g["date"])
            prior = parse_dt(games[i-1]["date"]) if i else None
            g["rest_days_before_match"] = round((prev-prior).total_seconds()/86400, 2) if prior else None
        wins = sum(g["result"] == "W" for g in games)
        draws = sum(g["result"] == "D" for g in games)
        losses = sum(g["result"] == "L" for g in games)
        count = len(games)
        output[team] = {
            "sample_size": count, "wins": wins, "draws": draws, "losses": losses,
            "points_per_game": round((3*wins + draws)/count, 3) if count else None,
            "goals_for_per_game": round(sum(g["goals_for"] for g in games)/count, 3) if count else None,
            "goals_against_per_game": round(sum(g["goals_against"] for g in games)/count, 3) if count else None,
            "mean_opponent_pre_game_elo": round(sum(g["opponent_pre_game_elo"] for g in games)/count, 2) if count else None,
            "current_elo_before_target": round(ratings.get(team, BASE_ELO), 2),
            "last_games": games,
            "data_warning": "Small or incomplete history; missing games are not imputed." if count < n else None,
        }
    return {"event_id": target_event_id, "sport": target["sport"],
            "target_kickoff_utc": kickoff.isoformat(), "lookback": n, "teams": output,
            "leakage_guard": "Only completed events with start_time_utc < captured_at_utc < target kickoff were used; missing or late captures were excluded."}

def main():
    p=argparse.ArgumentParser(description="Build pre-match last-N team features")
    p.add_argument("--db", default="data/match_factor.sqlite"); p.add_argument("--sport", required=True)
    p.add_argument("--event-id", required=True); p.add_argument("--last", type=int, default=10)
    a=p.parse_args(); events=load_events(a.db,a.sport)
    print(json.dumps(build_team_features(events,a.event_id,a.last),ensure_ascii=False,indent=2))
if __name__=="__main__": main()
