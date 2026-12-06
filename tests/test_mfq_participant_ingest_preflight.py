import hashlib
import importlib.util
import sys
import unittest
from pathlib import Path


MODULE = (
    Path(__file__).resolve().parents[1]
    / "research" / "match-factor-quantum" / "participant_ingest_preflight.py"
)
SPEC = importlib.util.spec_from_file_location("mfq_participant_ingest_preflight", MODULE)
preflight = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = preflight
SPEC.loader.exec_module(preflight)


def make_manifest():
    return {
        "sport": "NBA",
        "competition": "NBA",
        "history_id": "20000000-0000-0000-0000-000000000001",
        "qc_audit_id": "70000000-0000-0000-0000-000000000001",
        "canonical_event_key": 'mfq:v1:event:["NBA", "nba", "2026-12-01", "alpha", "beta"]',
        "canonical_entity_key": 'mfq:v1:entity:["NBA", "team", "alpha"]',
        "as_of_utc": "2026-12-04T10:00:00Z",
        "primary": {
            "source_id": "50000000-0000-0000-0000-000000000001",
            "upstream_owner_id": "60000000-0000-0000-0000-000000000001",
            "assignment_id": "40000000-0000-0000-0000-000000000001",
            "rights_review_id": 101,
            "source_url": "https://primary.example/match/1?access_token=primary-secret",
            "source_event_id": "primary-event-1",
            "source_participant_id": "primary-team-1",
            "source_published_at_utc": "2026-12-01T10:00:00Z",
            "source_updated_at_utc": "2026-12-01T10:05:00Z",
            "field_pointers": {
                "/stats/shots_for": "/statistics/shots_for",
                "/stats/shots_against": "/statistics/shots_against",
                "/result": "/outcome",
                "/score": "/final_score",
                "/opponent_name": "/opponent",
            },
        },
        "control": {
            "source_id": "50000000-0000-0000-0000-000000000002",
            "upstream_owner_id": "60000000-0000-0000-0000-000000000002",
            "assignment_id": "40000000-0000-0000-0000-000000000002",
            "rights_review_id": 102,
            "source_url": "https://control.example/game/1?signature=control-secret",
            "source_event_id": "control-event-1",
            "source_participant_id": "control-team-1",
            "source_published_at_utc": "2026-12-01T10:00:00Z",
            "source_updated_at_utc": "2026-12-01T10:06:00Z",
            "field_pointers": {
                "/stats/shots_for": "/boxscore/shots",
                "/stats/shots_against": "/boxscore/allowed",
                "/result": "/result_code",
                "/score": "/scoreline",
                "/opponent_name": "/rival",
            },
        },
    }


PRIMARY = b'{"statistics":{"shots_for":31,"shots_against":22},"outcome":"W","final_score":"110-100","opponent":"Beta"}'
CONTROL = b'{"boxscore":{"shots":31.0,"allowed":22},"result_code":"W","scoreline":"110-100","rival":"Beta"}'
PATHS = [
    "/stats/shots_for",
    "/stats/shots_against",
    "/result",
    "/score",
    "/opponent_name",
]


class ParticipantIngestPreflightTests(unittest.TestCase):
    def test_valid_pair_returns_sanitized_dry_run_report(self):
        report = preflight.preflight_participant_history_pair(
            PRIMARY, CONTROL, make_manifest(), PATHS
        )
        self.assertEqual(report["status"], "preflight_passed")
        self.assertEqual(report["mode"], "dry_run_only")
        self.assertEqual(report["direction"], "NBA")
        self.assertEqual(report["primary"]["source_url_origin"], "https://primary.example")
        self.assertEqual(report["control"]["source_url_origin"], "https://control.example")
        self.assertNotIn("access_token", str(report))
        self.assertNotIn("primary-secret", str(report))
        self.assertNotIn("control-secret", str(report))
        self.assertEqual(report["field_count"], len(PATHS))
        self.assertEqual(
            report["primary"]["raw_payload_sha256"],
            hashlib.sha256(PRIMARY).hexdigest(),
        )
        self.assertEqual(
            report["control"]["raw_payload_sha256"],
            hashlib.sha256(CONTROL).hexdigest(),
        )
        self.assertFalse(report["write_performed"])
        self.assertFalse(report["model_eligible"])
        self.assertFalse(report["control_payload_values_persisted"])
        serialized = str(report)
        self.assertNotIn('"shots": 31', serialized)
        self.assertNotIn('"shots_for": 31', serialized)
        self.assertNotIn("field_pointers", serialized)

    def test_duplicate_manifest_keys_are_rejected(self):
        raw = b'{"sport":"NBA","sport":"NHL"}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight._decode_json_document(raw, "Manifest")

    def test_duplicate_field_path_document_keys_are_rejected(self):
        raw = b'{"paths":["/stats/shots_for"],"paths":["/stats/shots_against"]}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight._decode_json_document(raw, "Field-path document")

    def test_duplicate_json_object_keys_are_rejected(self):
        primary = b'{"statistics":{"shots_for":31,"shots_for":32,"shots_against":22},"outcome":"W","final_score":"110-100","opponent":"Beta"}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                primary, CONTROL, make_manifest(), PATHS
            )

    def test_mismatch_blocks_entire_preflight(self):
        control = b'{"boxscore":{"shots":32,"allowed":22},"result_code":"W","scoreline":"110-100","rival":"Beta"}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, control, make_manifest(), PATHS
            )

    def test_missing_source_pointer_fails_closed(self):
        control = b'{"boxscore":{"allowed":22},"result_code":"W","scoreline":"110-100","rival":"Beta"}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, control, make_manifest(), PATHS
            )

    def test_malformed_json_pointer_fails_closed(self):
        manifest = make_manifest()
        manifest["control"]["field_pointers"]["/stats/shots_for"] = "/boxscore/shots~2"
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, CONTROL, manifest, PATHS
            )

    def test_primary_and_control_must_have_independent_owners(self):
        manifest = make_manifest()
        manifest["control"]["upstream_owner_id"] = manifest["primary"]["upstream_owner_id"]
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, CONTROL, manifest, PATHS
            )

    def test_source_locators_must_use_https(self):
        manifest = make_manifest()
        manifest["primary"]["source_url"] = "http://primary.example/match/1"
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, CONTROL, manifest, PATHS
            )

    def test_json_boolean_is_not_equal_to_numeric_one(self):
        primary = b'{"statistics":{"shots_for":true,"shots_against":22},"outcome":"W","final_score":"110-100","opponent":"Beta"}'
        control = b'{"boxscore":{"shots":1,"allowed":22},"result_code":"W","scoreline":"110-100","rival":"Beta"}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                primary, control, make_manifest(), PATHS
            )

    def test_high_precision_json_numbers_are_not_rounded_into_false_matches(self):
        primary = b'{"statistics":{"shots_for":0.10000000000000001}}'
        control = b'{"boxscore":{"shots":0.1}}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                primary, control, make_manifest(), ["/stats/shots_for"]
            )

    def test_nonstandard_json_nan_is_rejected(self):
        primary = b'{"statistics":{"shots_for":NaN}}'
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                primary, CONTROL, make_manifest(), ["/stats/shots_for"]
            )

    def test_source_update_timestamp_cannot_precede_publication(self):
        manifest = make_manifest()
        manifest["primary"]["source_updated_at_utc"] = "2026-11-30T10:00:00Z"
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, CONTROL, manifest, PATHS
            )

    def test_direction_catalog_has_exactly_eight_directions(self):
        self.assertEqual(len(preflight.DIRECTIONS), 8)
        self.assertEqual(preflight.DIRECTION_BY_SPORT_CODE["NFL"], "AMERICAN_FOOTBALL")
        self.assertEqual(preflight.DIRECTION_BY_SPORT_CODE["NCAA_FOOTBALL"], "AMERICAN_FOOTBALL")

    def test_duplicate_feature_paths_are_rejected(self):
        with self.assertRaises(preflight.ParticipantIngestPreflightError):
            preflight.preflight_participant_history_pair(
                PRIMARY, CONTROL, make_manifest(), PATHS + [PATHS[0]]
            )


if __name__ == "__main__":
    unittest.main()
