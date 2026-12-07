import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from verified_history_features import (
    build_last20_entity_features,
    build_last20_verified_score_features,
    choose_freshest_verified_history,
    verified_history_rows,
)


class VerifiedHistoryFeatureTests(unittest.TestCase):
    def row(self, i=0, owner="primary", **changes):
        base_url = f"https://{owner}.example"
        row = {
            "sport": "NHL",
            "competition": "NHL",
            "match_date": (date(2026, 11, 1) + timedelta(days=i)).isoformat(),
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
            "rights_reviewed_at_utc": "2026-10-01T00:00:00Z",
            "rights_notes": "Commercial use reviewed; attribution retained.",
            "source_id": f"source-{owner}",
            "source_url": f"{base_url}/game/{i}",
            "base_url": base_url,
            "collected_at_utc": (datetime(2026, 11, 2, tzinfo=timezone.utc) + timedelta(days=i)).isoformat(),
            "prediction_eligible": False,
        }
        row.update(changes)
        return row

    def pair_rows(self, i=0, sport="NHL", **changes):
        return [
            self.row(i, owner, sport=sport, **changes)
            for owner in ("primary", "control")
        ]

    def test_requires_exactly_two_independent_owners_and_exact_agreement(self):
        rows = self.pair_rows(0)
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 1)
        self.assertEqual(verified_history_rows(rows[:1], "NHL", "2026-12-01T00:00:00Z"), [])
        conflict = self.row(0, "control", score="4-2")
        self.assertEqual(verified_history_rows([rows[0], conflict], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_third_source_is_not_required_or_counted(self):
        rows = self.pair_rows(0) + [self.row(0, "third")]
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_sport_aliases_normalize_before_source_agreement(self):
        football_rows = self.pair_rows(0, sport="MAJOR_FOOTBALL")
        self.assertEqual(len(verified_history_rows(football_rows, "FOOTBALL", "2026-12-01T00:00:00Z")), 1)
        nfl_rows = self.pair_rows(0, sport="NFL")
        self.assertEqual(len(verified_history_rows(nfl_rows, "AMERICAN_FOOTBALL", "2026-12-01T00:00:00Z")), 1)

    def test_disabled_unlicensed_or_unverified_sources_cannot_corroborate(self):
        rows = self.pair_rows(0)
        for replacement in (
            self.row(0, "control", source_enabled=False),
            self.row(0, "control", source_rights_cleared=False),
            self.row(0, "control", rights_reviewed_at_utc=""),
            self.row(0, "control", rights_notes=""),
            self.row(0, "control", verification_basis=""),
            self.row(0, "control", upstream_owner_id=""),
        ):
            self.assertEqual(verified_history_rows([rows[0], replacement], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_source_url_must_match_registered_source_host(self):
        rows = self.pair_rows(0)
        rows[1]["source_url"] = "https://unrelated.example/game/0"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_venue_is_optional_for_team_sports_but_tennis_surface_is_required(self):
        nfl_rows = self.pair_rows(0, sport="NFL", venue_or_surface="")
        self.assertEqual(len(verified_history_rows(nfl_rows, "NFL", "2026-12-01T00:00:00Z")), 1)
        tennis_rows = self.pair_rows(0, sport="TENNIS", venue_or_surface="")
        self.assertEqual(verified_history_rows(tennis_rows, "TENNIS", "2026-12-01T00:00:00Z"), [])

    def test_multiple_urls_from_one_owner_do_not_count_as_independent(self):
        rows = [
            self.row(0, "primary", source_id="source-a", source_url="https://a.example/game/0", base_url="https://a.example"),
            self.row(0, "primary", source_id="source-b", source_url="https://b.example/game/0", base_url="https://b.example"),
            self.row(0, "primary", source_id="source-c", source_url="https://c.example/game/0", base_url="https://c.example"),
        ]
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_duplicate_owner_ids_do_not_count_as_independent_sources(self):
        primary = self.row(0, "primary", upstream_owner_id="upstream-a")
        alias = self.row(0, "control", upstream_owner_id="upstream-a")
        independent = self.row(0, "fourth", upstream_owner_id="upstream-c")
        self.assertEqual(verified_history_rows([primary, alias], "NHL", "2026-12-01T00:00:00Z"), [])
        self.assertEqual(len(verified_history_rows([primary, independent], "NHL", "2026-12-01T00:00:00Z")), 1)

    def test_rejects_post_cutoff_and_prediction_eligible_rows(self):
        rows = self.pair_rows(0)
        rows[1]["collected_at_utc"] = "2026-12-02T00:00:00Z"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])
        rows = self.pair_rows(0)
        rows[1]["prediction_eligible"] = True
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_last20_window_and_no_imputation(self):
        rows = []
        for i in range(23):
            rows.extend(self.pair_rows(i))
        result = build_last20_entity_features(rows, "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["last_games"][0]["date"], "2026-11-04")
        self.assertEqual(result["last_games"][-1]["date"], "2026-11-23")
        self.assertEqual(result["score_sample_size"], 20)
        self.assertIsNone(result["data_warning"])
        self.assertEqual(result["verification_rule"], "exactly one primary plus one independent control source")

    def test_real_short_history_is_reported(self):
        result = build_last20_entity_features(self.pair_rows(0), "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        self.assertIsNotNone(result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_builds_last20_with_exact_1plus1(self):
        rows = []
        for i in range(23):
            rows.append({
                "sport": "FOOTBALL",
                "competition": "Bundesliga (Germany)",
                "season": "2025/2026",
                "match_date": (date(2026, 10, 1) + timedelta(days=i)).isoformat(),
                "entity_type": "team",
                "entity_name": "FC Bayern München",
                "opponent_name": f"Opponent {i}",
                "result": "W" if i % 2 == 0 else "L",
                "score": "3-1" if i % 2 == 0 else "1-2",
                "independent_owner_count": 2,
                "corroborating_sources": ["OpenFootball", "OpenLigaDB"],
                "corroborating_source_ids": ["source-openfootball", "source-openligadb"],
                "corroborating_source_match_ids": ["OPENFOOTBALL|match-1", "OPENLIGADB|match-1"],
                "corroborating_owner_keys": ["openfootball_project", "openligadb_project"],
                "corroborating_upstream_owner_ids": ["owner-openfootball", "owner-openligadb"],
                "lineup_context": {"home_away": "home", "lineups_verified": False},
                "latest_collected_at_utc": (datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(days=i)).isoformat(),
                "canonical_event_key": f"event-{i}",
                "canonical_entity_key": "bayern",
                "prediction_eligible": False,
            })
        result = build_last20_verified_score_features(rows, "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["last_games"][0]["date"], "2026-10-04")
        self.assertEqual(result["last_games"][-1]["date"], "2026-10-23")
        self.assertEqual(result["last_games"][0]["home_away"], "home")
        self.assertEqual(result["last_games"][0]["corroborating_source_match_ids"], ["OPENFOOTBALL|match-1", "OPENLIGADB|match-1"])
        self.assertEqual(result["verification_rule"], "exactly one primary plus one independent control source")
        self.assertFalse(result["current_form_complete"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_rejects_single_or_three_sources(self):
        row = {
            "sport": "FOOTBALL", "competition": "Bundesliga", "season": "2025/2026",
            "match_date": "2026-11-01", "entity_type": "team",
            "entity_name": "FC Bayern München", "opponent_name": "Opponent",
            "result": "W", "score": "2-0", "independent_owner_count": 1,
            "corroborating_sources": ["OpenFootball"],
            "corroborating_source_ids": ["source-openfootball"],
            "corroborating_owner_keys": ["openfootball_project"],
            "corroborating_upstream_owner_ids": ["owner-openfootball"],
            "latest_collected_at_utc": "2026-11-02T00:00:00Z",
            "canonical_event_key": "event-1", "canonical_entity_key": "bayern",
            "prediction_eligible": False,
        }
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

        row["independent_owner_count"] = 2
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_source_ids"] = ["source-openfootball", "source-openligadb"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)

        row["corroborating_source_ids"] = ["source-openfootball"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["corroborating_source_ids"] = ["source-openfootball", "source-openligadb"]
        row["corroborating_owner_keys"] = ["openfootball_project"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project"]

        row["independent_owner_count"] = 3
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB", "Third"]
        row["corroborating_source_ids"] = ["source-openfootball", "source-openligadb", "source-third"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project", "third_project"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb", "owner-third"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

        row["latest_collected_at_utc"] = "2026-12-02T00:00:00Z"
        row["independent_owner_count"] = 2
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

    def test_fresh_current_history_beats_stale_larger_baseline(self):
        current = {"sample_size": 5, "last_games": [{"date": "2026-11-20"}], "verification_rule": "exactly one primary plus one independent control source"}
        stale_score = {"sample_size": 20, "last_games": [{"date": "2026-05-16"}], "verification_rule": "exactly one primary plus one independent control source"}
        self.assertIs(choose_freshest_verified_history(current, stale_score), current)
        fresh_score = {"sample_size": 20, "last_games": [{"date": "2026-11-21"}], "verification_rule": "exactly one primary plus one independent control source"}
        self.assertIs(choose_freshest_verified_history(current, fresh_score), fresh_score)

    def test_global_exact_1plus1_migration_and_archive_thresholds(self):
        root = Path(__file__).resolve().parents[2]
        migration_sql = (root / "supabase/migrations/20261207110308_mfq_global_exact_1plus1_enforcement.sql").read_text(encoding="utf-8").lower()
        self.assertIn("count(distinct s.upstream_owner_id) = 2", migration_sql)
        self.assertIn("count(distinct h.source_id) = 2", migration_sql)
        self.assertIn("count(*) = 2", migration_sql)
        self.assertIn("p_min_distinct_owners <> 2", migration_sql)
        self.assertIn("jsonb_array_length(p_sources) <> 2", migration_sql)
        self.assertIn("verified_entity_match_history_1plus1", migration_sql)
        source_id_migration = (root / "supabase/migrations/20261207114043_mfq_expose_verified_source_ids.sql").read_text(encoding="utf-8").lower()
        self.assertIn("array_agg(distinct h.source_id::text", source_id_migration)
        self.assertIn("corroborating_source_ids", source_id_migration)
        owner_key_migration = (root / "supabase/migrations/20261207114511_mfq_expose_owner_keys_in_score_history.sql").read_text(encoding="utf-8").lower()
        self.assertIn("h.corroborating_owner_keys", owner_key_migration)
        source_match_migration = (root / "supabase/migrations/20261207115019_mfq_allow_source_specific_match_ids.sql").read_text(encoding="utf-8").lower()
        self.assertIn("corroborating_source_match_ids", source_match_migration)
        self.assertNotIn("count(distinct h.match_id) <= 1", source_match_migration)
        self.assertIn("canonical_event_key is the shared event identity", source_match_migration)
        self.assertIn("corroborating_source_ids", (root / "research/match-factor-quantum/read_only_research_rpc.py").read_text(encoding="utf-8"))
        self.assertIn("drop view if exists mfq.verified_entity_match_history_3source", migration_sql)
        self.assertIn("keep prediction archival disabled until calibration is independently audited and approved", migration_sql)

        client_sql = (root / "research/match-factor-quantum/read_only_research_rpc.py").read_text(encoding="utf-8")
        self.assertIn("owner_count != 2", client_sql)
        self.assertIn("verified_1plus1_research_only", client_sql)
        self.assertIn("exact-1plus1-independent-owner", client_sql)

        edge_sql = (root / "supabase/functions/mfq-archive/index.ts").read_text(encoding="utf-8")
        self.assertIn("value.length !== 2", edge_sql)
        self.assertIn("sourceEvidence(payload.data_sources, predicted)", edge_sql)
        self.assertIn("sourceEvidence(payload.data_sources, captured)", edge_sql)
        self.assertIn("sourceEvidence(payload.data_sources, settled)", edge_sql)
        self.assertNotIn("minSources === 3", edge_sql)
        self.assertNotIn("at least three", edge_sql)
        field_gate_sql = (root / "supabase/migrations/20261207110916_mfq_tighten_exact_pair_field_agreement.sql").read_text(encoding="utf-8").lower()
        self.assertIn("count(h.venue_or_surface) in (0,2)", field_gate_sql)
        self.assertIn("count(h.stats) in (0,2)", field_gate_sql)
        self.assertIn("count(h.lineup_context) in (0,2)", field_gate_sql)
        self.assertIn("count(h.venue_or_surface) = 2", field_gate_sql)
        self.assertIn("split_part(h.score", field_gate_sql)
        factor_sql = (root / "supabase/migrations/20261207112139_mfq_validate_factor_source_types.sql").read_text(encoding="utf-8").lower()
        self.assertIn("when ''odds_movement'' then v_allowed_source_types := array[''odds'']", factor_sql)
        self.assertIn("unsupported six-factor evidence kind", factor_sql)

        edge_function = (root / "supabase/functions/mfq-archive/index.ts").read_text(encoding="utf-8")
        self.assertIn("payload.evidence_pairs.length !== 6", edge_function)
        self.assertIn("const requiredKinds = new Set", edge_function)
        self.assertIn("evidence_kind: evidenceKind", edge_function)
        self.assertIn("verified_evidence: verifiedEvidence", edge_function)
        policy_migration = (root / "supabase/migrations/20261207113502_mfq_correct_policy_provenance_note.sql").read_text(encoding="utf-8").lower()
        self.assertIn("user confirmed the exact 1+1 evidence policy", policy_migration)
        self.assertNotIn("three genuinely independent sources as mandatory", policy_migration)
        archived_policy = (root / "research/match-factor-quantum/ARCHIVED_SUPERSEDED_SOURCE_POLICY_PROPOSAL_2026-12-07.md").read_text(encoding="utf-8").lower()
        self.assertIn("historical only", archived_policy)
        self.assertIn("exactly one primary source plus exactly one independent control source", archived_policy)

    def test_unlicensed_sources_are_disabled_and_candidate_apis_stay_off(self):
        root = Path(__file__).resolve().parents[2]
        rights_sql = (root / "supabase/migrations/20261207094617_mfq_disable_unlicensed_sources_20261207.sql").read_text(encoding="utf-8").lower()
        self.assertIn("where rights_cleared is not true", rights_sql)
        self.assertIn("enabled = false", rights_sql)
        self.assertIn("collegefootballdata.com historical games api", rights_sql)
        self.assertIn("acesapi", rights_sql)
        self.assertIn("rights_cleared = true", rights_sql)
        self.assertIn("free tier", rights_sql)
        self.assertIn("underlying source lineage is not disclosed", rights_sql)
        sportapi_sql = (root / "supabase/migrations/20261207095534_mfq_register_sportapi_candidate_disabled_20261207.sql").read_text(encoding="utf-8").lower()
        self.assertIn("sportapi.ai read-only sports api", sportapi_sql)
        self.assertIn("false", sportapi_sql)
        self.assertIn("no owner mapping", sportapi_sql)

    def test_naive_timestamps_fail_closed(self):
        rows = self.pair_rows(0)
        rows[0]["collected_at_utc"] = "2026-11-03T00:00:00"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])


if __name__ == "__main__":
    unittest.main()
