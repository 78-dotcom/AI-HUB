import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "research" / "match-factor-quantum" / "verified_data.py"
SPEC = importlib.util.spec_from_file_location("mfq_verified_event_facts", MODULE)
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def read(self):
        return self.payload


def valid_row(**changes):
    row = {
        "fact_key": "fact-hash",
        "sport": "NBA",
        "competition": "NBA",
        "event_name": "Alpha vs Beta",
        "subject": "Alpha",
        "fact_type": "starting_lineup",
        "fact_value": {"status": "confirmed"},
        "primary_source_id": "primary-uuid",
        "primary_upstream_owner_id": "owner-primary",
        "primary_rights_approved": True,
        "control_source_id": "control-uuid",
        "control_upstream_owner_id": "owner-control",
        "control_rights_approved": True,
        "qc_audit_id": "audit-uuid",
        "qc_status": "pass",
        "qc_checked_at_utc": "2026-12-10T12:00:00Z",
        "qc_expires_at_utc": "2026-12-11T18:00:00Z",
        "qc_policy_version": "qc-v1",
        "qc_threshold_policy": {"min_sample_size": 100, "max_discrepancy_rate": 0.03},
        "qc_sample_size": 100,
        "qc_match_count": 98,
        "qc_discrepancy_count": 2,
        "qc_unresolved_material_discrepancies": 0,
        "latest_observed_at_utc": "2026-12-10T17:00:00Z",
        "canonical_event_key": "NBA:2026-12-10:ALPHA:BETA",
        "canonical_fact_key": "lineup:alpha",
    }
    row.update(changes)
    return row


class VerifiedEventFactAdapterTests(unittest.TestCase):
    def call_loader(self, rows, *, before="2026-12-10T19:00:00Z", after=None, types=None):
        response = FakeResponse(json.dumps(rows).encode())
        with patch.dict(os.environ, {
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_SERVICE_ROLE_KEY": "test-service-role-key",
        }), patch.object(adapter.urllib.request, "urlopen", return_value=response) as urlopen:
            result = adapter.load_verified_event_facts(
                "NBA", "NBA:2026-12-10:ALPHA:BETA", before,
                after_utc=after, fact_types=types or ["starting_lineup"],
            )
        return result, urlopen

    def test_accepts_primary_with_independent_qc_and_sends_exact_rpc_filters(self):
        result, urlopen = self.call_loader([valid_row()])
        self.assertEqual(len(result), 1)
        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode())
        self.assertEqual(body["p_sport"], "NBA")
        self.assertEqual(body["p_canonical_event_key"], "NBA:2026-12-10:ALPHA:BETA")
        self.assertEqual(body["p_fact_types"], ["starting_lineup"])
        self.assertEqual(request.get_header("Authorization"), "Bearer test-service-role-key")

    def test_rejects_same_owner_or_nonpassing_control(self):
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(control_upstream_owner_id="owner-primary")])
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(qc_status="warning")])
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(control_rights_approved=False)])

    def test_rejects_wrong_event_sport_or_fact_type(self):
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(canonical_event_key="NBA:other-event")])
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(sport="NHL")])
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(fact_type="injury_status")])

    def test_rejects_observation_outside_point_in_time_window(self):
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader([valid_row(latest_observed_at_utc="2026-12-10T19:00:00Z")])
        with self.assertRaises(adapter.VerifiedDataError):
            self.call_loader(
                [valid_row(latest_observed_at_utc="2026-12-10T16:59:59Z")],
                after="2026-12-10T17:00:00Z",
            )

    def test_requires_timezone_and_ordered_window(self):
        with self.assertRaises(ValueError):
            self.call_loader([valid_row()], before="2026-12-10T19:00:00")
        with self.assertRaises(ValueError):
            self.call_loader(
                [valid_row()], before="2026-12-10T18:00:00Z",
                after="2026-12-10T18:00:00Z",
            )

    def test_missing_service_credentials_fail_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(adapter.VerifiedDataError):
                adapter.load_verified_event_facts(
                    "NBA", "NBA:2026-12-10:ALPHA:BETA", "2026-12-10T19:00:00Z"
                )


if __name__ == "__main__":
    unittest.main()
