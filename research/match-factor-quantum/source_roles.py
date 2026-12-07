"""Versioned primary/control roles for rights-cleared MFQ source pairs.

Only explicitly reviewed source IDs are mapped. Unknown sources fail closed;
reliability tiers and display names are never used to infer roles.
"""

SOURCE_ROLE_BY_ID = {
    # Primary: OpenFootball public-domain historical results.
    "beeabad2-f90b-4507-ab6a-53a9ff801f3e": "primary",
    "3180465d-c3da-4b1f-9097-6443564cce83": "primary",
    # Independent control: OpenLigaDB community-entered match results.
    "3e3d66d5-4889-4202-86ed-5f12d73356d9": "control",
}


def source_role(source_id):
    """Return a reviewed role for a registry source ID, else None."""
    return SOURCE_ROLE_BY_ID.get(str(source_id or "").strip())


def exact_primary_control(source_ids):
    """True only for two unique, explicitly mapped IDs: one primary + one control."""
    if not isinstance(source_ids, (list, tuple)) or len(source_ids) != 2:
        return False
    ids = [str(value or "").strip() for value in source_ids]
    if not all(ids) or len(set(ids)) != 2:
        return False
    roles = [source_role(value) for value in ids]
    return roles.count("primary") == 1 and roles.count("control") == 1
