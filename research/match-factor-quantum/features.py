"""Leakage-aware team form features for pre-match research.

Results enter the Elo state only when their capture timestamp is reached.
Historical opponent ratings therefore use only results known before that
historical match's kickoff, not late-arriving results from earlier games.
"""
from __future__ import annotations
import argparse, json, sqlite3
from datetime import datetime, timezone

K_FACTOR = 20.0
BASE_ELO = 1500.0
FINISHED = {"FINISHED", "FINAL", "OFF", "COMPLETED"}


def parse_dt(value):
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Database timestamps must include timezone")
    return dt.astimezone(timezone.utc)


def expected_score(rating, opponent):
    return 1.0 / (1.0 + 10.0 ** ((opponent - rating) / 400.0))


def apply_result(ratings, event):
    home, away = event["home_name"], event["away_name"]
    rh, ra = ratings.get(home, BASE_ELO), ratings.get(away, BASE_ELO)
    hs, aws = int(event["home_score"]), int(event["away_score"])
    actual_home = 1.0 if hs > aws else 0.5 if hs == aws else 0.0
    mov = min(1.5, 1.0 + abs(hs - aws) / 10.0)
    delta = K_FACTOR * mov * (actual_home - expected_score(rh, ra))
    ratings[home], ratings[away] = rh + delta, ra - delta


def load_events(db_path, sport):
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute(
            "SELECT * FROM events WHERE sport=? AND start_time_utc IS NOT NULL ORDER BY start_time_utc, event_id",
            (sport.upper(),))]


def build_team_features(events, target_event_id, n=10):
    if n < 1:
        raise ValueError("n must be >= 1")
    target = next((e for e in events if e["event_id"] == target_event_id), None)
    if target is None:
        raise KeyError(f"Unknown event_id: {target_event_id}")
    kickoff = parse_dt(target["start_time_utc"])
    if kickoff is None:
        raise ValueError("Target event has no kickoff time")
    home, away = target["home_name"], target["away_name"]
    if not home or not away:
        raise ValueError("Target event is missing team names")

    history = []
    for event in events:
        start = parse_dt(event.get("start_time_utc"))
        captured = parse_dt(event.get("captured_at_utc"))
        if (start is None or captured is None or start >= kickoff
                or captured < start or captured >= kickoff
                or event["event_id"] == target_event_id):
            continue
        if event.get("status", "").upper() not in FINISHED:
            continue
        if event.get("home_score") is None or event.get("away_score") is None:
            continue
        if not event.get("home_name") or not event.get("away_name"):
            continue
        history.append((start, captured, event))

    history.sort(key=lambda item: (item[0], item[2]["event_id"]))
    # The update stream is ordered by when results became knowable, not by
    # when the underlying matches began.
    updates = sorted(history, key=lambda item: (item[1], item[0], item[2]["event_id"]))
    update_index = 0
    ratings = {}
    team_games = {home: [], away: []}

    for start, _captured, event in history:
        while update_index < len(updates) and updates[update_index][1] < start:
            apply_result(ratings, updates[update_index][2])
            update_index += 1

        h, a = event["home_name"], event["away_name"]
        rh, ra = ratings.get(h, BASE_ELO), ratings.get(a, BASE_ELO)
        hs, aws = int(event["home_score"]), int(event["away_score"])
        for team, opponent, gf, ga, venue, opponent_elo in (
            (h, a, hs, aws, "home", ra),
            (a, h, aws, hs, "away", rh),
        ):
            if team in team_games:
                result = "W" if gf > ga else "D" if gf == ga else "L"
                team_games[team].append({
                    "date": start.isoformat(), "opponent": opponent,
                    "goals_for": gf, "goals_against": ga, "result": result,
                    "venue": venue, "opponent_pre_game_elo": round(opponent_elo, 2),
                    "rest_days_before_match": None,
                })

    # Apply results that arrived after their own kickoff but before the
    # target kickoff. They are valid for the target's current Elo, not for
    # opponent ratings captured at earlier historical kickoffs.
    while update_index < len(updates) and updates[update_index][1] < kickoff:
        apply_result(ratings, updates[update_index][2])
        update_index += 1

    output = {}
    for team in (home, away):
        games = team_games[team][-n:]
        for i, game in enumerate(games):
            previous = parse_dt(games[i - 1]["date"]) if i else None
            current = parse_dt(game["date"])
            game["rest_days_before_match"] = (
                round((current - previous).total_seconds() / 86400, 2)
                if previous else None
            )
        wins = sum(g["result"] == "W" for g in games)
        draws = sum(g["result"] == "D" for g in games)
        losses = sum(g["result"] == "L" for g in games)
        count = len(games)
        output[team] = {
            "sample_size": count, "wins": wins, "draws": draws, "losses": losses,
            "points_per_game": round((3 * wins + draws) / count, 3) if count else None,
            "goals_for_per_game": round(sum(g["goals_for"] for g in games) / count, 3) if count else None,
            "goals_against_per_game": round(sum(g["goals_against"] for g in games) / count, 3) if count else None,
            "mean_opponent_pre_game_elo": round(sum(g["opponent_pre_game_elo"] for g in games) / count, 2) if count else None,
            "current_elo_before_target": round(ratings.get(team, BASE_ELO), 2),
            "last_games": games,
            "data_warning": "Small or incomplete history; missing games are not imputed." if count < n else None,
        }

    return {
        "event_id": target_event_id, "sport": target["sport"],
        "target_kickoff_utc": kickoff.isoformat(), "lookback": n, "teams": output,
        "leakage_guard": (
            "Only completed events strictly earlier than the target kickoff with "
            "start_time_utc < captured_at_utc < target kickoff were used; each "
            "historical Elo snapshot includes only results captured strictly "
            "before that historical kickoff."
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="Build pre-match last-N team features")
    parser.add_argument("--db", default="data/match_factor.sqlite")
    parser.add_argument("--sport", required=True)
    parser.add_argument("--event-id", required=True)
    parser.add_argument("--last", type=int, default=10)
    args = parser.parse_args()
    events = load_events(args.db, args.sport)
    print(json.dumps(build_team_features(events, args.event_id, args.last),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
