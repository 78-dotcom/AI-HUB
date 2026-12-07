import unittest
from datetime import date, datetime, timedelta, timezone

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
            "source_role": "primary" if owner == "primary" else "control" if owner == "control" else "unknown",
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
            self.row(i, "primary", sport=sport, **changes),
            self.row(i, "control", sport=sport, **changes),
        ]

    def test_requires_exactly_two_independent_owners_and_exact_agreement(self):
        rows = self.pair_rows(0)
        self.assertEqual(len(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z")), 1)
        conflict = self.row(0, "control", score="4-2")
        self.assertEqual(verified_history_rows([rows[0], conflict], "NHL", "2026-12-01T00:00:00Z"), [])
        # A third unassigned candidate is ignored; the designated 1+1 pair remains sufficient.
        third = self.row(0, "third")
        verified = verified_history_rows([*rows, third], "NHL", "2026-12-01T00:00:00Z")
        self.assertEqual(len(verified), 1)
        self.assertEqual(verified[0]["independent_owner_count"], 2)
        self.assertEqual(verified[0]["corroborating_source_ids"], ["source-control", "source-primary"])
        self.assertEqual(verified[0]["corroborating_upstream_owner_ids"], ["upstream-control", "upstream-primary"])

    def test_cross_checked_label_alone_never_replaces_second_source_record(self):
        single = self.row(0, "primary", quality_status="cross_checked")
        self.assertEqual(verified_history_rows([single], "NHL", "2026-12-01T00:00:00Z"), [])

    def test_requires_exactly_one_primary_and_one_control_role(self):
        rows = self.pair_rows(0)
        rows[0]["source_role"] = "control"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])
        rows = self.pair_rows(0)
        rows[1]["source_role"] = "unreviewed"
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
        ]
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])

    def test_three_owner_keys_with_only_two_upstream_owners_do_not_pass(self):
        primary = self.row(0, "primary", upstream_owner_id="upstream-a")
        alias = self.row(0, "control", upstream_owner_id="upstream-a")
        third = self.row(0, "third", upstream_owner_id="upstream-b")
        self.assertEqual(verified_history_rows([primary, alias, third], "NHL", "2026-12-01T00:00:00Z"), [])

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

    def test_real_short_history_is_reported(self):
        result = build_last20_entity_features(self.pair_rows(0), "NHL", "Team A", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        self.assertIsNotNone(result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_builds_last20_only_with_two_owners(self):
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
                "corroborating_upstream_owner_ids": ["owner-openfootball", "owner-openligadb"],
                "corroborating_owner_keys": ["openfootball_project", "openligadb_project"],
                "corroborating_source_ids": ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"],
                "corroborating_source_roles": ["primary", "control"],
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
        self.assertEqual(result["verification_rule"], "exactly two independent upstream owners (1+1)")
        self.assertFalse(result["current_form_complete"])
        self.assertIn("2026/2027", result["data_warning"])
        self.assertFalse(result["prediction_eligible"])

    def test_verified_score_history_requires_exact_1plus1_and_rejects_post_cutoff(self):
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
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project"]
        row["corroborating_source_ids"] = ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"]
        row["corroborating_source_roles"] = ["primary", "control"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 1)
        row["independent_owner_count"] = 3
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB", "Independent Control"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb", "owner-third"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project", "third"]
        row["corroborating_source_ids"] = ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9", "third-source"]
        row["corroborating_source_roles"] = ["primary", "control", "unknown"]
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)
        row["independent_owner_count"] = 2
        row["corroborating_sources"] = ["OpenFootball", "OpenLigaDB"]
        row["corroborating_upstream_owner_ids"] = ["owner-openfootball", "owner-openligadb"]
        row["corroborating_owner_keys"] = ["openfootball_project", "openligadb_project"]
        row["corroborating_source_ids"] = ["beeabad2-f90b-4507-ab6a-53a9ff801f3e", "3e3d66d5-4889-4202-86ed-5f12d73356d9"]
        row["corroborating_source_roles"] = ["primary", "control"]
        row["latest_collected_at_utc"] = "2026-12-02T00:00:00Z"
        result = build_last20_verified_score_features([row], "FOOTBALL", "Bayern Munich", "2026-12-01T00:00:00Z")
        self.assertEqual(result["sample_size"], 0)

    def test_fresh_current_history_beats_stale_larger_baseline(self):
        raw = {"sample_size": 5, "last_games": [{"date": "2026-11-20"}]}
        stale_score = {"sample_size": 20, "last_games": [{"date": "2026-05-16"}]}
        self.assertIs(choose_freshest_verified_history(raw, stale_score), raw)
        fresh_score = {"sample_size": 20, "last_games": [{"date": "2026-11-21"}]}
        self.assertIs(choose_freshest_verified_history(raw, fresh_score), fresh_score)

    def test_naive_timestamps_fail_closed(self):
        rows = self.pair_rows(0)
        rows[0]["collected_at_utc"] = "2026-11-03T00:00:00"
        self.assertEqual(verified_history_rows(rows, "NHL", "2026-12-01T00:00:00Z"), [])


if __name__ == "__main__":
    unittest.main()
