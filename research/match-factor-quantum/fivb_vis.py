"""Read-only public client for the official FIVB VIS volleyball web service."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


FIVB_VIS_URL = "https://www.fivb.org/Vis2009/XmlRequest.asmx"
FIVB_VIS_SOURCE_URL = "https://www.fivb.org/VisSDK/VisWebService/Requests.html"


class FIVBVisError(RuntimeError):
    """Raised when the public FIVB VIS service cannot provide a valid response."""


def fetch_fivb_matches(date: str) -> dict[str, Any]:
    """Fetch official FIVB VIS matches scheduled on a UTC calendar date.

    VIS is an official public source, but its coverage is FIVB-organized events,
    not a complete feed for every domestic volleyball league.
    """
    if len(date) != 8 or not date.isdigit():
        raise ValueError("FIVB VIS date must be YYYYMMDD")
    if os.environ.get("MFQ_FIVB_RIGHTS_CLEARED", "").strip().lower() != "true":
        raise FIVBVisError("FIVB VIS ingestion is blocked pending written rights clearance.")

    iso_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
    fields = (
        "No NoInTournament DateLocal DateTimeLocal DateTimeUtc "
        "MatchPointsA MatchPointsB MatchResultText SetsResultsText "
        "Status StatusText TeamACalculatedName TeamBCalculatedName "
        "TeamACalculatedCode TeamBCalculatedCode NoTeamA NoTeamB NoTournament"
    )
    request_xml = (
        f'<Request Type="GetVolleyMatchList" Fields="{fields}">'
        f'<Filter FirstDate="{iso_date}" LastDate="{iso_date}" />'
        '<Relation Name="TeamA" Fields="Code Name" />'
        '<Relation Name="TeamB" Fields="Code Name" />'
        '<Relation Name="Tournament" Fields="Code Name" />'
        '</Request>'
    )
    body = urllib.parse.urlencode({"Request": request_xml}).encode("utf-8")
    request = urllib.request.Request(
        FIVB_VIS_URL,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
            "User-Agent": "MatchFactorResearch/1.0",
            "Referer": "https://www.fivb.org/",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(400).decode("utf-8", errors="replace")
        raise FIVBVisError(f"FIVB VIS HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise FIVBVisError(f"FIVB VIS network error: {exc.reason}") from exc
    except (TimeoutError, json.JSONDecodeError) as exc:
        raise FIVBVisError(f"FIVB VIS response invalid: {exc}") from exc

    rows = payload.get("data", []) if isinstance(payload, dict) else []
    if not isinstance(rows, list):
        raise FIVBVisError("FIVB VIS returned an unexpected data payload.")

    matches = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        team_a = row.get("teamA") or {}
        team_b = row.get("teamB") or {}
        tournament = row.get("tournament") or {}
        team_a_name = (
            team_a.get("name")
            or row.get("teamACalculatedName")
            or row.get("teamACalculatedCode")
            or "Team A"
        )
        team_b_name = (
            team_b.get("name")
            or row.get("teamBCalculatedName")
            or row.get("teamBCalculatedCode")
            or "Team B"
        )
        matches.append({
            "eventId": str(row.get("no") or ""),
            "name": f"{team_a_name} vs {team_b_name}",
            "date": row.get("dateTimeUtc") or row.get("dateTimeLocal") or row.get("dateLocal"),
            "teamA": {
                "id": str(row.get("noTeamA") or team_a.get("no") or ""),
                "code": team_a.get("code") or row.get("teamACalculatedCode"),
                "name": team_a_name,
            },
            "teamB": {
                "id": str(row.get("noTeamB") or team_b.get("no") or ""),
                "code": team_b.get("code") or row.get("teamBCalculatedCode"),
                "name": team_b_name,
            },
            "score": {
                "setsA": row.get("matchPointsA"),
                "setsB": row.get("matchPointsB"),
                "setsResultsText": row.get("setsResultsText") or row.get("matchResultText"),
            },
            "status": row.get("statusText") or row.get("status"),
            "status_code": row.get("status"),
            "tournament": tournament.get("name") or "",
            "tournament_code": tournament.get("code") or "",
            "source": "FIVB VIS official",
            "source_url": FIVB_VIS_SOURCE_URL,
            "prediction_eligible": False,
        })

    return {
        "date": iso_date,
        "source": "FIVB VIS official",
        "source_url": FIVB_VIS_SOURCE_URL,
        "scope": "FIVB-organized competitions; not exhaustive for domestic leagues",
        "matches": matches,
        "match_count": len(matches),
        "prediction_eligible": False,
    }
