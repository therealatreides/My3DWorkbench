"""Duplicate detection for filament rows (pure - no Flask, no DB).

Two spools are duplicates when their brand, color name and type match after
trimming, collapsing repeated whitespace and ignoring case. A blank brand only
matches another blank brand. Everything else (cost, stock, hex, notes) is
deliberately ignored: those are what a person compares when choosing which
copy to keep.
"""


from .names import match_key


def duplicate_key(row):
    """Identity of a spool: (brand, color, type) compared with names.match_key."""
    return (match_key(row["brand"]), match_key(row["color_name"]), match_key(row["type"]))


def group_duplicates(rows):
    """Groups of two or more rows sharing a duplicate_key.

    Groups are ordered by key and the rows inside a group by id (oldest
    first), so the result is stable between calls.
    """
    groups = {}
    for row in rows:
        groups.setdefault(duplicate_key(row), []).append(row)
    found = [sorted(group, key=lambda r: r["id"])
             for group in groups.values() if len(group) > 1]
    return sorted(found, key=lambda group: duplicate_key(group[0]))
