"""Versioned primary/control roles for reviewed MFQ source pairs.

Only explicitly reviewed sport/source/owner tuples are mapped. Unknown sources
fail closed; reliability tiers, display names and cross-sport source reuse are
never used to infer roles.
"""

SOURCE_REGISTRY_BY_SPORT_AND_ID = {
    "FOOTBALL": {
        # Primary: OpenFootball public-domain historical results.
        "beeabad2-f90b-4507-ab6a-53a9ff801f3e": {
            "role": "primary",
            "upstream_owner_id": "374cea6d-db35-42c3-9e93-af7ca5da1b1a",
            "owner_key": "openfootball_project",
        },
        "3180465d-c3da-4b1f-9097-6443564cce83": {
            "role": "primary",
            "upstream_owner_id": "374cea6d-db35-42c3-9e93-af7ca5da1b1a",
            "owner_key": "openfootball_project",
        },
        # Independent control: OpenLigaDB community-entered match results.
        "3e3d66d5-4889-4202-86ed-5f12d73356d9": {
            "role": "control",
            "upstream_owner_id": "bed812f4-93c5-4ec0-9de1-a9bbbf1e0cb3",
            "owner_key": "openligadb_project",
        },
    },
}


def source_role(source_id, sport, upstream_owner_id=None):
    """Return a reviewed role only when sport and upstream owner also match."""
    sport_key = str(sport or "").strip().upper()
    source_key = str(source_id or "").strip()
    entry = SOURCE_REGISTRY_BY_SPORT_AND_ID.get(sport_key, {}).get(source_key)
    if not entry:
        return None
    if upstream_owner_id is not None and str(upstream_owner_id).strip() != entry["upstream_owner_id"]:
        return None
    return entry["role"]


def exact_primary_control(source_ids, sport, owner_ids=None, owner_keys=None):
    """True only for two unique, explicitly mapped primary/control source tuples."""
    if not isinstance(source_ids, (list, tuple)) or len(source_ids) != 2:
        return False
    ids = [str(value or "").strip() for value in source_ids]
    if not all(ids) or len(set(ids)) != 2:
        return False
    registry = SOURCE_REGISTRY_BY_SPORT_AND_ID.get(str(sport or "").strip().upper(), {})
    entries = [registry.get(source_id) for source_id in ids]
    if any(entry is None for entry in entries):
        return False
    roles = [entry["role"] for entry in entries]
    if roles.count("primary") != 1 or roles.count("control") != 1:
        return False
    if owner_ids is not None:
        actual = {str(value or "").strip() for value in owner_ids if str(value or "").strip()}
        expected = {entry["upstream_owner_id"] for entry in entries}
        if actual != expected:
            return False
    if owner_keys is not None:
        actual = {str(value or "").strip() for value in owner_keys if str(value or "").strip()}
        expected = {entry["owner_key"] for entry in entries}
        if actual != expected:
            return False
    return True
