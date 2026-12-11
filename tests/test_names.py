"""Unit tests for the pure name comparison rules (my3d_workbench.names)."""
import os
import sys
import unicodedata

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))

from my3d_workbench import names    # noqa: E402


def test_01_display_name_trims_collapses_and_composes():
    assert names.display_name("  Cobalt \t  Blue\u00a0Pro ") == "Cobalt Blue Pro"
    assert names.display_name(None) == "" and names.display_name("   ") == ""
    assert names.display_name("Cafe\u0301") == "Caf\u00e9"                  # e + combining accent
    assert names.display_name("Pla\u200bs\ufeffti\u00adc") == "Plastic"    # invisible characters
    assert names.display_name("ZWJ\u200dkeep") == "ZWJ\u200dkeep"           # joiners can carry meaning


def test_02_match_key_treats_lookalikes_as_one_name():
    same = ["PLA", "pla", " PLA ", "\uff30\uff2c\uff21", "P\u200bLA"]       # full-width, invisible
    assert {names.match_key(v) for v in same} == {"pla"}
    assert names.match_key("Caf\u00e9") == names.match_key("Cafe\u0301") == names.match_key("CAF\u00c9")
    assert names.match_key("Stra\u00dfe") == names.match_key("STRASSE")
    assert names.match_key("\ufb01lament") == names.match_key("filament")     # fi ligature


def test_03_match_key_keeps_real_differences():
    assert names.match_key("PLA") != names.match_key("PLA+")
    assert names.match_key("PLA-CF") != names.match_key("PLA CF")
    assert names.match_key("Blue 2") != names.match_key("Blue")
    assert names.match_key("") == names.match_key(None) == names.match_key("\u200b")
    assert unicodedata.is_normalized("NFC", names.display_name("A\u030a"))
