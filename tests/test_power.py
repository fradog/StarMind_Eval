"""
Tests for starmind/power.py (solar array, eclipse and battery analysis).

Most checks are independent hand calculations or "direction of change" checks,
plus a few golden values for the default (SpaceX-published) design.
"""

import math

import numpy as np
import pytest

from starmind.assumptions import Assumptions
from starmind.power import (
    analyze,
    array_area_m2,
    array_needed_in_sun_w,
    array_output_w,
    battery_nameplate_wh,
    battery_usable_wh,
    beta_over_year_deg,
    days_at_or_above_beta,
    eclipse_free_beta_deg,
    eclipse_s,
    main,
    make_figures,
    max_avg_load_w,
    min_beta_for_average_load,
    orbit_period_s,
    sso_inclination_deg,
)

BASE = Assumptions()


# ---------------------------------------------------------------------------
# Orbit geometry
# ---------------------------------------------------------------------------
def test_period_at_600_km():
    assert orbit_period_s(600) / 60 == pytest.approx(96.5, abs=0.1)


@pytest.mark.parametrize("altitude_km, expected_deg", [(500, 97.4), (600, 97.8), (800, 98.6)])
def test_sso_inclination_matches_known_values(altitude_km, expected_deg):
    assert sso_inclination_deg(altitude_km) == pytest.approx(expected_deg, abs=0.15)


def test_eclipse_at_zero_beta_matches_hand_calculation():
    rho = math.asin(6371e3 / (6371e3 + 600e3))
    expected_min = orbit_period_s(600) * rho / math.pi / 60
    assert eclipse_s(600, 0) / 60 == pytest.approx(expected_min, rel=1e-6)


def test_no_eclipse_at_high_beta():
    assert eclipse_s(600, 80) == 0.0


def test_dawn_dusk_orbit_has_high_beta_all_year():
    betas = beta_over_year_deg(600, 6.0)
    assert betas.min() > 55
    assert betas.max() > 85


def test_noon_midnight_orbit_has_low_beta_all_year():
    """A 12:00 node keeps the orbit plane nearly edge-on to the Sun's direction."""
    assert beta_over_year_deg(600, 12.0).max() < 5


def test_dawn_dusk_has_fewer_eclipse_days_than_a_mid_morning_orbit():
    def eclipse_days(ltan):
        return sum(eclipse_s(600, b) > 0 for b in beta_over_year_deg(600, ltan))
    assert eclipse_days(6.0) < eclipse_days(10.5)


def test_beta_is_between_zero_and_ninety():
    betas = beta_over_year_deg(600, 8.0)
    assert (betas >= 0).all() and (betas <= 90).all()
    assert len(betas) == 365


# ---------------------------------------------------------------------------
# Array
# ---------------------------------------------------------------------------
def test_array_area_is_rating_over_specific_power():
    assert array_area_m2(BASE) == pytest.approx(840.0)


def test_array_degrades_by_the_stated_rate():
    expected = 210e3 * (1 - 0.0275) ** 5
    assert array_output_w(BASE, 5) == pytest.approx(expected)
    assert array_output_w(BASE, 0) == 210e3


def test_no_eclipse_means_array_only_needs_to_carry_the_load():
    assert array_needed_in_sun_w(BASE, 0.0, orbit_period_s(600)) == BASE.avg_load_w


def test_array_needed_with_eclipse_matches_hand_calculation():
    period = orbit_period_s(600)
    ecl = 20 * 60.0
    sun_hours = (period - ecl) / 3600
    recharge = (BASE.avg_load_w * ecl / 3600 / BASE.battery_round_trip_eff) / sun_hours
    assert array_needed_in_sun_w(BASE, ecl, period) == pytest.approx(BASE.avg_load_w + recharge)


def test_max_load_and_array_needed_are_inverses():
    """If the load equals the maximum supportable, the array needed equals what it supplies."""
    period = orbit_period_s(600)
    ecl = 25 * 60.0
    load = max_avg_load_w(BASE, ecl, period, years=0.0)
    case = BASE.with_overrides(avg_load_w=load)
    assert array_needed_in_sun_w(case, ecl, period) == pytest.approx(BASE.array_rated_w)


def test_longer_eclipse_needs_more_array():
    period = orbit_period_s(600)
    assert (array_needed_in_sun_w(BASE, 30 * 60.0, period)
            > array_needed_in_sun_w(BASE, 10 * 60.0, period))


def test_lower_battery_efficiency_needs_more_array():
    period = orbit_period_s(600)
    lossy = BASE.with_overrides(battery_round_trip_eff=0.7)
    assert array_needed_in_sun_w(lossy, 20 * 60.0, period) > array_needed_in_sun_w(BASE, 20 * 60.0, period)


# ---------------------------------------------------------------------------
# Battery
# ---------------------------------------------------------------------------
def test_battery_for_eclipse_is_load_times_time():
    ecl = 20 * 60.0
    usable = battery_usable_wh(BASE, ecl, peak_minutes=0.0)
    assert usable == pytest.approx(BASE.avg_load_w * 20 / 60)


def test_nameplate_is_usable_over_depth_limit():
    assert battery_nameplate_wh(BASE, 30e3) == pytest.approx(30e3 / BASE.battery_dod_max)


def test_throttling_in_eclipse_shrinks_the_battery():
    ecl = 20 * 60.0
    throttled = BASE.with_overrides(eclipse_load_fraction=0.5)
    assert battery_usable_wh(throttled, ecl, 0.0) == pytest.approx(
        0.5 * battery_usable_wh(BASE, ecl, 0.0))


def test_long_peak_in_sunlight_can_dominate_the_battery():
    eol = array_output_w(BASE, BASE.design_life_years)
    usable = battery_usable_wh(BASE, 20 * 60.0, peak_minutes=120.0, array_w=eol)
    assert usable == pytest.approx((BASE.power_w - eol) * 2.0)


def test_peak_below_array_output_costs_no_battery():
    big_array = BASE.with_overrides(array_rated_w=400e3)
    eol = array_output_w(big_array, big_array.design_life_years)
    assert battery_usable_wh(big_array, 0.0, peak_minutes=60.0, array_w=eol) == 0.0


# ---------------------------------------------------------------------------
# Whole analysis
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def result():
    return analyze(BASE)


def test_golden_orbit_numbers(result):
    assert result.inclination_deg == pytest.approx(97.8, abs=0.15)
    assert result.beta_min_deg == pytest.approx(59, abs=1.5)
    assert result.eclipse_days_per_year == pytest.approx(93, abs=5)
    assert result.eclipse_max_min == pytest.approx(20.6, abs=0.7)


def test_golden_array_numbers(result):
    assert result.array_area_m2 == pytest.approx(840.0)
    assert result.array_eol_w / 1e3 == pytest.approx(182.7, abs=0.5)
    assert result.array_margin_eol == pytest.approx(0.80, abs=0.03)
    assert result.array_margin_eol < 1.0           # not enough on the worst eclipse day


def test_golden_battery_numbers(result):
    assert result.battery_nameplate_wh / 1e3 == pytest.approx(200, abs=8)
    assert result.battery_mass_kg == pytest.approx(1336, abs=60)


def test_golden_thermal_peak_limit_is_a_few_minutes(result):
    assert 1.5 < result.thermal_peak_limit_min < 4.5


def test_mass_allowed_by_published_efficiency(result):
    assert result.allowed_mass_avg_kg == pytest.approx(175 / 75 * 1000)
    assert result.allowed_mass_peak_kg == pytest.approx(250 / 75 * 1000)


def test_result_is_internally_consistent(result):
    assert result.array_plus_battery_kg == pytest.approx(result.array_mass_kg + result.battery_mass_kg)
    assert result.array_margin_eol == pytest.approx(result.array_eol_w / result.needed_in_sun_w)
    assert result.peak_deficit_w == pytest.approx(max(0, BASE.power_w - result.array_eol_w))


def test_bigger_array_improves_margin():
    better = analyze(BASE.with_overrides(array_rated_w=260e3))
    assert better.array_margin_eol > analyze(BASE).array_margin_eol


def test_a_noon_midnight_orbit_is_much_worse_than_dawn_dusk():
    assert analyze(BASE.with_overrides(ltan_hours=12.0)).array_margin_eol < analyze(BASE).array_margin_eol


def test_throttling_in_eclipse_reduces_the_battery_in_the_full_analysis():
    throttled = analyze(BASE.with_overrides(eclipse_load_fraction=0.5))
    assert throttled.battery_nameplate_wh < analyze(BASE).battery_nameplate_wh


# ---------------------------------------------------------------------------
# Minimum beta for the average load
# ---------------------------------------------------------------------------
def test_minimum_beta_is_about_66_degrees_by_default():
    assert min_beta_for_average_load(BASE) == pytest.approx(66, abs=1.5)


def test_big_array_works_at_every_beta():
    assert min_beta_for_average_load(BASE.with_overrides(array_rated_w=400e3)) == 0.0


def test_tiny_array_never_works():
    assert min_beta_for_average_load(BASE.with_overrides(array_rated_w=100e3)) == math.inf


def test_start_of_life_array_works_down_to_a_lower_beta_than_end_of_life():
    assert min_beta_for_average_load(BASE, years=0.0) < min_beta_for_average_load(BASE, years=5.0)


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_has_all_sections(capsys):
    main([])
    out = capsys.readouterr().out
    for section in ("ORBIT", "SOLAR ARRAY", "BATTERY", "PEAK COMPUTE", "MASS CHECK"):
        assert section in out


def test_command_line_override_changes_the_report(capsys):
    main(["--set", "array_rated_w=400000"])
    assert "supports the average load at every beta angle" in capsys.readouterr().out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000


def test_eclipse_free_beta_matches_the_shadow_geometry():
    """At beta equal to the Earth's angular radius the eclipse just vanishes."""
    limit = eclipse_free_beta_deg(575)
    assert limit == pytest.approx(66.52, abs=0.01)
    assert eclipse_s(575, limit - 0.5) > 0.0
    assert eclipse_s(575, limit + 0.5) == 0.0


def test_days_at_or_above_beta_counts_the_year():
    assert days_at_or_above_beta(575, 6.0, 0.0) == 365
    assert days_at_or_above_beta(575, 6.0, 91.0) == 0
    # The days below the eclipse-free angle are exactly the eclipse days.
    sunlit = days_at_or_above_beta(575, 6.0, eclipse_free_beta_deg(575))
    assert 365 - sunlit == 97


def test_time_near_ninety_degrees_is_short_and_nested():
    d85 = days_at_or_above_beta(575, 6.0, 85.0)
    d88 = days_at_or_above_beta(575, 6.0, 88.0)
    d89 = days_at_or_above_beta(575, 6.0, 89.0)
    assert d85 == 54 and d88 == 20 and d89 == 12
    assert d85 > d88 > d89


def test_dawn_dusk_beta_peak_falls_off_quickly_with_local_time_error():
    """Beta reaches about 90 only when the node time is exactly dawn-dusk, but
    the eclipse season barely changes for small errors."""
    assert beta_over_year_deg(575, 6.0).max() > 89.5
    assert beta_over_year_deg(575, 6.5).max() < 84
    assert beta_over_year_deg(575, 5.5).max() == pytest.approx(beta_over_year_deg(575, 6.5).max(), abs=0.01)
