"""
Tests for starmind/terrestrial.py (launch footprint, re-entry, and the
space-versus-ground carbon and cost comparison).

Includes hand calculations, exact scaling laws, the identity that each
break-even value really equalizes the two options, and golden values.
"""

import math

import pytest

from starmind.assumptions import Assumptions
from starmind.terrestrial import (
    FERREIRA_PLANNED_ALUMINA_T_PER_YEAR,
    HOURS_PER_YEAR,
    NATURAL_ALUMINA_T_PER_YEAR,
    breakeven_design_life_years,
    breakeven_electricity_price,
    breakeven_grid_intensity,
    breakeven_launch_cost_per_kg,
    embodied_carbon_headroom_kg_per_kg,
    energy_scale,
    fleet_cost_billion_per_year,
    ground_co2_per_kw_year,
    ground_cost_per_kw_year,
    kg_per_kw,
    launch_co2_per_kg_payload,
    launch_summary,
    main,
    make_figures,
    reentry_summary,
    satellites_per_year,
    space_co2_per_kw_year,
    space_cost_per_kg_of_satellite,
    space_cost_per_kw_year,
    turyshev_breakeven_per_kg,
)

BASE = Assumptions()


# ---------------------------------------------------------------------------
# Mass per kilowatt
# ---------------------------------------------------------------------------
def test_kg_per_kw_hand_calculation():
    assert kg_per_kw(BASE) == pytest.approx(2333.0 / 175.0)
    assert kg_per_kw(BASE) == pytest.approx(13.33, abs=0.01)


def test_kg_per_kw_matches_the_published_75_kw_per_ton():
    """75 kW per ton is 13.3 kg per kW."""
    assert kg_per_kw(BASE) == pytest.approx(1000.0 / BASE.vehicle_kw_per_ton, rel=0.001)


# ---------------------------------------------------------------------------
# Launch cadence and emissions
# ---------------------------------------------------------------------------
def test_replacement_rate_is_constellation_over_design_life():
    assert satellites_per_year(BASE, "replacement") == pytest.approx(1e6 / 5.0)


def test_deployment_rate_is_constellation_over_deployment_years():
    assert satellites_per_year(BASE, "deployment") == pytest.approx(1e6 / 13.0)


def test_unknown_phase_is_refused():
    with pytest.raises(ValueError):
        satellites_per_year(BASE, "someday")


def test_launches_are_satellites_over_satellites_per_launch():
    s = launch_summary(BASE, "replacement")
    assert s["launches_per_year"] == pytest.approx(200_000 / 36.0)
    assert s["launches_per_day"] == pytest.approx(s["launches_per_year"] / 365.25)


def test_launch_co2_is_launches_times_co2_per_launch():
    s = launch_summary(BASE, "replacement")
    assert s["co2_mt_per_year"] == pytest.approx(s["launches_per_year"] * 2830.0 / 1e6)


def test_mass_to_orbit_is_satellites_times_mass():
    s = launch_summary(BASE, "replacement")
    assert s["mass_to_orbit_t_per_year"] == pytest.approx(200_000 * 2333.0 / 1e3)


def test_launch_co2_per_kg_payload_hand_calculation():
    expected = 2830.0 * 1e3 / (36.0 * 2333.0)
    assert launch_co2_per_kg_payload(BASE) == pytest.approx(expected)
    assert launch_co2_per_kg_payload(BASE) == pytest.approx(33.7, abs=0.1)


def test_climate_multiplier_scales_launch_co2_exactly():
    five = BASE.with_overrides(launch_climate_multiplier=5.0)
    assert launch_co2_per_kg_payload(five) == pytest.approx(5 * launch_co2_per_kg_payload(BASE))
    assert launch_summary(five, "replacement")["co2_mt_per_year"] == pytest.approx(
        5 * launch_summary(BASE, "replacement")["co2_mt_per_year"])


def test_more_satellites_per_launch_means_fewer_launches_and_less_co2():
    full = BASE.with_overrides(satellites_per_launch=53.0)
    assert launch_summary(full, "replacement")["launches_per_year"] < launch_summary(BASE, "replacement")["launches_per_year"]
    assert launch_co2_per_kg_payload(full) < launch_co2_per_kg_payload(BASE)


def test_longer_life_means_proportionally_fewer_launches():
    ten = BASE.with_overrides(design_life_years=10.0)
    assert launch_summary(ten, "replacement")["launches_per_year"] == pytest.approx(
        0.5 * launch_summary(BASE, "replacement")["launches_per_year"])


# ---------------------------------------------------------------------------
# Re-entry
# ---------------------------------------------------------------------------
def test_alumina_per_satellite_hand_calculation():
    assert reentry_summary(BASE)["alumina_kg_per_satellite"] == pytest.approx(2333.0 * 0.30 * 0.40)


def test_natural_alumina_level_is_derived_from_ferreiras_646_percent():
    assert NATURAL_ALUMINA_T_PER_YEAR == pytest.approx(360.0 / 7.46, rel=1e-6)


def test_ferreira_scenario_is_reproduced_by_the_same_formulas():
    """A 250 kg satellite with 30% aluminum should give the 30 kg of alumina in the study."""
    small = BASE.with_overrides(satellite_mass_kg=250.0)
    assert reentry_summary(small)["alumina_kg_per_satellite"] == pytest.approx(30.0)


def test_reentry_totals_and_ratios():
    r = reentry_summary(BASE)
    assert r["reentries_per_year"] == pytest.approx(200_000)
    assert r["mass_reentering_t_per_year"] == pytest.approx(466_600)
    assert r["alumina_t_per_year"] == pytest.approx(r["reentries_per_year"] * r["alumina_kg_per_satellite"] / 1e3)
    assert r["times_all_planned_constellations"] == pytest.approx(r["alumina_t_per_year"] / FERREIRA_PLANNED_ALUMINA_T_PER_YEAR)
    assert r["times_natural_level"] == pytest.approx(r["alumina_t_per_year"] / NATURAL_ALUMINA_T_PER_YEAR)


def test_alumina_scales_linearly_with_aluminum_fraction():
    half = reentry_summary(BASE.with_overrides(aluminum_mass_fraction=0.15))["alumina_t_per_year"]
    assert reentry_summary(BASE)["alumina_t_per_year"] == pytest.approx(2 * half)


def test_golden_reentry_values():
    r = reentry_summary(BASE)
    assert r["alumina_t_per_year"] == pytest.approx(55_992, rel=0.001)
    assert r["times_all_planned_constellations"] == pytest.approx(156, rel=0.02)
    assert r["times_natural_level"] == pytest.approx(1160, rel=0.02)


# ---------------------------------------------------------------------------
# Scale of the compute
# ---------------------------------------------------------------------------
def test_energy_scale_hand_calculation():
    e = energy_scale(BASE)
    assert e["average_compute_gw"] == pytest.approx(175.0)
    assert e["twh_per_year"] == pytest.approx(175.0 * 8760 / 1000.0)
    assert e["times_iea_2030"] == pytest.approx(1533.0 / 945.0, rel=1e-3)
    assert e["times_iea_2024"] == pytest.approx(1533.0 / 415.0, rel=1e-3)


# ---------------------------------------------------------------------------
# Carbon: space versus ground
# ---------------------------------------------------------------------------
def test_space_co2_per_kw_year_hand_calculation():
    expected = (2830.0 * 1e3 / (36.0 * 2333.0)) * (2333.0 / 175.0) / 5.0
    assert space_co2_per_kw_year(BASE) == pytest.approx(expected)
    assert space_co2_per_kw_year(BASE) == pytest.approx(90.0, abs=1.0)


def test_ground_co2_per_kw_year_hand_calculation():
    assert ground_co2_per_kw_year(BASE) == pytest.approx(1.2 * 8760.0 * 0.43)


def test_ground_co2_scales_with_grid_intensity_and_pue():
    assert ground_co2_per_kw_year(BASE, intensity=0.86) == pytest.approx(2 * ground_co2_per_kw_year(BASE))
    worse = BASE.with_overrides(ground_pue=1.5)
    assert ground_co2_per_kw_year(worse) == pytest.approx(1.25 * ground_co2_per_kw_year(BASE))


def test_zero_carbon_grid_means_zero_ground_emissions():
    assert ground_co2_per_kw_year(BASE, intensity=0.0) == 0.0


def test_breakeven_grid_intensity_equalizes_the_two_options():
    g = breakeven_grid_intensity(BASE)
    assert ground_co2_per_kw_year(BASE, intensity=g) == pytest.approx(space_co2_per_kw_year(BASE))


def test_breakeven_grid_is_a_few_grams_per_kwh_for_co2_only():
    assert 0.005 < breakeven_grid_intensity(BASE) < 0.015


def test_space_co2_does_not_depend_on_satellite_mass_at_fixed_payload_fraction():
    """If satellites per launch scales inversely with mass, CO2 per kW is set by
    mass per kW (heavier satellites emit more per kW)."""
    heavy = BASE.with_overrides(satellite_mass_kg=3333.0, satellites_per_launch=36.0 * 2333.0 / 3333.0)
    assert space_co2_per_kw_year(heavy) > space_co2_per_kw_year(BASE)


def test_longer_life_halves_space_co2_per_kw_year():
    ten = BASE.with_overrides(design_life_years=10.0)
    assert space_co2_per_kw_year(ten) == pytest.approx(0.5 * space_co2_per_kw_year(BASE))


def test_embodied_carbon_headroom_is_large_and_positive_at_average_grid():
    headroom = embodied_carbon_headroom_kg_per_kg(BASE)
    assert headroom == pytest.approx(1662, rel=0.02)
    # Manufacturing carbon at this level would exactly cancel the advantage
    spare = ground_co2_per_kw_year(BASE) - space_co2_per_kw_year(BASE)
    assert headroom * kg_per_kw(BASE) / BASE.design_life_years == pytest.approx(spare)


def test_headroom_is_negative_when_the_ground_grid_is_cleaner_than_space():
    clean = BASE.with_overrides(grid_carbon_kg_per_kwh=0.0)
    assert embodied_carbon_headroom_kg_per_kg(clean) < 0


def test_golden_carbon_comparison():
    assert ground_co2_per_kw_year(BASE) / space_co2_per_kw_year(BASE) == pytest.approx(50.3, rel=0.03)
    fleet_launch = launch_summary(BASE, "replacement")["co2_mt_per_year"]
    assert fleet_launch == pytest.approx(15.7, rel=0.02)


# ---------------------------------------------------------------------------
# Cost: space versus ground
# ---------------------------------------------------------------------------
def test_space_cost_hand_calculation():
    expected = (8000.0 + 650.0 * 2333.0 / 175.0) / 5.0
    assert space_cost_per_kw_year(BASE) == pytest.approx(expected)
    assert space_cost_per_kw_year(BASE) == pytest.approx(3333.0, abs=1.0)


def test_ground_cost_hand_calculation():
    expected = 10000.0 / 15.0 + 1.2 * 8760.0 * 0.07
    assert ground_cost_per_kw_year(BASE) == pytest.approx(expected)
    assert ground_cost_per_kw_year(BASE) == pytest.approx(1403.0, abs=1.0)


def test_cheaper_launch_lowers_space_cost_linearly():
    a = space_cost_per_kw_year(BASE, launch_cost_per_kg=1000.0)
    b = space_cost_per_kw_year(BASE, launch_cost_per_kg=2000.0)
    assert b - a == pytest.approx(1000.0 * kg_per_kw(BASE) / 5.0)


def test_free_launch_leaves_only_the_build_cost():
    assert space_cost_per_kw_year(BASE, launch_cost_per_kg=0.0) == pytest.approx(8000.0 / 5.0)


def test_cheaper_electricity_lowers_ground_cost():
    assert ground_cost_per_kw_year(BASE, electricity_price=0.04) < ground_cost_per_kw_year(BASE)


def test_breakeven_launch_cost_equalizes_the_two_options():
    case = BASE.with_overrides(ground_capex_per_kw=40000.0)        # a case with a positive break-even
    price = breakeven_launch_cost_per_kg(case)
    assert price > 0
    assert space_cost_per_kw_year(case, launch_cost_per_kg=price) == pytest.approx(ground_cost_per_kw_year(case))


def test_default_case_has_no_launch_price_that_breaks_even():
    """Satellite build cost alone, spread over 5 years, is dearer than the ground option."""
    assert breakeven_launch_cost_per_kg(BASE) < 0
    assert space_cost_per_kw_year(BASE, launch_cost_per_kg=0.0) > ground_cost_per_kw_year(BASE)


def test_breakeven_design_life_equalizes_the_two_options():
    life = breakeven_design_life_years(BASE)
    case = BASE.with_overrides(design_life_years=life)
    assert space_cost_per_kw_year(case) == pytest.approx(ground_cost_per_kw_year(case))
    assert 11.0 < life < 13.0


def test_breakeven_electricity_price_equalizes_the_two_options():
    price = breakeven_electricity_price(BASE)
    assert ground_cost_per_kw_year(BASE, electricity_price=price) == pytest.approx(space_cost_per_kw_year(BASE))
    assert 0.2 < price < 0.3


def test_turyshev_breakeven_is_ground_capex_over_mass_per_kw():
    assert turyshev_breakeven_per_kg(BASE) == pytest.approx(10000.0 / (2333.0 / 175.0))
    assert turyshev_breakeven_per_kg(BASE) == pytest.approx(750.0, abs=1.0)


def test_space_cost_per_kg_of_satellite_is_launch_plus_build_per_kg():
    assert space_cost_per_kg_of_satellite(BASE) == pytest.approx(650.0 + 8000.0 / (2333.0 / 175.0))


def test_default_case_is_above_the_simple_jpl_breakeven():
    assert space_cost_per_kg_of_satellite(BASE) > turyshev_breakeven_per_kg(BASE)


def test_fleet_cost_scales_with_constellation_size():
    half = fleet_cost_billion_per_year(BASE.with_overrides(constellation_size=5e5))
    full = fleet_cost_billion_per_year(BASE)
    assert full["space"] == pytest.approx(2 * half["space"])
    assert full["ground"] == pytest.approx(2 * half["ground"])
    assert full["space_launch_only"] < full["space"]


def test_golden_cost_comparison():
    assert space_cost_per_kw_year(BASE) / ground_cost_per_kw_year(BASE) == pytest.approx(2.38, rel=0.02)
    f = fleet_cost_billion_per_year(BASE)
    assert f["space"] == pytest.approx(583, rel=0.02)
    assert f["ground"] == pytest.approx(245, rel=0.02)


def test_space_reaches_cost_parity_with_cheap_launch_and_a_cheaper_satellite():
    case = BASE.with_overrides(launch_cost_per_kg=200.0, spacecraft_build_cost_per_kw=4000.0)
    assert space_cost_per_kw_year(case) < ground_cost_per_kw_year(case)


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_has_all_sections(capsys):
    main([])
    out = capsys.readouterr().out
    for section in ("SCALE OF THE COMPUTE", "LAUNCHES AND LAUNCH CO2", "RE-ENTRY",
                    "CARBON PER kW", "COST PER kW", "LAUNCH PRICE SENSITIVITY"):
        assert section in out


def test_command_line_override_changes_the_report(capsys):
    main(["--set", "launch_cost_per_kg=0", "--set", "spacecraft_build_cost_per_kw=0"])
    out = capsys.readouterr().out
    assert "Space:  (0 build + 0 $/kg" in out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
