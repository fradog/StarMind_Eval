"""
Tests for starmind/sensitivity.py (the junction-temperature analysis).

The analysis rests on a few simple relationships, which these tests check:
- junction temperature = radiator temperature + drop
- the "break-even" values really are break-even (margin is ~zero there)
- more radiator / emissivity helps, more heat load hurts
"""

import math

import pytest

from starmind.assumptions import Assumptions
from starmind.sensitivity import (
    breakeven_area_m2,
    junction_limit_table,
    junction_margin_k,
    junction_temp_c,
    main,
    peak_duration_limit_min,
    make_figures,
    max_heat_load_w,
    max_tolerable_dt_k,
    required_emissivity,
    scenario_row,
    standard_scenarios,
    what_must_change,
    worst_case_radiator_temp_c,
)

BASE = Assumptions()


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
    more = BASE.with_overrides(power_w=BASE.power_w * 1.1)
    assert junction_margin_k(more) < junction_margin_k(BASE)


def test_more_area_makes_margin_better():
    bigger = BASE.with_overrides(rad_area_m2=BASE.rad_area_m2 * 1.2)
    assert junction_margin_k(bigger) > junction_margin_k(BASE)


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
    avg = BASE.with_overrides(power_w=BASE.avg_load_w)
    eps = required_emissivity(avg)
    assert 0.05 < eps < 1.0
    assert junction_margin_k(avg.with_overrides(emissivity=eps)) == pytest.approx(0.0, abs=0.05)


def test_required_emissivity_is_infinite_when_impossible():
    """At peak load with the published radiator, even a perfect emitter is not enough."""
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
    assert w["radiator_temp_c"] == pytest.approx(85.9, abs=0.3)
    assert w["max_dt_k"] == pytest.approx(9.1, abs=0.3)
    assert w["min_area_m2"] == pytest.approx(208, abs=2)
    assert w["max_load_w"] / 1e3 == pytest.approx(192, abs=2)


def test_golden_values_average_load_case():
    avg = BASE.with_overrides(power_w=BASE.avg_load_w)
    assert worst_case_radiator_temp_c(avg) == pytest.approx(57.9, abs=0.3)
    assert junction_margin_k(avg) > 0          # the 175 kW average is within the limit
    assert required_emissivity(avg) == pytest.approx(0.82, abs=0.02)


# ---------------------------------------------------------------------------
# How long can the peak last?
# ---------------------------------------------------------------------------
def test_peak_duration_golden_value():
    """With the placeholder thermal masses the radiator tolerates only a few minutes."""
    assert peak_duration_limit_min(BASE) == pytest.approx(2.7, abs=0.4)


def test_peak_that_can_be_sustained_returns_infinity():
    assert peak_duration_limit_min(BASE, peak_w=150e3) == math.inf


def test_longer_peak_tolerated_with_more_thermal_mass():
    heavy = BASE.with_overrides(rad_mass_kg=BASE.rad_mass_kg * 2,
                                coolant_mass_kg=BASE.coolant_mass_kg * 2,
                                server_mass_kg=BASE.server_mass_kg * 2)
    ratio = peak_duration_limit_min(heavy) / peak_duration_limit_min(BASE)
    assert ratio == pytest.approx(2.0, rel=0.1)       # time scales with heat capacity


def test_bigger_peak_gives_shorter_duration():
    mild = peak_duration_limit_min(BASE, peak_w=210e3)
    harsh = peak_duration_limit_min(BASE, peak_w=250e3)
    assert harsh < mild


def test_peak_duration_is_zero_if_already_over_the_limit():
    hot = BASE.with_overrides(rad_area_m2=60.0)       # average load alone already too hot
    assert peak_duration_limit_min(hot) == 0.0


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_prints_key_sections(capsys):
    main([])
    out = capsys.readouterr().out
    assert "Peak 250 kW, sun-tracking" in out
    assert "Peak duration" in out
    assert "ANY ONE of these would do" in out
    assert "different junction limits" in out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
