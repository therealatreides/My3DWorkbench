"""Unit tests for the pure CSV import parser (my3d_workbench.filament_csv).

Zero dependencies, no Flask app, no DB — the parser is tested on plain text,
which is exactly the point of extracting it from the route: the behavior can
now be asserted without spinning up the whole application.

Naming follows the project convention: numbered ``test_NN_name`` functions.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir)))

from my3d_workbench import fields                # noqa: E402
from my3d_workbench import filament_csv as fc    # noqa: E402
from my3d_workbench.errors import APIError       # noqa: E402


def _parse(text):
    """parse_csv(text) -> (data_rows, colmap) for a well-formed header."""
    data_rows, colmap, unknown = fc.parse_csv(text)
    assert not unknown, unknown
    return data_rows, colmap


# --- fields.py ----------------------------------------------------------------

def test_01_web_link_re_only_http_s():
    for ok in ("https://example.com", "http://a.b/c?a=1", "hTTpS://mixed.case"):
        assert fields.WEB_LINK_RE.match(ok), ok
    for bad in ("javascript:alert(1)", "data:text/html,hi", "vbscript:x",
                "ftp://files", "//host/path", "/relative", "example.com", ""):
        assert not fields.WEB_LINK_RE.match(bad), bad


def test_02_hex_color_re_shapes_and_normalize():
    for ok in ("1a2b3c", "#1a2b3c", "ABCDEF", "#abcdef"):
        assert fields.HEX_COLOR_RE.match(ok), ok
    for bad in ("abc", "#abcd", "#1a2b3", "gggggg", "1a2b3c#", "#", "", " #1a2b3c"):
        assert not fields.HEX_COLOR_RE.match(bad), repr(bad)
    assert fields.normalize_hex("AbC123") == "#abc123"
    assert fields.normalize_hex("#a1b2C3") == "#a1b2c3"


def test_03_iso_date_re_shape_only():
    for ok in ("2026-07-16", "1999-12-31"):
        assert fields.ISO_DATE_RE.match(ok), ok
    for bad in ("2026/07/16", "16-07-2026", "2026-7-1", "2026-07-16T00:00", ""):
        assert not fields.ISO_DATE_RE.match(bad), repr(bad)


# --- clean_number -------------------------------------------------------------

def test_10_clean_number_plain_and_currency():
    assert fc.clean_number("15") == 15.0
    assert fc.clean_number("$20.00") == 20.0
    assert fc.clean_number(" 42 ") == 42.0
    assert fc.clean_number("1,234") == 1234.0
    assert fc.clean_number("1,234.56") == 1234.56
    assert fc.clean_number("1e5") == 100000.0


def test_11_clean_number_unit_suffixes_and_garbage():
    # Unit suffixes / stray letters after the number: tolerable.
    assert fc.clean_number("250g") == 250.0
    assert fc.clean_number("60 deg C") == 60.0
    # The documented letter-stripping fallback: '20,oo' -> 20, '1e' -> 1.
    assert fc.clean_number("20,oo") == 20.0
    assert fc.clean_number("1e") == 1.0
    # No digits at all / non-finite: rejected.
    for bad in ("", "abc", "NaN", "inf", "Infinity", "--5", "..", "+.", "-+5"):
        assert fc.clean_number(bad) is None, repr(bad)


# --- parse_csv (whole-file) ---------------------------------------------------

def test_20_header_alias_flexibility():
    text = ("Color,Material,Manufacturer,Weight (g),Price\n"
            "Cobalt,PLA,Bob,1000,20\n")
    data_rows, colmap = _parse(text)
    expected = {"color_name", "type", "brand", "spool_weight_g", "cost_per_spool"}
    assert expected <= set(colmap), colmap
    assert len(data_rows) == 1


def test_21_header_parenthesized_units_and_punctuation():
    for header in ("Spool Weight (g)", "spool_weight_g", "SPOOL-WEIGHT"):
        text = f"Color,Type,{header},Cost per spool\nC,PLA,1000,20\n"
        _parse(text)  # colmap keys must all resolve


def test_22_empty_file_and_header_only():
    for text in ("", "   \n  \n", "Color,Type\n"):
        try:
            fc.parse_csv(text)
        except APIError as err:
            assert err.status == 400
        else:
            raise AssertionError(f"expected APIError for {text!r}")


def test_23_missing_required_columns_reports_each():
    # Only 'type' present: color_name, spool_weight_g and cost_per_spool all
    # missing, and the message must name all of them.
    try:
        fc.parse_csv("Type\nPLA\n")
    except APIError as err:
        for label in ("color name", "spool weight (g)", "cost per spool"):
            assert label in err.args[0], (label, err.args[0])
    else:
        raise AssertionError("expected APIError for missing columns")
    # The happy case: exactly the four required columns, no optional ones.
    text = "Color,Type,Spool weight (g),Cost per spool\nC,PLA,1000,20\n"
    data_rows, colmap = _parse(text)
    assert set(colmap) == {"color_name", "type", "spool_weight_g", "cost_per_spool"}


def test_24_unknown_columns_are_reported_not_fatal():
    data_rows, colmap, unknown = fc.parse_csv(
        "Color,Type,Spool weight (g),Cost per spool,Mystery col\nC,PLA,1000,20,?!?\n")
    assert unknown == ["Mystery col"]
    assert "mystery" not in str(set(colmap))
    assert len(data_rows) == 1


def test_25_row_cap_rejects_large_files():
    header = "Color,Type,Spool weight (g),Cost per spool\n"
    rows = header + "".join(f"C{i},PLA,100,10\n" for i in range(fc.MAX_ROWS + 1))
    try:
        fc.parse_csv(rows)
    except APIError as err:
        assert err.status == 400
        assert str(fc.MAX_ROWS) in err.args[0]
    else:
        raise AssertionError("expected APIError past the row cap")
    # Just under the cap passes.
    rows = header + "".join(f"C{i},PLA,100,10\n" for i in range(fc.MAX_ROWS))
    data_rows, _ = _parse(rows)
    assert len(data_rows) == fc.MAX_ROWS


def test_26_delimiter_sniffing_comma_semicolon_tab_pipe():
    for delim, header in ((",", "Color,Type,Weight,Cost\nC,PLA,1000,20\n"),
                          (";", "Color;Type;Weight;Cost\nC;PLA;1000;20\n"),
                          ("\t", "Color\tType\tWeight\tCost\nC\tPLA\t1000\t20\n"),
                          ("|", "Color|Type|Weight|Cost\nC|PLA|1000|20\n")):
        # Header aliases: Weight->spool_weight_g, Cost->cost_per_spool.
        data_rows, colmap = _parse(header)
        assert set(colmap) >= {"color_name", "type", "spool_weight_g", "cost_per_spool"}
        vals, err = fc.parse_row(data_rows[0], colmap)
        assert err is None, err
        assert vals["spool_weight_g"] == 1000


def test_27_blank_rows_are_ignored():
    text = "Color,Type,Weight,Cost\n\nC,PLA,1000,20\n   \n"
    data_rows, _ = _parse(text)
    assert len(data_rows) == 1


# --- parse_row (per-row) ------------------------------------------------------

def test_30_full_row_round_trips():
    text = ("Color,Type,Brand,Spool weight (g),Cost per spool,Stock (g),"
            "Purchase link,Hex color,Bed temp (C),Nozzle temp (C),Notes\n"
            "Cobalt,pla,Samples,1000,20.50,875,https://shop.example/spool,"
            "0057B7,60,210,primes well\n")
    data_rows, colmap = _parse(text)
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None, err
    assert vals == {"color_name": "Cobalt", "type": "pla", "brand": "Samples",
                    "purchase_link": "https://shop.example/spool",
                    "spool_weight_g": 1000, "cost_per_spool": 20.50,
                    "current_stock_g": 875.0, "notes": "primes well",
                    "hex_color": "#0057b7", "bed_temp_c": 60.0,
                    "nozzle_temp_c": 210.0}


def test_31_missing_required_values_skip_not_raise():
    data_rows, colmap = _parse("Color,Type,Weight,Cost\n,,1000,\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert vals is None and err
    # parse_row reports the FIRST failing check — the required color name.
    assert "color name" in err, err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nCopper,,1000,\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert vals is None and "type" in err, err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nCopper,PLA,,\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert vals is None and "spool weight (g)" in err, err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nCopper,PLA,1000,\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert vals is None and "cost per spool" in err, err


def test_32_material_spelling_is_preserved_for_lookup():
    data_rows, colmap = _parse("Name,Material,Weight,Cost\nCopper,cU rY,100,20\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None, err
    assert vals["type"] == "cU rY"


def test_41_export_round_trips_through_the_importer():
    stored = [{"color_name": "Cobalt, \"Blue\"", "type": "PLA", "brand": "Sample Spools",
               "spool_weight_g": 1000, "cost_per_spool": 20.5, "current_stock_g": 875.0,
               "purchase_link": "https://shop.example/spool", "hex_color": "#0057b7",
               "bed_temp_c": 60.0, "nozzle_temp_c": 210.0, "notes": "primes\nwell"},
              {"color_name": "Sail", "type": "ASA", "brand": "", "spool_weight_g": 750,
               "cost_per_spool": 1e12, "current_stock_g": 0.0, "purchase_link": "",
               "hex_color": "", "bed_temp_c": 0.0, "nozzle_temp_c": 0.0, "notes": ""}]
    text = fc.export_csv(stored)
    assert text.splitlines()[0].startswith("Color,Type,Brand,Spool weight (g)")
    assert "1e+" not in text.lower() and ",,," in text      # plain decimals; 0 temps blank
    data_rows, colmap = _parse(text)
    parsed = [fc.parse_row(row, colmap) for row in data_rows]
    assert [err for _vals, err in parsed] == [None, None]
    assert [vals for vals, _err in parsed] == stored


def test_42_export_neutralizes_spreadsheet_formulas():
    base = {"type": "PLA", "brand": "", "spool_weight_g": 1, "cost_per_spool": 0,
            "current_stock_g": 0, "purchase_link": "", "hex_color": "", "bed_temp_c": 0,
            "nozzle_temp_c": 0, "notes": ""}
    rows = [dict(base, color_name=v) for v in ("=1+1", "+SUM(A1)", "-2+3", "@cmd", "Normal")]
    cells = [line.split(",")[0] for line in fc.export_csv(rows).splitlines()[1:]]
    assert cells == ["'=1+1", "'+SUM(A1)", "'-2+3", "'@cmd", "Normal"]


def test_33_bad_numbers_and_out_of_range_get_specific_reasons():
    data_rows, colmap = _parse("Color,Type,Weight,Cost\nC,PLA,abc,20\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "must be a number" in err and "abc" in err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nC,PLA,0.5,20\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "at least 1" in err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nC,PLA,1000,-5\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "at least 0" in err

    data_rows, colmap = _parse("Color,Type,Weight,Cost\nC,PLA,1,99999999999999\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "too large" in err


def test_34_temp_fields_capped_like_the_json_api():
    data_rows, colmap = _parse(
        "Color,Type,Weight,Cost,Bed,Nozzle\nC,PLA,1000,20,1100,300\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "1100" in err or "max 1000" in str(err)

    data_rows, colmap = _parse(
        "Color,Type,Weight,Cost,Bed,Nozzle\nC,PLA,1000,20,99,300\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None
    assert vals["bed_temp_c"] == 99.0 and vals["nozzle_temp_c"] == 300.0


def test_35_hex_color_valid_and_invalid():
    data_rows, colmap = _parse("Color,Type,Weight,Cost,Hex\nC,PLA,1000,20,AbC123\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None and vals["hex_color"] == "#abc123"

    for junk in ("abc", "#1a2b3", "blue", "gggggg"):
        data_rows, colmap = _parse("Color,Type,Weight,Cost,Hex\nC,PLA,1000,20,%s\n" % junk)
        _vals, err = fc.parse_row(data_rows[0], colmap)
        assert _vals is None and "hex" in err, (junk, err)


def test_36_purchase_link_scheme_enforced_at_the_boundary():
    for bad in ("javascript:alert(1)", "example.com", "vbscript:x", "ftp://f"):
        data_rows, colmap = _parse(
            "Color,Type,Weight,Cost,Link\nC,PLA,1000,20,%s\n" % bad)
        _vals, err = fc.parse_row(data_rows[0], colmap)
        assert _vals is None and "http(s)://" in err, (bad, err)
    data_rows, colmap = _parse(
        "Color,Type,Weight,Cost,Link\nC,PLA,1000,20,https://ok.example/s\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None and vals["purchase_link"] == "https://ok.example/s"


def test_37_text_length_caps_produce_skip_reasons():
    long_color = "x" * (fc.MAX_LEN["color_name"] + 1)
    data_rows, colmap = _parse(f"Color,Type,Weight,Cost\n{long_color},PLA,1000,20\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "100 characters" in err

    long_notes = "n" * (fc.MAX_LEN["notes"] + 1)
    data_rows, colmap = _parse(f"Color,Type,Weight,Cost,Notes\nC,PLA,1000,20,{long_notes}\n")
    _vals, err = fc.parse_row(data_rows[0], colmap)
    assert _vals is None and "2000 characters" in err

    # At the cap exactly: accepted.
    ok_color = "y" * fc.MAX_LEN["color_name"]
    data_rows, colmap = _parse(f"Color,Type,Weight,Cost\n{ok_color},PLA,1000,20\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None


def test_38_optional_columns_absent_means_defaults_not_errors():
    data_rows, colmap = _parse("Color,Type,Weight,Cost\nSolo,ABS,750,15.5\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert err is None
    assert vals["brand"] == ""
    assert vals["purchase_link"] == ""
    assert vals["current_stock_g"] == 0.0
    assert vals["hex_color"] == ""
    assert vals["bed_temp_c"] == 0.0 and vals["nozzle_temp_c"] == 0.0
    assert vals["notes"] == ""


def test_39_row_cells_can_be_shorter_than_the_header():
    # Truncated physical row (fewer cells than columns): absent cells read as
    # '' and therefore hit the required-field checks, not an IndexError.
    data_rows, colmap = _parse("Color,Type,Weight,Cost\nOnlyOne\n")
    vals, err = fc.parse_row(data_rows[0], colmap)
    assert vals is None and err


def test_40_shared_regexes_are_single_sourced():
    # The CSV importer and the JSON field accessors must never diverge: both
    # take their shapes from .fields (api_helpers re-exports the same objects).
    import my3d_workbench.api_helpers as helpers
    assert helpers.WEB_LINK_RE is fc.WEB_LINK_RE
    assert helpers.HEX_COLOR_RE is fc.HEX_COLOR_RE
    assert helpers.ISO_DATE_RE is fields.ISO_DATE_RE
