from pathlib import Path
import os
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research" / "data-hub"))

from sportapi_adapter import (  # noqa: E402
    SportAPIError,
    SportAPIRightsError,
    sportapi_rights_authorized,
    fetch_games,
    game_route,
    games_route,
)


class SportAPIAdapterTests(unittest.TestCase):
    def test_sport_date_routes_are_explicit_and_bounded(self):
        self.assertEqual(
            games_route("NBA", "2026-12-03"),
            ("/basketball/games/date/2026-12-03", {"tz": "UTC", "league": "nba"}),
        )
        self.assertEqual(
            games_route("NHL", "2026-12-03"),
            ("/hockey/games/date/2026-12-03", {"tz": "UTC", "league": "nhl"}),
        )
        self.assertEqual(
            games_route("FOOTBALL", "2026-12-03"),
            ("/fixtures/date/2026-12-03", {}),
        )

    def test_khl_and_tennis_are_not_misrouted_to_unsupported_provider(self):
        for sport in ("KHL", "TENNIS"):
            with self.subTest(sport=sport):
                with self.assertRaises(ValueError):
                    games_route(sport, "2026-12-03")

    def test_game_routes_only_allow_documented_data_kinds(self):
        self.assertEqual(game_route("NHL", 3857, "players"), "/hockey/games/3857/players")
        self.assertEqual(game_route("NBA", 1780, "stats"), "/basketball/games/1780/stats")
        self.assertEqual(game_route("FOOTBALL", 12345, "lineups"), "/fixtures/12345/lineups")
        with self.assertRaises(ValueError):
            game_route("NBA", 1780, "plays")

    def test_invalid_date_and_game_id_are_rejected(self):
        with self.assertRaises(ValueError):
            games_route("NBA", "2026-02-30")
        with self.assertRaises(ValueError):
            game_route("NHL", 0, "game")

    def test_rights_gate_fails_before_api_key_check(self):
        with patch.dict(os.environ, {"SPORTAPI_API_KEY": "test-key"}, clear=True):
            self.assertFalse(sportapi_rights_authorized())
            with self.assertRaisesRegex(SportAPIRightsError, "rights"):
                fetch_games("NHL", "2026-12-03")

    def test_missing_api_key_fails_before_network_request_after_rights_approval(self):
        with patch.dict(
            os.environ,
            {"MFQ_ENABLE_SPORTAPI": "true", "MFQ_SPORTAPI_RIGHTS_CLEARED": "true"},
            clear=True,
        ):
            with self.assertRaisesRegex(SportAPIError, "not configured"):
                fetch_games("NHL", "2026-12-03")


if __name__ == "__main__":
    unittest.main()
