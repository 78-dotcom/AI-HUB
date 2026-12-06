import json
import os
import unittest
from unittest.mock import patch

import verified_data


def valid_row(**changes):
    row = {
        "sport": "NBA", "competition": "NBA", "season": "2026",
        "match_id": "provider-id", "match_date": "2026-12-01",
        "entity_type": "team", "entity_name": "A", "opponent_name": "B",
        "result": "W", "score": "110-100", "stats": {}, "lineup_context": {},
        "latest_collected_at_utc": "2026-12-02T10:00:00Z",
        "primary_source_id": "primary-uuid",
        "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True,
        "control_source_id": "control-uuid",
        "control_upstream_owner_id": "owner-control",
        "control_rights_approved": True,
        "qc_audit_id": "audit-uuid",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-01T10:00:00Z",
        "qc_expires_at_utc": "2026-12-04T10:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
        "qc_sample_size": 100,
        "qc_match_count": 98,
        "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
        "canonical_event_key": "NBA:2026-12-01:A:B",
        "canonical_entity_key": "NBA:TEAM:A",
    }
    row.update(changes)
    return row


def valid_field_row(**changes):
    row = {
        "lineage_id": "10000000-0000-0000-0000-000000000001",
        "record_kind": "event_fact",
        "record_id": "20000000-0000-0000-0000-000000000001",
        "field_path": "/fact_value/injury_status",
        "field_group": "event_facts",
        "primary_assignment_id": "30000000-0000-0000-0000-000000000001",
        "control_assignment_id": "30000000-0000-0000-0000-000000000002",
        "primary_source_id": "40000000-0000-0000-0000-000000000001",
        "primary_upstream_owner_id": "50000000-0000-0000-0000-000000000001",
        "primary_rights_approved": True,
        "control_source_id": "40000000-0000-0000-0000-000000000002",
        "control_upstream_owner_id": "50000000-0000-0000-0000-000000000002",
        "control_rights_approved": True,
        "qc_audit_id": "60000000-0000-0000-0000-000000000001",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-06T10:00:00Z",
        "qc_expires_at_utc": "2026-12-07T10:00:00Z",
        "qc_policy_version": "injury-v1",
        "qc_threshold_policy": {"min_sample_size": 20, "max_discrepancy_rate": 0.05},
        "qc_sample_size": 20,
        "qc_match_count": 20,
        "qc_discrepancy_count": 0,
        "qc_unresolved_material_discrepancies": 0,
        "observed_at_utc": "2026-12-06T09:00:00Z",
        "ingested_at_utc": "2026-12-06T09:05:00Z",
        "as_of_utc": "2026-12-06T10:00:00Z",
        "field_value": "available",
        "value_sha256": "a" * 64,
        "canonicalization_version": "postgres-jsonb-text-v1",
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
        return json.dumps(self.value).encode()


class VerifiedDataTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "server-only-test-key",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_participant_and_score_history_rpc_names_are_distinct(self):
        self.assertEqual(verified_data.PARTICIPANT_RPC, "mfq_verified_history")
        self.assertEqual(verified_data.SCORE_RPC, "mfq_verified_score_history")
        self.assertNotEqual(verified_data.PARTICIPANT_RPC, verified_data.SCORE_RPC)

    def test_field_lineage_rpc_returns_only_validated_event_fact_fields(self):
        seen = {}
        def fake_open(request, timeout):
            seen["url"] = request.full_url
            seen["body"] = json.loads(request.data.decode("utf-8"))
            return Response([valid_field_row()])
        with patch.object(verified_data.urllib.request, "urlopen", fake_open):
            rows = verified_data.load_verified_field_lineage(
                "NBA",
                "20000000-0000-0000-0000-000000000001",
                {"injury_status": "available"},
                ["/fact_value/injury_status"],
                "2026-12-06T10:30:00Z",
            )
        self.assertIn("/rpc/mfq_verified_field_lineage", seen["url"])
        self.assertEqual(seen["body"]["p_record_kind"], "event_fact")
        self.assertEqual(seen["body"]["p_sport"], "NBA")
        self.assertEqual(list(rows), ["/fact_value/injury_status"])

    def test_participant_history_is_blocked_until_field_owner_lineage_exists(self):
        with patch.object(verified_data.urllib.request, "urlopen") as request:
            with self.assertRaises(verified_data.VerifiedDataError):
                verified_data.load_verified_history(
                    "NBA", "2026-12-03", as_of_utc="2026-12-03T19:00:00Z"
                )
            request.assert_not_called()


    def test_legacy_participant_entity_filter_is_not_used_as_a_fallback(self):
        with self.assertRaises(verified_data.VerifiedDataError):
            verified_data.load_verified_history(
                "NBA", "2026-12-03", entity_keys=["NBA:TEAM:A"],
                as_of_utc="2026-12-03T19:00:00Z",
            )


    def test_score_history_uses_a_distinct_rpc_and_server_entity_filter(self):
        seen = {}
        def fake_open(request, timeout):
            seen["url"] = request.full_url
            seen["body"] = json.loads(request.data.decode("utf-8"))
            return Response([valid_row(
                sport="FOOTBALL",
                competition="Bundesliga",
                canonical_entity_key="FOOTBALL:TEAM:A",
            )])
        with patch.object(verified_data.urllib.request, "urlopen", fake_open):
            rows = verified_data.load_verified_score_history(
                "FOOTBALL", "2026-12-03", entity_keys=["FOOTBALL:TEAM:A"], as_of_utc="2026-12-03T19:00:00Z"
            )
        self.assertEqual(len(rows), 1)
        self.assertIn("/rpc/mfq_verified_score_history", seen["url"])
        self.assertEqual(seen["body"], {
            "p_sport": "FOOTBALL",
            "p_before_date": "2026-12-03",
            "p_as_of_utc": "2026-12-03T19:00:00+00:00",
            "p_entity_keys": ["FOOTBALL:TEAM:A"],
        })

    def test_entity_filter_trims_and_deduplicates_canonical_keys(self):
        self.assertEqual(
            verified_data._normalize_entity_keys([" NBA:TEAM:A ", "NBA:TEAM:A"]),
            ["NBA:TEAM:A"],
        )

    def test_rejects_empty_or_oversized_entity_filter(self):
        for keys in ([], ["A", "B", "C", "D", "E"]):
            with self.subTest(keys=keys):
                with self.assertRaises(ValueError):
                    verified_data._normalize_entity_keys(keys)

    def test_missing_credentials_fails_closed(self):
        with patch.dict(os.environ, {"SUPABASE_URL": "", "SUPABASE_SERVICE_ROLE_KEY": ""}):
            with self.assertRaises(verified_data.VerifiedDataError):
                verified_data.load_verified_score_history("NBA", "2026-12-03", as_of_utc="2026-12-03T19:00:00Z")

    def test_one_primary_requires_independent_rights_cleared_passing_control(self):
        self.assertEqual(
            verified_data._validate_row(valid_row(), "NBA")["primary_source_id"],
            "primary-uuid",
        )
        for changes in (
            {"control_upstream_owner_id": "owner-primary"},
            {"primary_rights_approved": False},
            {"control_rights_approved": False},
            {"qc_status": "warning"},
            {"qc_status": "fail"},
            {"qc_audit_id": ""},
            {"qc_sample_size": 10, "qc_match_count": 8, "qc_discrepancy_count": 1},
        ):
            with self.subTest(changes=changes):
                with self.assertRaises(verified_data.VerifiedDataError):
                    verified_data._validate_row(valid_row(**changes), "NBA")

    def test_rejects_post_cutoff_collection_and_malformed_payload(self):
        for row in (
            valid_row(latest_collected_at_utc="2026-12-03T00:00:00Z"),
            valid_row(stats=[]),
            valid_row(result=""),
            valid_row(match_date="2026-12-03"),
        ):
            with self.subTest(row=row):
                with self.assertRaises(verified_data.VerifiedDataError):
                    verified_data._validate_row(row, "NBA", "2026-12-03")

    def test_supports_nfl_and_ncaa_labels(self):
        for sport in ("NFL", "NCAA_FOOTBALL"):
            with self.subTest(sport=sport):
                with patch.object(
                    verified_data.urllib.request, "urlopen",
                    lambda request, timeout: Response([valid_row(sport=sport)])
                ):
                    rows = verified_data.load_verified_score_history(sport, "2026-12-03", as_of_utc="2026-12-03T19:00:00Z")
                self.assertEqual(rows[0]["sport"], sport)

    def test_conflicting_or_missing_canonical_identity_is_rejected(self):
        for row in (
            valid_row(canonical_event_key=""),
            valid_row(canonical_entity_key=None),
            valid_row(sport="NHL"),
        ):
            with self.subTest(row=row):
                with self.assertRaises(verified_data.VerifiedDataError):
                    verified_data._validate_row(row, "NBA")

    def test_no_silent_fallback_when_api_fails(self):
        from urllib.error import HTTPError
        def fail(*args, **kwargs):
            raise HTTPError("https://example.supabase.co", 404, "RPC unavailable", {}, None)
        with patch.object(verified_data.urllib.request, "urlopen", fail):
            with self.assertRaises(verified_data.VerifiedDataError):
                verified_data.load_verified_score_history("NBA", "2026-12-03", as_of_utc="2026-12-03T19:00:00Z")


if __name__ == "__main__":
    unittest.main()
