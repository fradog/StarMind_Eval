"""Tests for starmind/appmodel.py (logic behind the Streamlit app).
They need no Streamlit."""

import json
from dataclasses import fields

import pytest

from starmind import appmodel
from starmind.assumptions import GROUP_ORDER, Assumptions


def defaults_dict():
    return Assumptions().to_dict()


def test_one_spec_per_assumption():
    specs = appmodel.input_specs()
    assert sorted(s.name for s in specs) == sorted(f.name for f in fields(Assumptions))


def test_specs_follow_group_order_and_carry_metadata():
    specs = appmodel.input_specs()
    idx = [GROUP_ORDER.index(s.group) for s in specs]
    assert idx == sorted(idx)
    s = next(x for x in specs if x.name == "power_w")
    assert s.units == "W" and s.default == 250000.0 and "Source and notes" in s.help


def test_defaults_lie_inside_their_own_bounds():
    for s in appmodel.input_specs():
        if s.min_value is not None:
            assert s.default >= s.min_value, s.name
        if s.max_value is not None:
            assert s.default <= s.max_value, s.name


def test_int_fields_get_step_one_and_floats_scale_with_value():
    specs = {s.name: s for s in appmodel.input_specs()}
    assert specs["steps"].is_int and specs["steps"].step == 1
    assert appmodel.step_for(250000.0, False) == 10000.0
    assert appmodel.step_for(0.9, False) == pytest.approx(0.01)
    assert appmodel.step_for(0.0, False) == 0.1


def test_changed_lists_only_differences():
    v = defaults_dict()
    assert appmodel.changed(v) == {}
    v["emissivity"] = 0.8
    assert appmodel.changed(v) == {"emissivity": 0.8}


def test_build_accepts_good_values_and_rejects_bad_ones():
    v = defaults_dict()
    v["emissivity"] = 0.8
    a, err = appmodel.build(v)
    assert err is None and a.emissivity == 0.8
    v["aerosol_layer_top_km"] = 10.0
    a, err = appmodel.build(v)
    assert a is None and "aerosol_layer_top_km" in err
    v = defaults_dict()
    v["emissivity"] = -1.0
    a, err = appmodel.build(v)
    assert a is None and err


def test_config_json_round_trips_through_assumptions(tmp_path):
    v = defaults_dict()
    v["rad_area_m2"] = 100.0
    text = appmodel.config_json(v)
    assert json.loads(text) == {"rad_area_m2": 100.0}
    path = tmp_path / "c.json"
    path.write_text(text)
    assert Assumptions.from_json(path).rad_area_m2 == 100.0


def test_comparison_rows_at_defaults_show_no_change():
    rows = appmodel.comparison_rows(Assumptions())
    assert rows
    for _, items in rows:
        for _, yours, default, differs in items:
            assert yours == default and not differs


def test_comparison_rows_flag_only_what_moved():
    mine = Assumptions().with_overrides(rad_area_m2=100.0)
    flat = {lbl: (y, d, diff) for _, items in appmodel.comparison_rows(mine)
            for lbl, y, d, diff in items}
    assert flat["Margin at the average load"] == ("-30.4 K", "+6.9 K", True)
    assert not any(diff for lbl, (_, _, diff) in flat.items()
                   if "capacity factor" in lbl.lower())
