import json
import os
import unittest
from unittest.mock import patch

import read_only_research_adapter as adapter
import read_only_research_rpc as rpc


def sample_bundle(sport="NBA", cutoff="2026-12-07T00:00:00+00:00"):
    return {
        "sport_filter": sport,
        "cutoff_utc": cutoff,
        "limit": 1,
        "offset": 0,
        "prediction_eligible": False,
        "research_observations": {
            "total": 1,
            "rows": [{
                "observation_id": "obs-1", "sport": sport.lower(),
                "fact_type": "team_form", "fact_value": {"wins": 7},
                "source_id": "src-1", "source_url": "https://source.example/data",
                "source_enabled": True, "source_rights_cleared": True,
                "rights_reviewed_at_utc": "2026-12-01T00:00:00Z",
                "rights_notes": "Test fixture: rights reviewed",
                "base_url": "https://source.example", "owner_key": "owner-source-1",
                "upstream_owner_id": "owner-id-1", "verification_basis": "Test registry",
                "observed_at_utc": "2026-12-06T10:00:00+00:00",
                "canonical_event_key": None, "canonical_fact_key": None,
                "prediction_eligible": False,
            }],
        },
        "entity_match_history": {
            "total": 1,
            "rows": [{
                "history_id": "hist-1", "sport": sport,
                "entity_name": "Team A", "match_date": "2026-12-05",
                "source_id": "src-2", "source_url": "https://source.example/history",
                "source_enabled": True, "source_rights_cleared": True,
                "rights_reviewed_at_utc": "2026-12-01T00:00:00Z",
                "rights_notes": "Test fixture: rights reviewed",
                "base_url": "https://source.example", "owner_key": "owner-source-2",
                "upstream_owner_id": "owner-id-2", "verification_basis": "Test registry",
                "collected_at_utc": "2026-12-06T11:00:00+00:00",
                "canonical_event_key": None, "canonical_entity_key": None,
                "prediction_eligible": False,
            }],
        },
        "verified_score_history": {"total": 0, "rows": []},
        "verified_entity_match_history": {"total": 0, "rows": []},
    }


class FakeResponse:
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
            "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_test",
            "MFQ_ARCHIVE_KEY": "private-test-archive-secret",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_rpc_uses_post_public_schema_and_private_archive_header(self):
        seen = {}

        def fake_open(request, timeout):
            seen["method"] = request.get_method()
            seen["url"] = request.full_url
            seen["headers"] = {k.lower(): v for k, v in request.header_items()}
            seen["body"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse(sample_bundle())

        with patch.object(rpc.urllib.request, "urlopen", fake_open):
            bundle = adapter.load_research_evidence_bundle(
                "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
            )

        self.assertEqual(seen["method"], "POST")
        self.assertTrue(seen["url"].endswith("/rest/v1/rpc/mfq_read_research_bundle"))
        self.assertEqual(seen["headers"]["content-profile"], "public")
        self.assertEqual(seen["headers"]["x-mfq-archive-key"], "private-test-archive-secret")
        self.assertEqual(seen["body"]["p_sport"], "NBA")
        self.assertEqual(bundle["sport"], "NBA")
        self.assertFalse(bundle["prediction_eligible"])

    def test_all_rows_are_research_only_and_provenance_is_retained(self):
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(sample_bundle()),
        ):
            bundle = adapter.load_research_evidence_bundle(
                "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
            )

        for table in ("research_observations", "entity_match_history"):
            row = bundle[table][0]
            self.assertFalse(row["prediction_eligible"])
            self.assertEqual(row["eligibility_status"], "research_only_unverified")
            self.assertEqual(row["_mfq_table"], table)
            self.assertTrue(row["source_id"])
            self.assertTrue(row["source_url"])

    def test_compatibility_functions_return_their_dataset(self):
        with patch.object(
            adapter, "_load_bundle",
            return_value={
                "research_observations": [{"id": "obs"}],
                "entity_match_history": [{"id": "hist"}],
            },
        ):
            self.assertEqual(
                adapter.load_research_observations("NBA", "2026-12-07T00:00:00Z"),
                [{"id": "obs"}],
            )
            self.assertEqual(
                adapter.load_entity_match_history("NBA", "2026-12-07T00:00:00Z"),
                [{"id": "hist"}],
            )

    def test_lowercase_legacy_sport_label_is_accepted(self):
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(sample_bundle()),
        ):
            bundle = adapter.load_research_evidence_bundle(
                "nba", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
            )
        self.assertEqual(bundle["sport"], "NBA")

    def test_american_football_accepts_nfl_and_ncaa_history_labels(self):
        payload = sample_bundle(sport="AMERICAN_FOOTBALL")
        payload["research_observations"]["rows"][0]["sport"] = "NFL"
        payload["entity_match_history"]["rows"][0]["sport"] = "NCAA_FOOTBALL"
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            bundle = adapter.load_research_evidence_bundle(
                "AMERICAN_FOOTBALL", "2026-12-07T00:00:00Z",
                page_size=1, max_rows_per_table=1,
            )
        self.assertEqual(bundle["sport"], "AMERICAN_FOOTBALL")
        self.assertEqual(bundle["research_observations"][0]["sport"], "NFL")
        self.assertEqual(bundle["entity_match_history"][0]["sport"], "NCAA_FOOTBALL")

    def test_rejects_post_cutoff_observation(self):
        payload = sample_bundle()
        payload["research_observations"]["rows"][0]["observed_at_utc"] = "2026-12-07T00:00:00+00:00"
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_rejects_history_captured_at_or_after_cutoff(self):
        payload = sample_bundle()
        payload["entity_match_history"]["rows"][0]["collected_at_utc"] = "2026-12-07T00:00:00+00:00"
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_rejects_event_on_cutoff_date(self):
        payload = sample_bundle()
        payload["entity_match_history"]["rows"][0]["match_date"] = "2026-12-07"
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_rejects_missing_provenance(self):
        payload = sample_bundle()
        payload["research_observations"]["rows"][0]["source_url"] = None
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_rejects_bundle_marked_prediction_eligible(self):
        payload = sample_bundle()
        payload["prediction_eligible"] = True
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_missing_credentials_fail_closed(self):
        with patch.dict(os.environ, {
            "SUPABASE_URL": "", "SUPABASE_PUBLISHABLE_KEY": "", "MFQ_ARCHIVE_KEY": ""
        }):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )

    def test_invalid_cutoff_and_sport_are_rejected(self):
        with self.assertRaises(rpc.ResearchDataError):
            adapter.load_research_evidence_bundle("NBA", "2026-12-07")
        with self.assertRaises(ValueError):
            adapter.load_research_evidence_bundle("HOCKEY", "2026-12-07T00:00:00Z")

    def test_rejects_wrong_sport_in_response(self):
        payload = sample_bundle(sport="NHL")
        with patch.object(
            rpc.urllib.request, "urlopen",
            lambda request, timeout: FakeResponse(payload),
        ):
            with self.assertRaises(rpc.ResearchDataError):
                adapter.load_research_evidence_bundle(
                    "NBA", "2026-12-07T00:00:00Z", page_size=1, max_rows_per_table=1
                )


if __name__ == "__main__":
    unittest.main()
