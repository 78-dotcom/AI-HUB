import unittest
from pathlib import Path
from datetime import datetime, timedelta, timezone

from verified_history_features import (
    verified_history_rows,
    build_last20_entity_features,
    build_last20_verified_score_features,
    choose_freshest_verified_history,
)


class VerifiedHistoryFeatureTests(unittest.TestCase):
    def row(self, i=0, owner="primary", **changes):
        base_url = f"https://{owner}.example"
        base = {
            "sport": "NHL",
            "competition": "NHL",
            "match_date": (datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(days=i)).date().isoformat(),
            "entity_type": "team",
            "entity_name": "Team A",
            "opponent_name": f"Opponent {i}",
            "result": "W" if i % 2 == 0 else "L",
            "score": "3-2" if i % 2 == 0 else "2-4",
            "venue_or_surface": "home",
            "canonical_event_key": f"event-{i}",
            "canonical_entity_key": f"entity-{i}",
            "owner_key": owner,
            "upstream_owner_id": f"upstream-{owner}",
            "verification_basis": f"Verified upstream owner for {owner}",
            "source_enabled": True,
            "source_rights_cleared": True,
            "source_id": f"source-{owner}",
            "source_url": f"{base_url}/game/{i}",
            "base_url": base_url,
            "collected_at_utc": (datetime(2026, 11, 2, tzinfo=timezone.utc) + timedelta(days=i)).isoformat(),
            "prediction_eligible": False,
        }
        base.update(changes)
        return base

    def two_owner_rows(self, i=0, sport="NHL", **changes):
        return [
            self.row(i, "primary", sport=sport, **changes),
            self.row(i, "control", sport=sport, **changes),
        ]

    def test_requires_two_independent_owners_and_exact_agreement(self):
        rows = self.two_owner_rows(0)
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 1)
        self.assertEqual(len(verified_history_rows(rows[:1], "NHL", "2026-12-01T00:00:00Z")), 0)
        conflict = self.row(0, "control", score="4-2")
        self.assertEqual(len(verified_history_rows([rows[0], conflict], "NHL", "2026-12-01T00:00:00Z")), 0)

    def test_disabled_unlicensed_or_unverified_sources_cannot_corroborate(self):
        rows = self.two_owner_rows(0)
        disabled = self.row(0, "control", source_enabled=False)
        self.assertEqual(verified_history_rows([rows[0], disabled], "NHL", "2026-12-01T00:00:00Z"), [])
        unlicensed = self.row(0, "control", source_rights_cleared=False)
        self.assertEqual(verified_history_rows([rows[0], unlicensed], "NHL", "2026-12-01T00:00:00Z"), [])
        missing_basis = self.row(0, "control", verification_basis="")
        self.assertEqual(verified_history_rows([rows[0], missing_basis], "NHL", "2026-12-01T00:00:00Z"), [])
        missing_owner_id = self.row(0, "control", upstream_owner_id="")
        self.assertEqual(verified_history_rows([rows[0], missing_owner_id], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_source_url_must_match_registered_source_host(self):
        rows = self.two_owner_rows(0)
        rows[1]["source_url"] = "https://unrelated.example/game/0"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_venue_is_optional_for_team_sports_but_tennis_surface_is_required(self):
        nfl_rows = self.two_owner_rows(0, sport="NFL", venue_or_surface="")
        self.assertEqual(len(verified_history_rows(nfl_rows, "NFL", "2026-12-01T00:00:00Z")), 1)
        tennis_rows = self.two_owner_rows(0, sport="TENNIS", venue_or_surface="")
        self.assertEqual(verified_history_rows(tennis_rows, "TENNIS", "2026-12-01T00:00:00Z"), [])

    def test_multiple_urls_from_one_owner_do_not_count_as_independent(self):
        a = self.row(0, "primary", source_id="source-a", source_url="https://a.example/game/0", base_url="https://a.example")
        b = self.row(0, "primary", source_id="source-b", source_url="https://b.example/game/0", base_url="https://b.example")
        self.assertEqual(verified_history_rows([a, b], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_two_owner_keys_mapped_to_one_upstream_owner_do_not_pass(self):
        primary = self.row(0, "primary", upstream_owner_id="upstream-a")
        alias = self.row(0, "control", upstream_owner_id="upstream-a")
        self.assertEqual(
            verified_history_rows([primary, alias], "NHL", "2026-12-01T00:00:00Z"),
            [],
        )

    def test_rejects_post_cutoff_and_prediction_eligible_rows(self):
        rows = self.two_owner_rows(0)
        rows[1]["collected_at_utc"] = "2026-12-02T00:00:00Z"
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 0)
        rows = self.two_owner_rows(0)
        rows[1]["prediction_eligible"] = True
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 0)

    def test_last20_window_and_no_imputation(self):
        rows = []
        for i in range(23):
            rows.extend(self.two_owner_rows(i))
        result = build_last20_entity_features(rows, "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["last_games"][0]["date"], "2026-11-04")
        self.assertEqual(result["last_games"][-1]["date"], "2026-11-23")
        self.assertEqual(result["score_sample_size"], 20)
        self.assertIsNone(result["data_warning"])

    def test_real_short_history_is_reported(self):
        rows = self.two_owner_rows(0)
        result = build_last20_entity_features(rows, "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        self.assertIsNotNone(result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_builds_last20_with_two_owners(self):
        rows = []
        for i in range(23):
            rows.append({
                "sport": "FOOTBALL",
                "competition": "Bundesliga (Germany)",
                "season": "2025/2026",
                "match_date": (datetime(2026, 10, 1, tzinfo=timezone.utc) + timedelta(days=i)).date().isoformat(),
                "entity_type": "team",
                "entity_name": "FC Bayern München",
                "opponent_name": f"Opponent {i}",
                "result": "W" if i % 2 == 0 else "L",
                "score": "3-1" if i % 2 == 0 else "1-2",
                "independent_owner_count": 2,
                "corroborating_sources": ["OpenFootball", "OpenLigaDB"],
                "corroborating_owner_keys": ["openfootball_project", "openligadb"],
                "lineup_context": {"home_away": "home", "lineups_verified": False},
                "latest_collected_at_utc": (datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(days=i)).isoformat(),
                "canonical_event_key": f"event-{i}",
                "canonical_entity_key": "bayern",
                "prediction_eligible": False,
            })
        result = build_last20_verified_score_features(
            rows, "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z"
        )
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["last_games"][0]["date"], "2026-10-04")
        self.assertEqual(result["last_games"][-1]["date"], "2026-10-23")
        self.assertEqual(result["last_games"][0]["home_away"], "home")
        self.assertEqual(result["verification_rule"], "one primary plus one independent control source")
        self.assertFalse(result["current_form_complete"])
        self.assertIn("2026/2027", result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_requires_two_owner_keys_and_rejects_post_cutoff(self):
        row = {
            "sport": "FOOTBALL", "competition": "Bundesliga", "season": "2025/2026",
            "match_date": "2026-11-01", "entity_type": "team",
            "entity_name": "FC Bayern München", "opponent_name": "Opponent",
            "result": "W", "score": "2-0", "independent_owner_count": 1,
            "corroborating_sources": ["OpenFootball"],
            "corroborating_owner_keys": ["openfootball_project"],
            "latest_collected_at_utc": "2026-11-02T00:00:00Z",
            "canonical_event_key": "event-1", "canonical_entity_key": "bayern",
            "prediction_eligible": False,
        }
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["independent_owner_count"] = 2
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        row["latest_collected_at_utc"] = "2026-12-02T00:00:00Z"
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

    def test_fresh_current_history_beats_stale_larger_baseline(self):
        raw = {"sample_size": 5, "last_games": [{"date": "2026-11-20"}]}
        stale_score = {"sample_size": 20, "last_games": [{"date": "2026-05-16"}]}
        self.assertIs(choose_freshest_verified_history(raw, stale_score), raw)
        fresh_score = {"sample_size": 20, "last_games": [{"date": "2026-11-21"}]}
        self.assertIs(choose_freshest_verified_history(raw, fresh_score), fresh_score)

    def test_rpc_migrations_expose_rights_and_1plus1_owner_lineage(self):
        root = Path(__file__).resolve().parents[2]
        rpc_migration = root / "supabase/migrations/20261207140000_mfq_read_research_bundle_rights_verified_history.sql"
        rpc_sql = rpc_migration.read_text(encoding="utf-8")
        self.assertEqual(rpc_sql.count("s.enabled as source_enabled"), 2)
        self.assertEqual(rpc_sql.count("s.rights_cleared as source_rights_cleared"), 2)
        self.assertNotIn("s.owner_key", rpc_sql)
        self.assertIn("own.owner_key", rpc_sql)
        self.assertIn("'verified_score_history'", rpc_sql)
        self.assertIn("'verified_entity_match_history'", rpc_sql)
        self.assertEqual(rpc_sql.count("security_invoker = true"), 3)
        self.assertIn("corroborating_owner_keys", rpc_sql)

        archive_gate = root / "supabase/migrations/20261207081933_mfq_archive_rights_and_owner_gate_20261207.sql"
        gate_sql = archive_gate.read_text(encoding="utf-8")
        self.assertIn("p_min_distinct_owners NOT IN (1, 2)", gate_sql)
        self.assertIn("count(DISTINCT owner_key)", gate_sql)
        self.assertIn("'owner_key', owner_key", gate_sql)

        source_type_gate = root / "supabase/migrations/20261207082206_mfq_archive_source_type_filter_20261207.sql"
        self.assertIn("s.source_type = ANY(p_allowed_source_types)", source_type_gate.read_text(encoding="utf-8"))

        archive_rpc = root / "supabase/migrations/20261207120000_mfq_archive_validate_sources_action.sql"
        archive_sql = archive_rpc.read_text(encoding="utf-8")
        self.assertIn("v_prediction_time, 2,", archive_sql)
        self.assertIn("ARRAY['official_league','statistics','analytics','news','odds','community']", archive_sql)

        edge_function = root / "supabase/functions/mfq-archive/index.ts"
        edge_sql = edge_function.read_text(encoding="utf-8")
        self.assertEqual(edge_sql.count("sourceEvidence(payload.data_sources, 2,"), 3)
        self.assertIn('"AMERICAN_FOOTBALL", "VOLLEYBALL", "MLB"', edge_sql)

    def test_naive_timestamps_fail_closed(self):
        rows = self.two_owner_rows(0)
        rows[0]["collected_at_utc"] = "2026-11-03T00:00:00"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])


if __name__ == "__main__":
    unittest.main()
