"""Read-only client for the public KHL Webcaster mobile JSON API.

The feed is used for internal research only. Provider terms restrict redistribution
of its raw data without owner approval.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo


KHL_WEBCASTER_BASE = "https://khl.api.webcaster.pro/api/khl_mobile"
KHL_SOURCE_URL = "https://khl.api.webcaster.pro/api/khl_mobile/events_v2.json"
MOSCOW = ZoneInfo("Europe/Moscow")


class KHLWebcasterError(RuntimeError):
    """Raised when the public KHL Webcaster feed is unavailable or malformed."""


def _get_json(url: str, timeout: int = 30) -> Any:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "MatchFactorResearch/1.0",
            "Referer": "https://www.khl.ru/",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(400).decode("utf-8", errors="replace")
        raise KHLWebcasterError(f"KHL Webcaster HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise KHLWebcasterError(f"KHL Webcaster network error: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise KHLWebcasterError(f"KHL Webcaster response invalid: {exc}") from exc


def _rows(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if isinstance(payload, dict):
        for key in ("data", "events", "items", "results"):
            value = payload.get(key)
            if isinstance(value, list):
                return [row for row in value if isinstance(row, dict)]
            if isinstance(value, dict):
                for nested_key in ("events", "items", "results"):
                    nested = value.get(nested_key)
                    if isinstance(nested, list):
                        return [row for row in nested if isinstance(row, dict)]
    return []


def _moscow_date_for_event(row: dict[str, Any]) -> str:
    event_start = row.get("event_start_at") or row.get("start_at")
    if event_start is not None:
        try:
            return datetime.fromtimestamp(float(event_start) / 1000, timezone.utc).astimezone(MOSCOW).strftime("%Y%m%d")
        except (TypeError, ValueError, OSError):
            pass
    start_day = row.get("start_at_day")
    if start_day is not None:
        try:
            return datetime.fromtimestamp(float(start_day), timezone.utc).astimezone(MOSCOW).strftime("%Y%m%d")
        except (TypeError, ValueError, OSError):
            pass
    return ""


def _event_datetime_iso(row: dict[str, Any]) -> str | None:
    value = row.get("event_start_at") or row.get("start_at")
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(float(value) / 1000, timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return None


def fetch_khl_matches(date: str) -> dict[str, Any]:
    """Fetch KHL regular-season events on the requested Moscow calendar date."""
    if len(date) != 8 or not date.isdigit():
        raise ValueError("KHL Webcaster date must be YYYYMMDD")
    if os.environ.get("MFQ_KHL_RIGHTS_CLEARED", "").strip().lower() != "true":
        raise KHLWebcasterError("KHL Webcaster ingestion is blocked pending written rights clearance.")

    year = int(date[:4])
    month = int(date[4:6])
    season_end_year = year + (1 if month >= 7 else 0)
    iso_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
    start = datetime(int(date[:4]), month, int(date[6:8]), 0, 0, tzinfo=MOSCOW)
    end = datetime.fromtimestamp(start.timestamp() + 86400, timezone.utc).astimezone(MOSCOW)
    start_epoch = int(start.timestamp())
    end_epoch = int(end.timestamp())

    stages_url = f"{KHL_WEBCASTER_BASE}/data.json?locale=en"
    stages_payload = _get_json(stages_url)
    stages = _rows(stages_payload)
    stage = next(
        (
            row for row in stages
            if int(row.get("season") or 0) == season_end_year
            and str(row.get("type") or "").lower() == "regular"
        ),
        None,
    )
    if not stage:
        raise KHLWebcasterError(f"KHL regular-season stage not found for season {season_end_year}.")

    params = {
        "season": str(season_end_year),
        "stage": "regular",
        "page": "1",
        "locale": "en",
        "q[start_at_gt_time_from_unixtime]": str(start_epoch - 1),
        "q[start_at_lt_time_from_unixtime]": str(end_epoch + 1),
    }
    events_url = f"{KHL_WEBCASTER_BASE}/events_v2.json?{urllib.parse.urlencode(params)}"
    events_payload = _get_json(events_url)
    events = _rows(events_payload)

    matches = []
    for row in events:
        if _moscow_date_for_event(row) != date:
            continue
        matches.append({
            "eventId": str(row.get("id") or ""),
            "khlGameId": str(row.get("khl_id") or row.get("match_id") or ""),
            "name": row.get("name") or f"{row.get('team_a_name', 'Team A')} vs {row.get('team_b_name', 'Team B')}",
            "date": _event_datetime_iso(row),
            "start_at_ms": row.get("start_at"),
            "event_start_at_ms": row.get("event_start_at"),
            "teamA": {
                "id": str(row.get("team_a_id") or ""),
                "khl_id": str(row.get("team_a_khl_id") or ""),
                "name": row.get("team_a_name"),
                "location": row.get("team_a_location"),
            },
            "teamB": {
                "id": str(row.get("team_b_id") or ""),
                "khl_id": str(row.get("team_b_khl_id") or ""),
                "name": row.get("team_b_name"),
                "location": row.get("team_b_location"),
            },
            "score": row.get("score"),
            "status": row.get("game_state_key") or row.get("event_or_quote_type_name"),
            "stage": row.get("stage_name"),
            "source": "KHL Webcaster official",
            "source_url": KHL_SOURCE_URL,
            "prediction_eligible": False,
        })

    return {
        "date": iso_date,
        "season": season_end_year,
        "stage_id": stage.get("stage_id"),
        "tournament_id": stage.get("tournament_id"),
        "source": "KHL Webcaster official",
        "source_url": KHL_SOURCE_URL,
        "scope": "KHL regular-season Webcaster schedule; internal research only, no raw-data redistribution",
        "matches": matches,
        "match_count": len(matches),
        "prediction_eligible": False,
    }
