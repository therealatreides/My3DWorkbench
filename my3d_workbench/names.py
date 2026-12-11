"""Single source of truth for comparing user-typed names (pure - no Flask, no DB).

``display_name`` is what gets stored and shown; ``match_key`` is what decides
whether two names are "the same". Used by the brand/type lookup tables, the
duplicate-spool finder and the model-name check, so they can never disagree.
"""
import unicodedata

# Characters with no visible width: they make two identical-looking names differ.
_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u2060\ufeff\u00ad"))


def display_name(value):
    """Trim, drop invisible characters, collapse whitespace, compose accents (NFC)."""
    text = unicodedata.normalize("NFC", str(value or "")).translate(_INVISIBLE)
    return " ".join(text.split())


def match_key(value):
    """Case-, accent-encoding- and width-insensitive identity of a name.

    NFKC folds "é" typed two ways, full-width letters and ligatures into one
    form; casefold then ignores capitalization (ß matches SS).
    """
    return unicodedata.normalize("NFKC", display_name(value)).casefold()
