import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException

from mfq_quantum_lab import (
    _require_nhl_rights,
    read_nhl_game,
    read_nhl_schedule,
    read_nhl_scores,
)
from sports_leader_mcp import (
    nba_official_rights_authorized,
    nhl_official_rights_authorized,
)
from sportapi_adapter import (
    SportAPIRightsError,
    fetch_game,
    fetch_games,
    sportapi_rights_authorized,
)


class TestOfficialLeagueRightsGates(unittest.TestCase):
    def test_nhl_requires_both_enable_and_rights_flags(self):
        with patch.dict(os.environ, {"MFQ_NHL_RIGHTS_CLEARED": "true"}, clear=True):
            self.assertFalse(nhl_official_rights_authorized())
            with self.assertRaises(HTTPException) as raised:
                _require_nhl_rights()
            self.assertEqual(raised.exception.status_code, 403)

        with patch.dict(os.environ, {"MFQ_ENABLE_NHL_COM_API": "true"}, clear=True):
            self.assertFalse(nhl_official_rights_authorized())
            with self.assertRaises(HTTPException):
                _require_nhl_rights()

    def test_nba_requires_both_enable_and_rights_flags(self):
        with patch.dict(os.environ, {"MFQ_NBA_RIGHTS_CLEARED": "true"}, clear=True):
            self.assertFalse(nba_official_rights_authorized())
        with patch.dict(os.environ, {"MFQ_ENABLE_NBA_COM_API": "true"}, clear=True):
            self.assertFalse(nba_official_rights_authorized())

    def test_legacy_nhl_routes_fail_before_upstream_calls(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("mfq_quantum_lab.schedule") as schedule_mock:
                with self.assertRaises(HTTPException) as raised:
                    read_nhl_schedule("20261207")
                self.assertEqual(raised.exception.status_code, 403)
                schedule_mock.assert_not_called()

            with patch("mfq_quantum_lab.scores") as scores_mock:
                with self.assertRaises(HTTPException) as raised:
                    read_nhl_scores("20261207")
                self.assertEqual(raised.exception.status_code, 403)
                scores_mock.assert_not_called()

            with patch("mfq_quantum_lab.game_data") as game_mock:
                with self.assertRaises(HTTPException) as raised:
                    read_nhl_game(2026020001, "boxscore")
                self.assertEqual(raised.exception.status_code, 403)
                game_mock.assert_not_called()

    def test_sportapi_requires_both_enable_and_rights_flags_before_any_request(self):
        with patch.dict(os.environ, {"SPORTAPI_API_KEY": "test-key"}, clear=True):
            self.assertFalse(sportapi_rights_authorized())
            with self.assertRaises(SportAPIRightsError):
                fetch_games("NHL", "2026-12-07")
            with self.assertRaises(SportAPIRightsError):
                fetch_game("NBA", 123, "game")

        with patch.dict(
            os.environ,
            {"MFQ_ENABLE_SPORTAPI": "true", "SPORTAPI_API_KEY": "test-key"},
            clear=True,
        ):
            self.assertFalse(sportapi_rights_authorized())
            with self.assertRaises(SportAPIRightsError):
                fetch_games("FOOTBALL", "2026-12-07")

        with patch.dict(
            os.environ,
            {"MFQ_SPORTAPI_RIGHTS_CLEARED": "true", "SPORTAPI_API_KEY": "test-key"},
            clear=True,
        ):
            self.assertFalse(sportapi_rights_authorized())
            with self.assertRaises(SportAPIRightsError):
                fetch_games("FOOTBALL", "2026-12-07")

    def test_nhl_access_opens_only_when_both_flags_are_true(self):
        with patch.dict(
            os.environ,
            {"MFQ_ENABLE_NHL_COM_API": "true", "MFQ_NHL_RIGHTS_CLEARED": "true"},
            clear=True,
        ):
            self.assertTrue(nhl_official_rights_authorized())
            _require_nhl_rights()


if __name__ == "__main__":
    unittest.main()
