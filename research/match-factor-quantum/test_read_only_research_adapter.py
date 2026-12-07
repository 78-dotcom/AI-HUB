import json
import os
import unittest
from unittest.mock import patch

import read_only_research_adapter as adapter


def observation(**changes):
    row = {
        "observation_id": "obs-1", "sport": "NBA", "competition": "NBA",
        "event_name": "A vs B", "subject": "A", "fact_type": "team_last20_form",
        "fact_value": {"games": []}, "confidence": "provisional",
        "source_id": "source-1", "source_url": "https://example.test/data",
        "observed_at_utc": "2026-12-06T10:00:00Z", "valid_for_utc": None,
        "notes": None, "created_at_utc": "2026-12-06T10:00:00Z",
        "canonical_event_key": "NBA:2026-12-08:A:B", "canonical_fact_key": "NBA:A:form",
    }
    row.update(changes)
    return row


def history(**changes):
    row = {
        "history_id": "hist-1", "sport": "NBA", "competition": "NBA",
        "season": "2026", "match_id": "match-1", "match_date": "2026-12-01",
        "entity_type": "team", "entity_name": "A", "opponent_name": "B",
        "opponent_strength": {}, "venue_or_surface": "home", "result": "W",
        "score": "110-100", "stats": {}, "lineup_context": {},
        "source_id": "source-1", "source_url": "https://example.test/history",
        "collected_at_utc": "2026-12-06T10:00:00Z", "quality_status": "single_source",
        "notes": None, "canonical_event_key": "NBA:2026-12-01:A:B",
        "canonical_entity_key": "NBA:TEAM:A",
    }
    row.update(changes)
    return row


class Response:
    def __init__(self, value):
        self.value = value
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return json.dumps(self.value).encode("utf-8")


class ReadOnlyResearchAdapterTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "server-only-test-key",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_observations_are_read_via_https_get_and_schema_header(self):
        seen = {}
        def fake_open(request, timeout):
            seen["method"] = request.get_method()
            seen["url"] = request.full_url
            seen["headers"] = {k.lower(): v for k, v in request.header_items()}
            return Response([observation()])
        with patch.object(adapter.urllib.request, "urlopen", fake_open):
            rows = adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z")
        self.assertEqual(len(rows), 1)
        self.assertEqual(seen["method"], "GET")
        self.assertIn("/rest/v1/research_observations?", seen["url"])
        self.assertEqual(seen["headers"]["accept-profile"], "mfq")
        self.assertIn("sport=ilike.NBA", seen["url"])
        self.assertFalse(rows[0]["prediction_eligible"])
        self.assertEqual(rows[0]["eligibility_status"], "research_only_unverified")

    def test_entity_history_requires_both_event_and_capture_cutoffs(self):
        seen = {}
        def fake_open(request, timeout):
            seen["url"] = request.full_url
            return Response([history()])
        with patch.object(adapter.urllib.request, "urlopen", fake_open):
            rows = adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z")
        self.assertEqual(len(rows), 1)
        self.assertIn("match_date=lt.2026-12-07", seen["url"])
        self.assertIn("collected_at_utc=lt.", seen["url"])
        self.assertIn("sport=ilike.NBA", seen["url"])
        self.assertFalse(rows[0]["prediction_eligible"])

    def test_lowercase_legacy_sport_rows_are_accepted(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([observation(sport="nba")]),
        ):
            rows = adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z")
        self.assertEqual(len(rows), 1)

    def test_missing_canonical_keys_are_retained_but_flagged(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([
                history(canonical_event_key=None, canonical_entity_key=None)
            ]),
        ):
            rows = adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z")
        self.assertFalse(rows[0]["canonical_identity_complete"])
        self.assertFalse(rows[0]["prediction_eligible"])

    def test_rejects_post_cutoff_observations_even_if_server_filter_is_wrong(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([
                observation(observed_at_utc="2026-12-07T00:00:00Z")
            ]),
        ):
            with self.assertRaises(adapter.ResearchDataError):
                adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z")

    def test_rejects_history_captured_after_target(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([
                history(collected_at_utc="2026-12-07T00:00:00Z")
            ]),
        ):
            with self.assertRaises(adapter.ResearchDataError):
                adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z")

    def test_rejects_history_with_post_target_match_date(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([history(match_date="2026-12-07")]),
        ):
            with self.assertRaises(adapter.ResearchDataError):
                adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z")

    def test_rejects_missing_provenance(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([observation(source_url=None)]),
        ):
            with self.assertRaises(adapter.ResearchDataError):
                adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z")

    def test_never_marks_single_source_as_prediction_eligible(self):
        with patch.object(
            adapter.urllib.request, "urlopen",
            lambda request, timeout: Response([history(quality_status="single_source")]),
        ):
            rows = adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z")
        self.assertFalse(rows[0]["prediction_eligible"])
        self.assertEqual(rows[0]["eligibility_status"], "research_only_unverified")

    def test_missing_credentials_fail_closed(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "", "SUPABASE_SERVICE_ROLE_KEY": ""}):
            with self.assertRaises(adapter.ResearchDataError):
                adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z")

    def test_bundle_is_explicitly_research_only(self):
        with patch.object(adapter, "load_research_observations", return_value=[observation()]), \
             patch.object(adapter, "load_entity_match_history", return_value=[history()]):
            bundle = adapter.load_research_evidence_bundle("NBA", "2026-12-07T00:00:00Z")
        self.assertFalse(bundle["prediction_eligible"])
        self.assertEqual(bundle["status"], "research_only")
        self.assertEqual(len(bundle["research_observations"]), 1)

    def test_invalid_cutoff_and_sport_are_rejected(self):
        with self.assertRaises(adapter.ResearchDataError):
            adapter.load_research_observations("NBA", "2026-12-07")
        with self.assertRaises(ValueError):
            adapter.load_research_observations("HOCKEY", "2026-12-07T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
