"""
Tests for starmind/sensitivity.py (the junction-temperature analysis).

The analysis rests on a few simple relationships, which these tests check:
- junction temperature = radiator temperature + drop
- the "break-even" values really are break-even (margin is ~zero there)
- more radiator / emissivity helps, more heat load hurts
"""

import math

import pytest

from starmind.assumptions import ThermalAssumptions
from starmind.sensitivity import (
    breakeven_area_m2,
    junction_limit_table,
    junction_margin_k,
    junction_temp_c,
    main,
    make_figures,
    max_heat_load_w,
    max_tolerable_dt_k,
    required_emissivity,
    scenario_row,
    standard_scenarios,
    what_must_change,
    worst_case_radiator_temp_c,
)

BASE = ThermalAssumptions()


# ---------------------------------------------------------------------------
# Basic relationships
# ---------------------------------------------------------------------------
def test_junction_temperature_is_radiator_temperature_plus_drop():
    t_rad = worst_case_radiator_temp_c(BASE)
    assert junction_temp_c(BASE) == pytest.approx(t_rad + BASE.dt_junction_to_rad_k)


def test_margin_is_limit_minus_junction_temperature():
    assert junction_margin_k(BASE) == pytest.approx(
        BASE.t_junction_limit_c - junction_temp_c(BASE))


def test_radiator_temperature_does_not_depend_on_drop_or_limit():
    """The drop and limit decide whether chips survive, not how hot the radiator runs."""
    a = worst_case_radiator_temp_c(BASE)
    b = worst_case_radiator_temp_c(BASE.with_overrides(dt_junction_to_rad_k=5.0,
                                                       t_junction_limit_c=120.0))
    assert a == pytest.approx(b, abs=1e-9)


def test_max_tolerable_drop_is_limit_minus_radiator_temp():
    assert max_tolerable_dt_k(BASE) == pytest.approx(
        BASE.t_junction_limit_c - worst_case_radiator_temp_c(BASE))


def test_tracking_radiator_is_not_hotter_than_fixed_blade():
    assert worst_case_radiator_temp_c(BASE, True) < worst_case_radiator_temp_c(BASE, False)


# ---------------------------------------------------------------------------
# Direction of change
# ---------------------------------------------------------------------------
def test_more_heat_load_makes_margin_worse():
    assert junction_margin_k(BASE.with_overrides(power_w=170e3)) < junction_margin_k(BASE)


def test_more_area_makes_margin_better():
    assert junction_margin_k(BASE.with_overrides(rad_area_m2=130)) > junction_margin_k(BASE)


def test_higher_emissivity_makes_margin_better():
    assert junction_margin_k(BASE.with_overrides(emissivity=0.95)) > junction_margin_k(BASE)


# ---------------------------------------------------------------------------
# Break-even values really are break-even
# ---------------------------------------------------------------------------
def test_breakeven_area_gives_zero_margin():
    area = breakeven_area_m2(BASE)
    assert math.isfinite(area)
    margin = junction_margin_k(BASE.with_overrides(rad_area_m2=area))
    assert margin == pytest.approx(0.0, abs=0.05)


def test_slightly_smaller_than_breakeven_area_fails_and_larger_passes():
    area = breakeven_area_m2(BASE)
    assert junction_margin_k(BASE.with_overrides(rad_area_m2=area * 0.97)) < 0
    assert junction_margin_k(BASE.with_overrides(rad_area_m2=area * 1.03)) > 0


def test_required_emissivity_gives_zero_margin_when_achievable():
    avg = BASE.with_overrides(power_w=120e3)
    eps = required_emissivity(avg)
    assert 0.05 < eps < 1.0
    assert junction_margin_k(avg.with_overrides(emissivity=eps)) == pytest.approx(0.0, abs=0.05)


def test_required_emissivity_is_infinite_when_impossible():
    """At peak load with 110 m^2, even a perfect emitter is not enough."""
    assert required_emissivity(BASE) == math.inf


def test_max_heat_load_gives_zero_margin():
    load = max_heat_load_w(BASE)
    assert 0 < load < BASE.power_w          # the baseline peak is too hot
    margin = junction_margin_k(BASE.with_overrides(power_w=load))
    assert margin == pytest.approx(0.0, abs=0.05)


def test_already_satisfied_case_returns_smallest_searched_area():
    cool = BASE.with_overrides(power_w=20e3)
    assert breakeven_area_m2(cool, area_range=(20.0, 2000.0)) == 20.0


def test_hopeless_case_returns_infinity():
    hot = BASE.with_overrides(power_w=1e6)
    assert breakeven_area_m2(hot, area_range=(20.0, 200.0)) == math.inf


# ---------------------------------------------------------------------------
# Scenarios and tables
# ---------------------------------------------------------------------------
def test_scenario_row_is_internally_consistent():
    label, a, track = standard_scenarios(BASE)[0]
    row = scenario_row(label, a, track)
    assert row["junction_temp_c"] == pytest.approx(row["radiator_temp_c"] + a.dt_junction_to_rad_k)
    assert row["margin_k"] == pytest.approx(a.t_junction_limit_c - row["junction_temp_c"])
    assert row["max_dt_k"] == pytest.approx(a.t_junction_limit_c - row["radiator_temp_c"])


def test_what_must_change_values_agree_with_each_other():
    w = what_must_change(BASE)
    assert w["min_junction_limit_c"] == pytest.approx(w["radiator_temp_c"] + BASE.dt_junction_to_rad_k)
    assert w["max_dt_k"] == pytest.approx(BASE.t_junction_limit_c - w["radiator_temp_c"])
    assert w["min_area_m2"] > BASE.rad_area_m2
    assert w["max_load_w"] < BASE.power_w


def test_junction_limit_table_margin_rises_one_for_one_with_limit():
    table = junction_limit_table(BASE, limits=(90.0, 95.0, 100.0))
    margins = [m for _, m in table]
    assert margins[1] - margins[0] == pytest.approx(5.0)
    assert margins[2] - margins[1] == pytest.approx(5.0)


# ---------------------------------------------------------------------------
# Golden values for the baseline (update on purpose if physics/defaults change)
# ---------------------------------------------------------------------------
def test_golden_values_baseline_peak_case():
    w = what_must_change(BASE)
    assert w["radiator_temp_c"] == pytest.approx(74.7, abs=0.3)
    assert w["max_dt_k"] == pytest.approx(20.3, abs=0.3)
    assert w["min_area_m2"] == pytest.approx(125, abs=2)
    assert w["max_load_w"] / 1e3 == pytest.approx(132, abs=2)


def test_golden_values_average_load_case():
    avg = BASE.with_overrides(power_w=120e3)
    assert worst_case_radiator_temp_c(avg) == pytest.approx(57.5, abs=0.3)
    assert junction_margin_k(avg) > 0          # 120 kW average is within the limit
    assert required_emissivity(avg) == pytest.approx(0.82, abs=0.02)


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_prints_key_sections(capsys):
    main([])
    out = capsys.readouterr().out
    assert "Peak 150 kW, sun-tracking" in out
    assert "ANY ONE of these would do" in out
    assert "different junction limits" in out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
