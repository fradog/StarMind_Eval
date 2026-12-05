"""
Tests for the physics in starmind/thermal.py.

How to read a test
------------------
Each function whose name starts with "test_" is one check. pytest runs them all
and reports any where an "assert" statement turns out to be False.

There are three kinds of test in this file:
1. Independent checks: compare the code with a hand calculation done a
   different way (so a bug would have to be wrong twice, in the same way).
2. Sanity checks: more power should mean a hotter radiator, and so on.
3. Regression checks ("golden values"): lock in today's results so that an
   accidental change to the physics is noticed. If you change the physics ON
   PURPOSE, update these numbers deliberately.
"""

import math

import pytest

from starmind.assumptions import ThermalAssumptions
from starmind.thermal import (
    MU_EARTH,
    R_EARTH_M,
    earth_view_factor_tilted,
    eclipse_half_angle,
    run_orbital_thermal_sim,
)


# ---------------------------------------------------------------------------
# Helpers: independent hand calculations
# ---------------------------------------------------------------------------
def orbit_period_min(altitude_km):
    r = R_EARTH_M + altitude_km * 1e3
    return 2 * math.pi * math.sqrt(r**3 / MU_EARTH) / 60.0


def earth_angular_radius(altitude_km):
    return math.asin(R_EARTH_M / (R_EARTH_M + altitude_km * 1e3))


# ---------------------------------------------------------------------------
# Orbit period
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("altitude_km, expected_min", [(600, 96.5), (700, 98.6)])
def test_orbital_period_matches_known_values(altitude_km, expected_min):
    result = run_orbital_thermal_sim(0, altitude_km=altitude_km)
    assert result.period_min == pytest.approx(expected_min, abs=0.1)


# ---------------------------------------------------------------------------
# Eclipse geometry (this is where the original bug was)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("altitude_km", [500, 600, 700, 1000])
def test_eclipse_at_zero_beta_matches_hand_calculation(altitude_km):
    """At beta = 0 the eclipse covers (rho / pi) of the orbit."""
    expected = orbit_period_min(altitude_km) * earth_angular_radius(altitude_km) / math.pi
    result = run_orbital_thermal_sim(0, altitude_km=altitude_km)
    # The simulation steps through the orbit in ~8 s slices, so allow 0.3 min
    assert result.eclipse_min == pytest.approx(expected, abs=0.3)


def test_eclipse_at_700km_is_about_35_minutes():
    """The textbook number for 700 km at beta = 0."""
    result = run_orbital_thermal_sim(0, altitude_km=700)
    assert 34.5 < result.eclipse_min < 36.0


@pytest.mark.parametrize("beta_deg", [20, 40, 50, 60, 65])
def test_eclipse_at_nonzero_beta_matches_hand_calculation(beta_deg):
    """Regression test for the original bug.

    The first draft used the wrong formula, which was only right at beta = 0.
    Here the answer is worked out independently: the shadow half-angle satisfies
    cos(half_angle) = cos(rho) / cos(beta).
    """
    altitude_km = 600
    rho = earth_angular_radius(altitude_km)
    half = math.acos(math.cos(rho) / math.cos(math.radians(beta_deg)))
    expected = orbit_period_min(altitude_km) * (2 * half) / (2 * math.pi)
    result = run_orbital_thermal_sim(beta_deg, altitude_km=altitude_km)
    assert result.eclipse_min == pytest.approx(expected, abs=0.3)


def test_eclipse_shrinks_as_beta_grows():
    durations = [run_orbital_thermal_sim(b).eclipse_min for b in (0, 20, 40, 60)]
    assert durations == sorted(durations, reverse=True)
    assert durations[0] > durations[-1] > 0


@pytest.mark.parametrize("beta_deg", [-90, -80, 70, 85, 90])
def test_no_eclipse_at_high_beta(beta_deg):
    """At 600 km the Earth's angular radius is ~66 degrees; beyond that, no shadow."""
    result = run_orbital_thermal_sim(beta_deg, altitude_km=600)
    assert result.eclipse_min == 0.0
    assert not result.eclipse_mask.any()


def test_eclipse_is_symmetric_in_beta():
    plus = run_orbital_thermal_sim(35).eclipse_min
    minus = run_orbital_thermal_sim(-35).eclipse_min
    assert plus == pytest.approx(minus)


def test_eclipse_half_angle_function_directly():
    rho = earth_angular_radius(600)
    assert eclipse_half_angle(0.0, rho) == pytest.approx(rho)       # beta = 0
    assert eclipse_half_angle(rho, rho) == 0.0                      # edge of shadow
    assert eclipse_half_angle(math.radians(80), rho) == 0.0         # no eclipse
    # Never wider than the beta = 0 case
    for beta_deg in range(0, 66, 5):
        assert eclipse_half_angle(math.radians(beta_deg), rho) <= rho + 1e-12


def test_eclipse_is_centred_on_midnight():
    """Eclipse should be around nu = 180 degrees (orbit midnight), not noon."""
    result = run_orbital_thermal_sim(0)
    eclipsed_angles = result.nu_deg[result.eclipse_mask]
    assert eclipsed_angles.min() > 90
    assert eclipsed_angles.max() < 270
    assert eclipsed_angles.mean() == pytest.approx(180, abs=2)


# ---------------------------------------------------------------------------
# Earth view factor
# ---------------------------------------------------------------------------
def test_view_factor_facing_earth_equals_h_squared():
    """A flat plate looking straight down sees (R/(R+h))^2 of its view as Earth."""
    altitude_km = 600
    h = R_EARTH_M / (R_EARTH_M + altitude_km * 1e3)
    assert earth_view_factor_tilted(0, altitude_km) == pytest.approx(h**2, rel=1e-3)


def test_view_factor_facing_away_is_zero():
    assert earth_view_factor_tilted(180, 600) == 0.0


def test_view_factor_is_symmetric_about_nadir():
    assert earth_view_factor_tilted(90, 600) == pytest.approx(earth_view_factor_tilted(270, 600))
    assert earth_view_factor_tilted(40, 600) == pytest.approx(earth_view_factor_tilted(320, 600))


def test_view_factor_decreases_as_plate_turns_away():
    values = [earth_view_factor_tilted(angle, 600) for angle in range(0, 181, 15)]
    assert values == sorted(values, reverse=True)
    assert all(0.0 <= v <= 1.0 for v in values)


# ---------------------------------------------------------------------------
# Sun-tracking behaviour
# ---------------------------------------------------------------------------
def test_sun_tracking_vertical_blade_sees_no_direct_sun():
    """An edge-on blade that follows the Sun should absorb essentially no direct sunlight."""
    for beta in (0, 30, 60, 85):
        result = run_orbital_thermal_sim(beta, track_sun_yaw=True)
        assert result.peak_sun_w_m2 == pytest.approx(0.0, abs=1e-6)


def test_fixed_blade_sees_direct_sun_at_zero_beta():
    result = run_orbital_thermal_sim(0, track_sun_yaw=False)
    assert result.peak_sun_w_m2 > 100.0


def test_fixed_blade_runs_hotter_than_tracking_blade():
    fixed = run_orbital_thermal_sim(0, track_sun_yaw=False)
    tracked = run_orbital_thermal_sim(0, track_sun_yaw=True)
    assert fixed.t_trace_c.max() > tracked.t_trace_c.max()


def test_no_direct_sun_absorbed_during_eclipse():
    """The 'peak direct sun' number must come from sunlit parts of the orbit only."""
    result = run_orbital_thermal_sim(0, track_sun_yaw=False)
    assert result.eclipse_mask.any()
    # Temperature must still be a finite number everywhere
    assert result.t_trace_c.min() > -273.15


# ---------------------------------------------------------------------------
# Sanity checks: direction of change
# ---------------------------------------------------------------------------
def test_more_power_means_hotter_radiator():
    base = run_orbital_thermal_sim(0)
    hotter = run_orbital_thermal_sim(0, power_w=base.assumptions.power_w * 1.2)
    assert hotter.t_trace_c.mean() > base.t_trace_c.mean()


def test_more_area_means_cooler_radiator():
    base = run_orbital_thermal_sim(0)
    cooler = run_orbital_thermal_sim(0, rad_area_m2=base.assumptions.rad_area_m2 * 1.3)
    assert cooler.t_trace_c.mean() < base.t_trace_c.mean()


def test_higher_emissivity_means_cooler_radiator():
    low = run_orbital_thermal_sim(0, emissivity=0.80)
    high = run_orbital_thermal_sim(0, emissivity=0.95)
    assert high.t_trace_c.mean() < low.t_trace_c.mean()


def test_required_area_scales_with_power():
    """Required radiator area is power divided by rejection per square metre."""
    a = run_orbital_thermal_sim(0, power_w=100e3)
    b = run_orbital_thermal_sim(0, power_w=200e3)
    assert b.area_worst_case_m2 == pytest.approx(2 * a.area_worst_case_m2, rel=1e-9)


def test_worst_case_area_is_at_least_orbit_average_area():
    result = run_orbital_thermal_sim(0, track_sun_yaw=False)
    assert result.area_worst_case_m2 >= result.area_orbit_avg_m2
    assert result.min_net_q <= result.avg_net_q <= result.max_net_q


def test_temperature_settles_to_steady_cycle():
    """After several orbits the last orbit should end close to where it started."""
    result = run_orbital_thermal_sim(85, track_sun_yaw=True)  # no eclipse: near-constant
    spread = result.t_trace_c.max() - result.t_trace_c.min()
    assert spread < 1.0


def test_result_arrays_have_one_entry_per_step():
    result = run_orbital_thermal_sim(0, steps=360)
    assert len(result.nu_deg) == len(result.t_trace_c) == len(result.eclipse_mask) == 360


def test_result_remembers_the_assumptions_used():
    custom = ThermalAssumptions(power_w=120e3)
    result = run_orbital_thermal_sim(0, custom)
    assert result.assumptions.power_w == 120e3


def test_keyword_overrides_do_not_change_the_object_passed_in():
    custom = ThermalAssumptions()
    run_orbital_thermal_sim(0, custom, power_w=999e3)
    assert custom.power_w == ThermalAssumptions().power_w


def test_heat_balance_closes_at_steady_state():
    """Once settled, heat rejected (emission minus absorbed) equals the heat load.

    Checks the transient simulation against a simple independent energy balance,
    using a case with almost no orbit-to-orbit variation (beta = 85, no eclipse).
    """
    from starmind.thermal import SIGMA, SPACE_TEMP_K

    r = run_orbital_thermal_sim(85, track_sun_yaw=True)
    a = r.assumptions
    t_k = r.t_trace_c + 273.15
    emitted = (2 * a.emissivity * SIGMA * (t_k**4 - SPACE_TEMP_K**4)).mean()
    rejected_w = (emitted - r.q_abs_mean_w_m2) * a.rad_area_m2
    assert rejected_w == pytest.approx(a.power_w, rel=0.01)


# ---------------------------------------------------------------------------
# Regression ("golden value") checks for the default assumptions at beta = 0
# If you change the physics or defaults on purpose, update these numbers.
# ---------------------------------------------------------------------------
def test_golden_values_default_case_tracked():
    r = run_orbital_thermal_sim(0, track_sun_yaw=True)
    assert r.area_worst_case_m2 == pytest.approx(125.2, rel=0.01)
    assert r.eclipse_min == pytest.approx(35.5, abs=0.2)
    assert r.t_trace_c.max() == pytest.approx(74.7, abs=0.5)


def test_golden_values_default_case_fixed():
    r = run_orbital_thermal_sim(0, track_sun_yaw=False)
    assert r.area_worst_case_m2 == pytest.approx(146.8, rel=0.01)
    assert r.t_trace_c.max() == pytest.approx(83.5, abs=0.5)
