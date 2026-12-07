"""Versioned primary/control roles for rights-cleared MFQ source pairs.

Only explicitly reviewed source IDs are mapped per sport. Unknown sources fail
closed; reliability tiers, display names and cross-sport source reuse are never
used to infer roles.
"""

SOURCE_ROLE_BY_SPORT_AND_ID = {
    "FOOTBALL": {
        # Primary: OpenFootball public-domain historical results.
        "beeabad2-f90b-4507-ab6a-53a9ff801f3e": "primary",
        "3180465d-c3da-4b1f-9097-6443564cce83": "primary",
        # Independent control: OpenLigaDB community-entered match results.
        "3e3d66d5-4889-4202-86ed-5f12d73356d9": "control",
    },
}


def source_role(source_id, sport):
    """Return a reviewed role for this sport/source ID pair, else None."""
    sport_key = str(sport or "").strip().upper()
    source_key = str(source_id or "").strip()
    return SOURCE_ROLE_BY_SPORT_AND_ID.get(sport_key, {}).get(source_key)


def exact_primary_control(source_ids, sport):
    """True only for two unique, explicitly mapped IDs: one primary + one control."""
    if not isinstance(source_ids, (list, tuple)) or len(source_ids) != 2:
        return False
    ids = [str(value or "").strip() for value in source_ids]
    if not all(ids) or len(set(ids)) != 2:
        return False
    roles = [source_role(value, sport) for value in ids]
    return roles.count("primary") == 1 and roles.count("control") == 1
