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

    def three_owner_rows(self, i=0, sport="NHL", **changes):
        return [
            self.row(i, "primary", sport=sport, **changes),
            self.row(i, "control", sport=sport, **changes),
            self.row(i, "third", sport=sport, **changes),
        ]

    def test_requires_three_independent_owners_and_exact_agreement(self):
        rows = self.three_owner_rows(0)
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 1)
        self.assertEqual(verified_history_rows(rows[:2], "NHL", "2026-12-01T00:00:00Z"), [])
        conflict = self.row(0, "third", score="4-2")
        self.assertEqual(verified_history_rows([rows[0], rows[1], conflict], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_sport_aliases_normalize_before_source_agreement(self):
        football_rows = self.three_owner_rows(0, sport="MAJOR_FOOTBALL")
        self.assertEqual(len(verified_history_rows(football_rows, "FOOTBALL", "2026-12-01T00:00:00Z")), 1)
        nfl_rows = self.three_owner_rows(0, sport="NFL")
        self.assertEqual(len(verified_history_rows(nfl_rows, "AMERICAN_FOOTBALL", "2026-12-01T00:00:00Z")), 1)

    def test_disabled_unlicensed_or_unverified_sources_cannot_corroborate(self):
        rows = self.three_owner_rows(0)
        for replacement in (
            self.row(0, "third", source_enabled=False),
            self.row(0, "third", source_rights_cleared=False),
            self.row(0, "third", rights_reviewed_at_utc=""),
            self.row(0, "third", rights_notes=""),
            self.row(0, "third", verification_basis=""),
            self.row(0, "third", upstream_owner_id=""),
        ):
            self.assertEqual(verified_history_rows([rows[0], rows[1], replacement], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_source_url_must_match_registered_source_host(self):
        rows = self.three_owner_rows(0)
        rows[2]["source_url"] = "https://unrelated.example/game/0"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_venue_is_optional_for_team_sports_but_tennis_surface_is_required(self):
        nfl_rows = self.three_owner_rows(0, sport="NFL", venue_or_surface="")
        self.assertEqual(len(verified_history_rows(nfl_rows, "NFL", "2026-12-01T00:00:00Z")), 1)
        tennis_rows = self.three_owner_rows(0, sport="TENNIS", venue_or_surface="")
        self.assertEqual(verified_history_rows(tennis_rows, "TENNIS", "2026-12-01T00:00:00Z"), [])

    def test_multiple_urls_from_one_owner_do_not_count_as_independent(self):
        rows = [
            self.row(0, "primary", source_id="source-a", source_url="https://a.example/game/0", base_url="https://a.example"),
            self.row(0, "primary", source_id="source-b", source_url="https://b.example/game/0", base_url="https://b.example"),
            self.row(0, "primary", source_id="source-c", source_url="https://c.example/game/0", base_url="https://c.example"),
        ]
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_three_owner_keys_with_only_two_upstream_owners_do_not_pass(self):
        primary = self.row(0, "primary", upstream_owner_id="upstream-a")
        alias = self.row(0, "control", upstream_owner_id="upstream-a")
        third = self.row(0, "third", upstream_owner_id="upstream-b")
        self.assertEqual(verified_history_rows([primary, alias, third], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_rejects_post_cutoff_and_prediction_eligible_rows(self):
        rows = self.three_owner_rows(0)
        rows[2]["collected_at_utc"] = "2026-12-02T00:00:00Z"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])
        rows = self.three_owner_rows(0)
        rows[2]["prediction_eligible"] = True
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_last20_window_and_no_imputation(self):
        rows = []
        for i in range(23):
            rows.extend(self.three_owner_rows(i))
        result = build_last20_entity_features(rows, "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 20)
        self.assertEqual(result["last_games"][0]["date"], "2026-11-04")
        self.assertEqual(result["last_games"][-1]["date"], "2026-11-23")
        self.assertEqual(result["score_sample_size"], 20)
        self.assertIsNone(result["data_warning"])

    def test_real_short_history_is_reported(self):
        result = build_last20_entity_features(self.three_owner_rows(0), "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        self.assertIsNotNone(result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_builds_last20_only_with_three_owners(self):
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
                "independent_owner_count": 3,
                "corroborating_sources": ["OpenFootball", "OpenLigaDB", "Independent Control"],
                "corroborating_upstream_owner_ids": ["owner-openfootball", "owner-openligadb", "owner-third"],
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
        self.assertEqual(result["verification_rule"], "three independent upstream owners")
        self.assertFalse(result["current_form_complete"])
        self.assertIn("2026/2027", result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_rejects_one_or_two_owners_and_post_cutoff(self):
        row = {
            "sport": "FOOTBALL", "competition": "Bundesliga", "season": "2025/2026",
            "match_date": "2026-11-01", "entity_type": "team",
            "entity_name": "FC Bayern München", "opponent_name": "Opponent",
            "result": "W", "score": "2-0", "independent_owner_count": 1,
            "corroborating_sources": ["OpenFootball"],
            "corroborating_upstream_owner_ids": ["owner-openfootball"],
            "latest_collected_at_utc": "2026-11-02T00:00:00Z",
            "canonical_event_key": "event-1", "canonical_entity_key": "bayern",
            "prediction_eligible": False,
        }
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["independent_owner_count"] = 2
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["independent_owner_count"] = 3
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB", "Independent Control"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb", "owner-third"]
        row["latest_collected_at_utc"] = "2026-12-02T00:00:00Z"
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

    def test_fresh_current_history_beats_stale_larger_baseline(self):
        raw = {"sample_size": 5, "last_games": [{"date": "2026-11-20"}]}
        stale_score = {"sample_size": 20, "last_games": [{"date": "2026-05-16"}]}
        self.assertIs(choose_freshest_verified_history(raw, stale_score), raw)
        fresh_score = {"sample_size": 20, "last_games": [{"date": "2026-11-21"}]}
        self.assertIs(choose_freshest_verified_history(raw, fresh_score), fresh_score)

    def test_rpc_migrations_expose_rights_and_three_owner_lineage(self):
        root = Path(__file__).resolve().parents[2]
        rpc_sql = (root / "supabase/migrations/20261207082400_mfq_read_research_bundle_source_enabled.sql").read_text(encoding="utf-8").lower()
        self.assertEqual(rpc_sql.count("s.enabled as source_enabled"), 2)
        self.assertEqual(rpc_sql.count("s.rights_cleared as source_rights_cleared"), 2)
        self.assertGreaterEqual(rpc_sql.count("s.rights_reviewed_at_utc"), 4)
        self.assertGreaterEqual(rpc_sql.count("s.rights_notes"), 4)
        self.assertEqual(rpc_sql.count("s.base_url"), 2)
        self.assertNotIn("s.owner_key", rpc_sql)
        self.assertIn("own.owner_key", rpc_sql)
        self.assertIn("verified_score_history", rpc_sql)
        self.assertIn("verified_entity_match_history_3source", rpc_sql)
        self.assertIn("set statement_timeout to '10s'", rpc_sql)
        self.assertIn("no_rights_cleared_owner_mapped_source_for_sport", rpc_sql)
        self.assertIn("if 'football' = any(v_sport_labels)", rpc_sql)

        access_sql = (root / "supabase/migrations/20261207082500_mfq_verified_score_history_invoker_access.sql").read_text(encoding="utf-8")
        self.assertEqual(access_sql.count("security_invoker = true"), 2)
        self.assertIn("GRANT SELECT ON mfq.verified_score_history TO anon", access_sql)
        self.assertIn("HAVING count(DISTINCT s.upstream_owner_id) >= 3", access_sql)
        self.assertIn("corroborating_upstream_owner_ids", access_sql)
        self.assertIn("JOIN mfq.source_owner_registry own", access_sql)
        self.assertIn("own.verification_basis", access_sql)
        self.assertIn("when 'bayern munich' then 'bayern munchen'", access_sql)
        self.assertIn("upper(h.result) AS result", access_sql)
        self.assertIn("h.score ~", access_sql)
        self.assertIn("h.score = (f.fact_value ->> 'home_score')", access_sql)
        self.assertIn("h.score = (f.fact_value ->> 'away_score')", access_sql)
        self.assertNotIn("event_parts.parts", access_sql)

        history_sql = (root / "supabase/migrations/20261207082300_mfq_verified_entity_match_history_3source.sql").read_text(encoding="utf-8")
        self.assertIn("having count(distinct s.upstream_owner_id) >= 3", history_sql)
        self.assertIn("s.rights_cleared is true", history_sql)

        gate_sql = (root / "supabase/migrations/20261207082550_mfq_archive_three_owner_gate.sql").read_text(encoding="utf-8")
        self.assertIn("p_min_distinct_owners NOT IN (1, 3)", gate_sql)
        self.assertIn("count(DISTINCT upstream_owner_id)", gate_sql)
        self.assertIn("'upstream_owner_id', upstream_owner_id", gate_sql)

        archive_sql = (root / "supabase/migrations/20261207082600_mfq_archive_validate_sources_action.sql").read_text(encoding="utf-8")
        self.assertRegex(archive_sql, r"v_prediction_time,\s*3,")
        self.assertRegex(archive_sql, r"v_settled,\s*3,")
        self.assertIn("v_prediction_time, 1, v_sport, ARRAY['odds']", archive_sql)
        self.assertIn("source->>'upstream_owner_id'", archive_sql)
        self.assertIn("prediction archival is disabled until calibration is independently audited and approved", archive_sql)

        client_sql = (root / "research/match-factor-quantum/read_only_research_rpc.py").read_text(encoding="utf-8")
        self.assertIn("corroborating_upstream_owner_ids", client_sql)
        self.assertIn("owner_count < 3", client_sql)
        self.assertIn("verified_3source_research_only", client_sql)
        self.assertIn("rights_reviewed_at_utc", client_sql)
        self.assertNotIn("1+1", client_sql)

        edge_sql = (root / "supabase/functions/mfq-archive/index.ts").read_text(encoding="utf-8")
        self.assertEqual(edge_sql.count("sourceEvidence(payload.data_sources, 3,"), 3)
        self.assertNotIn("sourceEvidence(payload.data_sources, 2,", edge_sql)

    def test_naive_timestamps_fail_closed(self):
        rows = self.three_owner_rows(0)
        rows[0]["collected_at_utc"] = "2026-11-03T00:00:00"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])


if __name__ == "__main__":
    unittest.main()
