import json
import os
import io
import unittest
import urllib.error
from unittest.mock import patch

import sports_leader_mcp as client


class FakeHeaders:
    def __init__(self, content_type="application/json"):
        self.content_type = content_type

    def get(self, name, default=None):
        return self.content_type if name.lower() == "content-type" else default


class FakeResponse:
    def __init__(self, payload, content_type="application/json"):
        self.payload = payload
        self.headers = FakeHeaders(content_type)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class SportsLeaderMCPTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "SPORTS_LEADER_MCP_URL": "https://match-factor-sports-data.onrender.com/mcp",
            "MFQ_ENABLE_SPORTSLEADER_ESPN": "true",
            "MFQ_ESPN_RIGHTS_CLEARED": "true",
            "MFQ_NHL_RIGHTS_CLEARED": "true",
            "MFQ_NBA_RIGHTS_CLEARED": "true",
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.fivb = patch.object(
            client,
            "fetch_fivb_matches",
            return_value={
                "matches": [],
                "source": "FIVB VIS official",
                "source_url": "https://www.fivb.org/VisSDK/VisWebService/Requests.html",
                "scope": "FIVB-organized competitions",
            },
        )
        self.fivb.start()
        self.addCleanup(self.fivb.stop)

    def test_espn_provider_flag_cannot_bypass_rights_clearance(self):
        with patch.dict(os.environ, {
            "MFQ_ENABLE_SPORTSLEADER_ESPN": "true",
            "MFQ_ESPN_RIGHTS_CLEARED": "false",
        }, clear=True):
            with patch.object(client, "list_sports_and_leagues") as catalog:
                result = client.get_eight_direction_slates("20261207", include_identity_checks=False)
        catalog.assert_not_called()
        directions = result["sports_directions"]
        self.assertEqual(len(directions), 8)
        self.assertTrue(all(
            section["status"] == "blocked_pending_rights_review"
            for section in directions.values()
        ))

    def test_espn_origin_live_collection_is_blocked_by_default(self):
        with patch.dict(os.environ, {"MFQ_ENABLE_SPORTSLEADER_ESPN": ""}), patch.object(
            client, "list_sports_and_leagues"
        ) as catalog:
            result = client.get_eight_direction_slates("20261207")

        catalog.assert_not_called()
        directions = result["sports_directions"]
        self.assertEqual(len(directions), 8)
        self.assertTrue(all(
            section["status"] == "blocked_pending_rights_review"
            for section in directions.values()
        ))
        self.assertFalse(result["prediction_eligible"])

    def test_direct_mcp_call_is_blocked_without_both_rights_flags(self):
        with patch.dict(os.environ, {
            "MFQ_ENABLE_SPORTSLEADER_ESPN": "true",
            "MFQ_ESPN_RIGHTS_CLEARED": "false",
        }, clear=True):
            with patch.object(client.urllib.request, "urlopen") as opener:
                with self.assertRaises(client.SportsLeaderMCPError):
                    client.list_tools()
        opener.assert_not_called()

    def test_decodes_json_rpc_response(self):
        payload = {"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "get_slate"}]}}
        decoded = client._decode_response(json.dumps(payload).encode(), "application/json")
        self.assertEqual(decoded["result"]["tools"][0]["name"], "get_slate")

    def test_decodes_sse_json_rpc_response(self):
        payload = {"jsonrpc": "2.0", "id": 1, "result": {"tools": []}}
        raw = f"event: message\ndata: {json.dumps(payload)}\n\n".encode()
        decoded = client._decode_response(raw, "text/event-stream")
        self.assertEqual(decoded["result"]["tools"], [])

    def test_list_tools_uses_modern_stateless_protocol(self):
        seen = {}

        def fake_open(request, timeout):
            seen["url"] = request.full_url
            seen["headers"] = {k.lower(): v for k, v in request.header_items()}
            seen["body"] = json.loads(request.data.decode())
            return FakeResponse(json.dumps({
                "jsonrpc": "2.0", "id": 1,
                "result": {"tools": [{"name": "get_slate"}, {"name": "get_game_odds"}]},
            }).encode())

        with patch.object(client.urllib.request, "urlopen", fake_open):
            tools = client.list_tools()

        self.assertEqual(len(tools), 2)
        self.assertEqual(seen["body"]["method"], "tools/list")
        self.assertEqual(seen["body"]["params"]["_meta"]["io.modelcontextprotocol/protocolVersion"], "2026-07-28")
        self.assertEqual(seen["headers"]["mcp-method"], "tools/list")
        self.assertEqual(seen["headers"]["mcp-protocol-version"], "2026-07-28")
        self.assertIn("application/json", seen["headers"]["accept"])

    def test_tool_call_sends_mcp_name_header_and_request_metadata(self):
        seen = {}

        def fake_open(request, timeout):
            seen["headers"] = {k.lower(): v for k, v in request.header_items()}
            seen["body"] = json.loads(request.data.decode())
            return FakeResponse(json.dumps({
                "jsonrpc": "2.0", "id": 1,
                "result": {"content": [{"type": "text", "text": json.dumps({"events": []})}]},
            }).encode())

        with patch.object(client.urllib.request, "urlopen", fake_open):
            client.call_tool("get_slate", {"sport": "basketball", "league": "nba", "date": "20261207"})

        self.assertEqual(seen["headers"]["mcp-method"], "tools/call")
        self.assertEqual(seen["headers"]["mcp-name"], "get_slate")
        self.assertEqual(
            seen["body"]["params"]["_meta"]["io.modelcontextprotocol/clientInfo"]["name"],
            "match-factor-mfq",
        )

    def test_retries_rate_limit_using_retry_after(self):
        error = urllib.error.HTTPError(
            "https://match-factor-sports-data.onrender.com/mcp",
            429,
            "Too Many Requests",
            {"Retry-After": "0"},
            io.BytesIO(b'{"error":"Rate limit exceeded","retryAfter":0}'),
        )
        success = FakeResponse(json.dumps({
            "jsonrpc": "2.0", "id": 1,
            "result": {"tools": [{"name": "get_slate"}]},
        }).encode())
        with patch.object(
            client.urllib.request, "urlopen", side_effect=[error, success]
        ), patch.object(client.time, "sleep") as sleep:
            tools = client.list_tools()
        self.assertEqual(tools[0]["name"], "get_slate")
        sleep.assert_called_once_with(2)

    def test_call_tool_parses_json_text_content(self):
        result = {
            "jsonrpc": "2.0", "id": 1,
            "result": {"content": [{"type": "text", "text": "{\"events\":[]}"}]},
        }
        with patch.object(
            client.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(json.dumps(result).encode()),
        ):
            data = client.call_tool("get_slate", {"sport": "basketball", "league": "nba", "date": "20261207"})
        self.assertEqual(data, {"events": []})

    def test_call_tool_returns_structured_content(self):
        result = {
            "jsonrpc": "2.0", "id": 1,
            "result": {"structuredContent": {"scoreboard": {"events": []}}},
        }
        with patch.object(
            client.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(json.dumps(result).encode()),
        ):
            data = client.call_tool("get_slate", {})
        self.assertEqual(data["scoreboard"]["events"], [])

    def test_tool_error_fails_closed(self):
        result = {
            "jsonrpc": "2.0", "id": 1,
            "result": {"isError": True, "content": [{"type": "text", "text": "provider failed"}]},
        }
        with patch.object(
            client.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(json.dumps(result).encode()),
        ):
            with self.assertRaises(client.SportsLeaderMCPError):
                client.call_tool("get_slate", {})

    def test_get_slate_validates_date(self):
        with self.assertRaises(ValueError):
            client.get_slate("basketball", "nba", "2026-12-07")

    def test_eight_direction_slate_enriches_nhl_preview_and_last_twenty(self):
        game = {
            "eventId": "nhl-event-1",
            "home": {"id": "2", "abbrev": "NYI"},
            "away": {"id": "7", "abbrev": "COL"},
        }
        catalog = {"leagues": [{"sport": "hockey", "league": "nhl"}]}
        with patch.object(client, "list_sports_and_leagues", return_value=catalog), patch.object(
            client, "get_slate", return_value={"gameCount": 1, "games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={"probables": {"home": {"player": "Sample Goalie"}, "away": {"player": "Other Goalie"}}}
        ), patch.object(
            client, "get_team_game_stats", side_effect=lambda league, team, limit: {"team": team, "games": [{"date": f"2026-11-{day:02d}", "status": "Final", "score": "1-0"} for day in range(1, 21)]}
        ), patch.object(
            client, "get_official_nhl_roster", return_value={"samplegoalie"}
        ), patch.object(client.time, "sleep"):
            result = client.get_eight_direction_slates("20261207")

        nhl = result["sports_directions"]["NHL"]["leagues"][0]["data"]["games"][0]
        self.assertIn("mfq_provider_preview", nhl)
        self.assertEqual(len(nhl["home"]["mfq_last20_team_games"]["games"]), 20)
        self.assertEqual(len(nhl["away"]["mfq_last20_team_games"]["games"]), 20)
        self.assertEqual(nhl["home"]["mfq_last20_history_status"], "complete_20")
        self.assertEqual(nhl["away"]["mfq_last20_history_status"], "complete_20")
        self.assertEqual(result["enrichment"]["previews_ok"], 1)
        self.assertEqual(result["enrichment"]["team_histories_ok"], 2)
        self.assertEqual(result["enrichment"]["rosters_ok"], 0)
        self.assertEqual(result["enrichment"]["nhl_official_rosters_ok"], 2)
        self.assertEqual(result["enrichment"]["identity_flags"], 3)
        self.assertEqual(nhl["home"]["mfq_identity_validation"]["starting_goalie"]["status"], "probable_only_not_confirmed")
        self.assertEqual(nhl["away"]["mfq_identity_validation"]["starting_goalie"]["status"], "not_found_on_official_roster")
        self.assertIn("GOALIE_NOT_ON_OFFICIAL_NHL_ROSTER", nhl["mfq_data_qc_flags"])
        self.assertIn("NHL_STARTER_NOT_CONFIRMED", nhl["mfq_data_qc_flags"])

    def test_nhl_official_roster_call_is_blocked_without_rights_clearance(self):
        game = {"eventId": "nhl-event-2", "home": {"id": "2", "abbrev": "NYI"}, "away": {"id": "7", "abbrev": "COL"}}
        catalog = {"leagues": [{"sport": "hockey", "league": "nhl"}]}
        with patch.dict(os.environ, {"MFQ_NHL_RIGHTS_CLEARED": "false"}), patch.object(
            client, "list_sports_and_leagues", return_value=catalog
        ), patch.object(
            client, "get_slate", return_value={"gameCount": 1, "games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={}
        ), patch.object(
            client, "get_team_game_stats", return_value={"games": []}
        ), patch.object(
            client, "get_official_nhl_roster"
        ) as roster_call, patch.object(client.time, "sleep"):
            result = client.get_eight_direction_slates("20261207")
        roster_call.assert_not_called()
        nhl_game = result["sports_directions"]["NHL"]["leagues"][0]["data"]["games"][0]
        self.assertEqual(nhl_game["mfq_nhl_official_roster_validation"]["status"], "blocked_pending_rights_review")

    def test_nba_official_scoreboard_call_is_blocked_without_rights_clearance(self):
        game = {"eventId": "nba-event-2", "home": {"id": "home-id", "abbrev": "NO"}, "away": {"id": "away-id", "abbrev": "GS"}}
        catalog = {"leagues": [{"sport": "basketball", "league": "nba"}]}
        with patch.dict(os.environ, {"MFQ_NBA_RIGHTS_CLEARED": "false"}), patch.object(
            client, "list_sports_and_leagues", return_value=catalog
        ), patch.object(
            client, "get_slate", return_value={"gameCount": 1, "games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={}
        ), patch.object(
            client, "get_team_game_stats", return_value={"games": []}
        ), patch.object(
            client, "get_nba_official_scoreboard"
        ) as scoreboard_call, patch.object(client.time, "sleep"):
            result = client.get_eight_direction_slates("20261207", include_identity_checks=False)
        scoreboard_call.assert_not_called()
        nba_game = result["sports_directions"]["NBA"]["leagues"][0]["data"]["games"][0]
        self.assertEqual(nba_game["mfq_nba_official_scoreboard_validation"]["status"], "blocked_pending_rights_review")

    def test_soccer_last20_schedule_rows_receive_historical_game_summaries(self):
        historical = {
            "id": "historic-1",
            "date": "2026-12-01T19:00Z",
            "status": {"state": "post", "detail": "FT"},
            "name": "HOME @ AWAY",
            "competitors": [],
        }
        game = {
            "eventId": "soccer-event-1",
            "home": {"id": "99", "abbrev": "HOME", "name": "Home FC"},
            "away": {"id": "243", "abbrev": "AWAY", "name": "Away FC"},
        }
        catalog = {"leagues": [{"sport": "soccer", "league": "esp.1"}]}
        with patch.object(client, "list_sports_and_leagues", return_value=catalog), patch.object(
            client, "get_slate", return_value={"gameCount": 1, "games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={"injuries": {}}
        ), patch.object(
            client, "get_team_schedule", return_value={"events": [historical]}
        ), patch.object(
            client, "get_game_summary", return_value={"score": "2-1", "stats": {"shots": 12}}
        ) as summary_call, patch.object(
            client, "get_teams", return_value={"teams": [{"id": "99", "name": "Home FC"}, {"id": "243", "name": "Away FC"}]}
        ), patch.object(client.time, "sleep"):
            result = client.get_eight_direction_slates("20261207")

        football_game = result["sports_directions"]["FOOTBALL"]["leagues"][0]["data"]["games"][0]
        self.assertEqual(
            football_game["home"]["mfq_last20_team_games"][0]["mfq_game_summary"]["score"],
            "2-1",
        )
        self.assertEqual(
            football_game["away"]["mfq_last20_team_games"][0]["mfq_game_summary"]["score"],
            "2-1",
        )
        self.assertEqual(football_game["home"]["mfq_last20_history_status"], "insufficient_history")
        self.assertEqual(result["enrichment"]["soccer_game_summaries_requested"], 1)
        self.assertEqual(result["enrichment"]["soccer_game_summaries_ok"], 1)
        summary_call.assert_called_once()

    def test_tennis_last_twenty_matches_are_attached_per_player(self):
        games = [
            {"date": f"2026-11-{day:02d}", "status": "Final", "score": "2-0"}
            for day in range(1, 21)
        ]
        game = {
            "eventId": "atp-event-1",
            "competitors": [
                {"id": "player-1", "name": "Player One"},
                {"id": "player-2", "name": "Player Two"},
            ],
        }
        catalog = {"leagues": [{"sport": "tennis", "league": "atp"}]}
        with patch.object(client, "list_sports_and_leagues", return_value=catalog), patch.object(
            client, "get_slate", return_value={"games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={}
        ), patch.object(
            client, "get_athlete_gamelog", return_value={"events": games}
        ):
            result = client.get_eight_direction_slates("20261207")

        match = result["sports_directions"]["TENNIS"]["leagues"][0]["data"]["games"][0]
        self.assertEqual(len(match["competitors"][0]["mfq_last20_player_games"]), 20)
        self.assertEqual(len(match["competitors"][1]["mfq_last20_player_games"]), 20)
        self.assertEqual(match["competitors"][0]["mfq_last20_history_status"], "complete_20")
        self.assertEqual(match["competitors"][1]["mfq_last20_history_status"], "complete_20")

    def test_nba_slate_matches_official_nba_com_scoreboard_aliases(self):
        game = {
            "eventId": "nba-event-1",
            "home": {"id": "home-id", "abbrev": "NO"},
            "away": {"id": "away-id", "abbrev": "GS"},
        }
        catalog = {"leagues": [{"sport": "basketball", "league": "nba"}]}
        roster = {"athletes": [{"name": f"Player {i}"} for i in range(6)]}
        official = [{
            "gameId": "0022600001",
            "gameTimeUTC": "2026-12-08T01:00:00Z",
            "homeTeam": {"teamTricode": "NOP"},
            "awayTeam": {"teamTricode": "GSW"},
        }]
        with patch.object(client, "list_sports_and_leagues", return_value=catalog), patch.object(
            client, "get_slate", return_value={"gameCount": 1, "games": [game]}
        ), patch.object(
            client, "get_game_preview", return_value={"injuries": {}}
        ), patch.object(
            client, "get_team_game_stats", side_effect=lambda league, team, limit: {"team": team, "games": [{"date": f"2026-11-{day:02d}", "status": "Final", "score": "1-0"} for day in range(1, 21)]}
        ), patch.object(
            client, "get_team_roster", return_value=roster
        ), patch.object(
            client, "get_nba_official_scoreboard", return_value={"source": "NBA.com stats.nba.com", "games": official}
        ), patch.object(client.time, "sleep"):
            result = client.get_eight_direction_slates("20261207")

        nba_game = result["sports_directions"]["NBA"]["leagues"][0]["data"]["games"][0]
        self.assertEqual(nba_game["mfq_nba_official_scoreboard_validation"]["status"], "match")
        self.assertEqual(result["enrichment"]["nba_official_scoreboard_status"], "ok")

    def test_official_nhl_roster_parses_first_and_last_names(self):
        payload = {
            "forwards": [],
            "defensemen": [],
            "goalies": [{
                "firstName": {"default": "Ilya"},
                "lastName": {"default": "Sorokin"},
            }],
        }
        with patch.object(
            client.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(json.dumps(payload).encode()),
        ):
            names = client.get_official_nhl_roster("NYI")
        self.assertIn("ilyasorokin", names)

    def test_last20_rows_keep_only_completed_games_before_cutoff(self):
        rows = [
            {"date": "2026-12-05T00:00:00Z", "status": {"type": {"state": "post", "completed": True}}, "score": "3-1"},
            {"date": "2026-12-06T00:00:00Z", "status": {"type": {"state": "in", "completed": False}}},
            {"date": "2026-12-08T00:00:00Z", "status": {"type": {"state": "post", "completed": True}}, "score": "2-0"},
            {"date": "2026-12-03T00:00:00Z", "status": "Final", "score": "1-0"},
        ]
        recent = client._last20_completed_rows({"events": rows}, "20261207")
        self.assertEqual([row["date"][:10] for row in recent], ["2026-12-05", "2026-12-03"])

    def test_rows_with_score_but_no_explicit_final_status_are_not_completed(self):
        rows = [
            {"date": "2026-12-05", "score": "2-1"},
            {"date": "2026-12-04", "status": "Scheduled", "score": "1-0"},
            {"date": "2026-12-03", "status": "Final", "score": "3-0"},
        ]
        recent = client._last20_completed_rows({"events": rows}, "20261207")
        self.assertEqual([row["date"] for row in recent], ["2026-12-03"])

    def test_last20_rows_caps_at_twenty_and_team_stats_requests_twenty(self):
        rows = [
            {"date": f"2026-12-{day:02d}T00:00:00Z", "status": "Final", "score": "1-0"}
            for day in range(1, 21)
        ]
        recent = client._last20_completed_rows({"events": rows}, "20261221")
        self.assertEqual(len(recent), 20)
        self.assertEqual(recent[0]["date"][:10], "2026-12-20")
        self.assertEqual(recent[-1]["date"][:10], "2026-12-01")

    def test_team_game_stats_requests_twenty_rows(self):
        with patch.object(client, "call_tool", return_value={"games": []}) as call:
            client.get_team_game_stats("nhl", "NYI", 20)
        self.assertEqual(call.call_args.args[1]["limit"], 20)

    def test_event_count_reads_provider_game_count(self):
        self.assertEqual(client._event_count({"gameCount": 0}), 0)
        self.assertEqual(client._event_count({"gameCount": 4}), 4)

    def test_eight_direction_plan_covers_all_directions_and_flags_provider_gaps(self):
        catalog = {
            "leagues": [
                {"sport": "hockey", "league": "nhl"},
                {"sport": "basketball", "league": "nba"},
                {"sport": "football", "league": "nfl"},
                {"sport": "football", "league": "college-football"},
                {"sport": "baseball", "league": "mlb"},
                {"sport": "soccer", "league": "eng.1"},
                {"sport": "soccer", "league": "esp.1"},
                {"sport": "soccer", "league": "ger.1"},
                {"sport": "soccer", "league": "ita.1"},
                {"sport": "soccer", "league": "fra.1"},
                {"sport": "soccer", "league": "uefa.champions"},
                {"sport": "tennis", "league": "atp"},
                {"sport": "tennis", "league": "wta"},
            ]
        }
        with patch.object(client, "list_sports_and_leagues", return_value=catalog), patch.object(
            client, "get_slate", return_value={"events": []}
        ):
            result = client.get_eight_direction_slates("20261207")

        directions = result["sports_directions"]
        self.assertEqual(len(directions), 8)
        self.assertEqual(directions["KHL"]["status"], "blocked_pending_rights_review")
        self.assertEqual(directions["VOLLEYBALL"]["status"], "blocked_pending_rights_review")
        self.assertEqual(directions["KHL"]["last20_history_status"], "not_implemented")
        self.assertEqual(directions["VOLLEYBALL"]["last20_history_status"], "not_implemented")
        self.assertEqual(len(directions["FOOTBALL"]["leagues"]), 6)
        self.assertEqual(len(directions["AMERICAN_FOOTBALL"]["leagues"]), 2)
        self.assertFalse(result["prediction_eligible"])

    def test_endpoint_requires_https_mcp_path(self):
        with patch.dict(os.environ, {"SPORTS_LEADER_MCP_URL": "http://example.com"}):
            with self.assertRaises(client.SportsLeaderMCPError):
                client.list_tools()


if __name__ == "__main__":
    unittest.main()
