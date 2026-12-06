"""Exploratory SQLite-only last-N history; never a verified prediction input.

This utility is not connected to the production prediction gate. Use the server-side
field-lineage reader for model features; this output is explicitly ineligible.

American football is one of the eight directions, with NFL and NCAA_FOOTBALL
kept as separate competition codes and never pooled. This is a history/feature
foundation, not a probability model. It treats each participant as an entity
(teams for team sports, players for tennis) and keeps score fields generic.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timezone

SPORTS = {
    "NHL", "NBA", "KHL", "FOOTBALL", "TENNIS",
    "AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB",
}
SPORT_CODES = SPORTS | {"NFL", "NCAA_FOOTBALL"}
SPORT_DIRECTION = {"NFL": "AMERICAN_FOOTBALL", "NCAA_FOOTBALL": "AMERICAN_FOOTBALL"}
COMPLETED = {"FINISHED", "FINAL", "OFF", "COMPLETED"}
BASE_ELO = 1500.0
K_FACTOR = 20.0


def parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamps must include timezone")
    return dt.astimezone(timezone.utc)


def expected_score(rating: float, opponent: float) -> float:
    return 1.0 / (1.0 + 10.0 ** ((opponent - rating) / 400.0))


def load_events(db_path: str, sport: str) -> list[dict]:
    sport = sport.upper()
    if sport not in SPORT_CODES:
        raise ValueError(f"Unsupported Match-Factor sport code: {sport}")
    with sqlite3.connect(db_path) as con:
        con.row_factory = sqlite3.Row
        return [dict(row) for row in con.execute(
            "SELECT * FROM events WHERE sport=? AND start_time_utc IS NOT NULL "
            "ORDER BY start_time_utc, event_id", (sport,)
        )]


def build_team_history(events: list[dict], target_event_id: str, n: int = 20) -> dict:
    if n < 1:
        raise ValueError("n must be >= 1")
    target = next((e for e in events if e.get("event_id") == target_event_id), None)
    if target is None:
        raise KeyError(f"Unknown event_id: {target_event_id}")
    sport = str(target.get("sport", "")).upper()
    if sport not in SPORT_CODES:
        raise ValueError(f"Unsupported Match-Factor sport code: {sport or 'UNKNOWN'}")

    kickoff = parse_dt(target["start_time_utc"])
    home, away = target.get("home_name"), target.get("away_name")
    if not home or not away or home == away:
        raise ValueError("Target event requires two distinct participant names")

    history = []
    for event in events:
        if str(event.get("sport", "")).upper() != sport:
            continue
        dt_value = event.get("start_time_utc")
        if not dt_value or event.get("event_id") == target_event_id:
            continue
        dt = parse_dt(dt_value)
        if dt >= kickoff or str(event.get("status", "")).upper() not in COMPLETED:
            continue
        if event.get("home_score") is None or event.get("away_score") is None:
            continue
        if not event.get("home_name") or not event.get("away_name"):
            continue
        history.append((dt, event))
    history.sort(key=lambda pair: (pair[0], str(pair[1].get("event_id", ""))))

    ratings: dict[str, float] = {}
    appearances: dict[str, list[dict]] = {home: [], away: []}
    for dt, event in history:
        h, a = event["home_name"], event["away_name"]
        hs, as_ = float(event["home_score"]), float(event["away_score"])
        rh, ra = ratings.get(h, BASE_ELO), ratings.get(a, BASE_ELO)
        actual_h = 1.0 if hs > as_ else 0.5 if hs == as_ else 0.0
        delta = K_FACTOR * (actual_h - expected_score(rh, ra))
        ratings[h], ratings[a] = rh + delta, ra - delta

        for participant, opponent, score_for, score_against, venue, opponent_elo in (
            (h, a, hs, as_, "home", ra),
            (a, h, as_, hs, "away", rh),
        ):
            if participant in appearances:
                result = "W" if score_for > score_against else (
                    "D" if score_for == score_against else "L"
                )
                appearances[participant].append({
                    "event_id": event["event_id"],
                    "date_utc": dt.isoformat(),
                    "opponent": opponent,
                    "score_for": score_for,
                    "score_against": score_against,
                    "result": result,
                    "venue": venue,
                    "opponent_pre_event_elo": round(opponent_elo, 2),
                })

    participants = {}
    for participant in (home, away):
        all_games = appearances[participant]
        selected = all_games[-n:]
        for game in selected:
            position = all_games.index(game)
            previous = all_games[position - 1] if position > 0 else None
            previous_dt = parse_dt(previous["date_utc"]) if previous else None
            current_dt = parse_dt(game["date_utc"])
            game["rest_days_since_previous_appearance"] = (
                round((current_dt - previous_dt).total_seconds() / 86400, 2)
                if previous_dt else None
            )

        wins = sum(g["result"] == "W" for g in selected)
        draws = sum(g["result"] == "D" for g in selected)
        losses = sum(g["result"] == "L" for g in selected)
        count = len(selected)
        participants[participant] = {
            "sample_size": count,
            "required_sample_size": n,
            "history_complete": count >= n,
            "missing_games": max(0, n - count),
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "win_rate": round(wins / count, 4) if count else None,
            "score_for_per_event": round(sum(g["score_for"] for g in selected) / count, 3) if count else None,
            "score_against_per_event": round(sum(g["score_against"] for g in selected) / count, 3) if count else None,
            "mean_opponent_pre_event_elo": round(sum(g["opponent_pre_event_elo"] for g in selected) / count, 2) if count else None,
            "elo_before_target": round(ratings.get(participant, BASE_ELO), 2),
            "last_games": selected,
            "data_warning": (
                f"Only {count} of {n} required completed pre-event matches are available."
                if count < n else None
            ),
        }

    return {
        "event_id": target_event_id,
        "sport": sport,
        "direction": SPORT_DIRECTION.get(sport, sport),
        "target_kickoff_utc": kickoff.isoformat(),
        "lookback": n,
        "participants": participants,
        "leakage_guard": "Only completed matches strictly earlier than target kickoff were used.",
        "model_scope": "Exploratory SQLite history only; not a calibrated or verified prediction input.",
        "model_eligible": False,
        "data_provenance": "local_sqlite_unverified",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build pre-event last-N participant histories")
    parser.add_argument("--db", default="data/match_factor.sqlite")
    parser.add_argument("--sport", required=True, choices=sorted(SPORTS))
    parser.add_argument("--event-id", required=True)
    parser.add_argument("--last", type=int, default=20)
    args = parser.parse_args()
    events = load_events(args.db, args.sport)
    print(json.dumps(build_team_history(events, args.event_id, args.last),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
