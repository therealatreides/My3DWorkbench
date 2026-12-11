"""Shared field contracts (pure — no Flask, no DB).

Stored-field validation shapes that more than one boundary needs: the JSON /
form field accessors (``api_helpers``) AND the CSV importer (``filament_csv``)
must agree, so the single source of truth lives here rather than in the
Flask-importing helper module.
"""
import re

# Stored web-link fields (filament purchase links) are rendered straight into
# an ``href`` in the UI — only plain http(s) links are acceptable there, so
# ``javascript:`` / ``data:`` / ``vbscript:`` co. are rejected at the boundary
# (a stored script-scheme link is a stored-XSS vector once someone clicks it).
WEB_LINK_RE = re.compile(r"^https?://", re.IGNORECASE)

# Stored hex colors are rendered straight into a CSS ``background`` value in
# the UI, so the only shapes a stored value may mean are: six hex digits,
# optionally preceded with '#'. Three-digit values ('abc') and non-hex junk
# ('zzz') are ambiguous or meaningless — both are rejected at the boundary
# rather than stored.
HEX_COLOR_RE = re.compile(r"^#?[0-9a-fA-F]{6}$")

# Dates are stored in SQLite's textual convention, 'YYYY-MM-DD' (the same form
# <input type="date"> sends), so a stored value is always sortable and the
# shape is what it looks like. Anything else — a different order, a time,
# a non-calendar date like Feb 30 — is rejected at the boundary, and we
# never re-interpret the user's date.
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def normalize_hex(text):
    """Normalize a valid hex color to its stored form '#rrggbb'.

    The '#' prefix and letter case are cosmetic — the semantic color never
    changes."""
    return "#" + text.lstrip("#").lower()
