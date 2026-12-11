"""Unit tests for the pure duplicate grouping (my3d_workbench.filament_duplicates)."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))

from my3d_workbench import filament_duplicates as fd    # noqa: E402


def _row(id, brand, color, type="PLA"):
    return {"id": id, "brand": brand, "color_name": color, "type": type}


def test_01_key_ignores_case_and_whitespace_only():
    assert fd.duplicate_key(_row(1, " Acme  Co ", "Cobalt\tBlue")) == ("acme co", "cobalt blue", "pla")
    assert fd.duplicate_key(_row(1, "Acme", "Blue")) != fd.duplicate_key(_row(2, "Acme", "Blue", "PETG"))
    assert fd.duplicate_key(_row(1, "", "Blue")) != fd.duplicate_key(_row(2, "Acme", "Blue"))
    assert fd.duplicate_key(_row(1, None, "Straße")) == fd.duplicate_key(_row(2, "", "STRASSE"))


def test_02_groups_need_two_rows_and_are_stable():
    rows = [_row(5, "B", "Red"), _row(2, "A", "Blue"), _row(1, "a", "blue"), _row(9, "B", "Green"),
            _row(3, "A", "BLUE"), _row(4, "B", "red")]
    groups = [[r["id"] for r in g] for g in fd.group_duplicates(rows)]
    assert groups == [[1, 2, 3], [4, 5]]
    assert fd.group_duplicates([]) == []
