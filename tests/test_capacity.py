"""
Tests for starmind/capacity.py (solar capacity factor across the six shells).

Uses independent calculations (a scalar loop against the vectorized shadow
geometry, the ISS precession rate, closed-form averages) and the definition of
capacity factor itself.
"""

import math

import numpy as np
import pytest

from starmind import debris, power
from starmind.assumptions import Assumptions
from starmind.capacity import (
    HOURS_PER_YEAR,
    beta_series_deg,
    fleet_summary,
    life_average_degradation,
    ltan_sensitivity,
    main,
    make_figures,
    mean_eclipse_minutes,
    nodal_precession_deg_per_day,
    pointing_factor,
    published_inclination_case,
    sso_share_table,
    shell_capacity_factor,
    shell_table,
    sunlit_fraction,
)

BASE = Assumptions()
SHELLS = debris.SHELLS


def test_hours_in_a_year_matches_the_definition():
    assert HOURS_PER_YEAR == pytest.approx(8766.0)


def test_sunlit_fraction_matches_the_scalar_shadow_geometry():
    for h in (400.0, 575.0, 984.5):
        betas = np.array([0.0, 10.0, 30.0, 55.0, 60.0, 66.0, 70.0, 90.0])
        expected = [1.0 - power.eclipse_s(h, b) / power.orbit_period_s(h) for b in betas]
        np.testing.assert_allclose(sunlit_fraction(h, betas), expected, atol=1e-9)


def test_no_eclipse_above_the_eclipse_free_angle():
    limit = power.eclipse_free_beta_deg(575)
    assert sunlit_fraction(575, limit + 0.5) == pytest.approx(1.0)
    assert sunlit_fraction(575, limit - 0.5) < 1.0


def test_iss_precession_rate_is_about_minus_five_degrees_a_day():
    assert nodal_precession_deg_per_day(400, 51.6) == pytest.approx(-5.0, abs=0.1)


def test_a_sun_synchronous_orbit_precesses_with_the_sun():
    h = 575.0
    rate = nodal_precession_deg_per_day(h, power.sso_inclination_deg(h))
    assert rate == pytest.approx(0.9856, abs=0.01)


def test_polar_orbit_does_not_precess_and_prograde_goes_west():
    assert nodal_precession_deg_per_day(575, 90.0) == pytest.approx(0.0, abs=1e-9)
    assert nodal_precession_deg_per_day(575, 30.0) < 0.0


def test_beta_never_exceeds_inclination_plus_the_sun_tilt():
    for inc in (29.0, 30.0):
        for raan in (0.0, 90.0, 200.0):
            _, beta = beta_series_deg(700, inc, raan)
            assert beta.max() <= inc + power.AXIAL_TILT_DEG + 0.2


def test_dawn_dusk_orbit_stays_near_the_terminator_the_whole_year():
    """Starting at a 6 o'clock node, a sun-synchronous plane keeps beta high."""
    h = 575.0
    _, beta = beta_series_deg(h, power.sso_inclination_deg(h), 0.0, ltan_start_hours=6.0)
    assert beta.min() > 55.0 and beta.max() > 88.0


def test_the_two_sun_models_agree_for_the_sun_synchronous_orbit():
    """The precessing-plane model and power.py's seasonal formula should agree on the
    annual average to a fraction of a percent."""
    h = 575.0
    _, beta_new = beta_series_deg(h, power.sso_inclination_deg(h), 0.0, ltan_start_hours=6.0)
    new = float(np.mean(sunlit_fraction(h, beta_new)))
    old = float(np.mean(sunlit_fraction(h, power.beta_over_year_deg(h, 6.0))))
    assert new == pytest.approx(old, abs=0.005)


def test_capacity_factor_of_a_fixed_beta_is_the_sunlit_fraction():
    h = 600.0
    expected = 1.0 - power.eclipse_s(h, 0.0) / power.orbit_period_s(h)
    assert float(sunlit_fraction(h, 0.0)) == pytest.approx(expected)
    assert expected == pytest.approx(0.63, abs=0.02)      # about 37% of an orbit in shadow


def test_golden_values_for_the_defaults():
    rows = {r["shell"]: r for r in shell_table(BASE)}
    assert rows["550-568 km"]["capacity_factor"] == pytest.approx(0.646, abs=0.005)
    assert rows["565-585 km"]["capacity_factor"] == pytest.approx(0.953, abs=0.005)
    assert rows["686-718 km"]["capacity_factor"] == pytest.approx(0.664, abs=0.005)
    assert rows["707-744 km"]["capacity_factor"] == pytest.approx(0.967, abs=0.005)
    assert rows["946-978 km"]["capacity_factor"] == pytest.approx(0.690, abs=0.005)
    assert rows["967-1,002 km"]["capacity_factor"] == pytest.approx(0.984, abs=0.005)


def test_higher_orbits_spend_less_time_in_shadow():
    ecl = [mean_eclipse_minutes(BASE, s) for s in SHELLS if s.sun_synchronous]
    assert ecl == sorted(ecl, reverse=True)
    cfs = [shell_capacity_factor(BASE, s) for s in SHELLS if not s.sun_synchronous]
    assert cfs == sorted(cfs)


def test_sun_synchronous_shells_beat_inclined_shells_by_a_wide_margin():
    f = fleet_summary(BASE)
    assert f["sso_cf"] > f["inclined_cf"] + 0.25


def test_fleet_factor_follows_the_definition_in_the_request():
    """Sum the annual energy of every shell, divide by rated power x 24 x 365.25."""
    f = fleet_summary(BASE)
    total_wh = sum(r["energy_per_sat_mwh"] * 1e6 * r["satellites"] for r in f["rows"])
    rated_w = BASE.constellation_size * BASE.array_rated_w
    assert total_wh / (rated_w * 24.0 * 365.25) == pytest.approx(f["capacity_factor"], rel=1e-9)
    assert f["total_energy_twh"] * 1e12 == pytest.approx(total_wh, rel=1e-9)


def test_equal_shells_make_the_fleet_factor_the_plain_average():
    f = fleet_summary(BASE)
    assert f["capacity_factor"] == pytest.approx(np.mean([r["capacity_factor"] for r in f["rows"]]), rel=1e-9)


def test_energy_scales_with_rated_power_but_the_factor_does_not():
    double = BASE.with_overrides(array_rated_w=2 * BASE.array_rated_w)
    f1, f2 = fleet_summary(BASE), fleet_summary(double)
    assert f2["capacity_factor"] == pytest.approx(f1["capacity_factor"], rel=1e-9)
    assert f2["total_energy_twh"] == pytest.approx(2 * f1["total_energy_twh"], rel=1e-9)


def test_life_average_degradation_closed_form():
    a = BASE.with_overrides(design_life_years=5.0)
    numeric = np.mean((1 - a.array_degradation_per_year) ** np.linspace(0, 5, 100001))
    assert life_average_degradation(a) == pytest.approx(numeric, rel=1e-4)
    assert life_average_degradation(a.with_overrides(array_degradation_per_year=1e-9)) == pytest.approx(1.0, abs=1e-6)


def test_life_average_is_below_start_of_life():
    f = fleet_summary(BASE)
    assert f["capacity_factor_life_average"] == pytest.approx(f["capacity_factor"] * f["life_degradation_factor"])
    assert f["capacity_factor_life_average"] < f["capacity_factor"]


def test_pointing_modes():
    assert pointing_factor(60.0, "two_axis") == pytest.approx(1.0)
    assert pointing_factor(60.0, "one_axis") == pytest.approx(0.5)
    with pytest.raises(ValueError):
        pointing_factor(0.0, "spinning")
    assert fleet_summary(BASE, "one_axis")["capacity_factor"] < fleet_summary(BASE)["capacity_factor"]


def test_one_axis_arrays_collapse_in_dawn_dusk_orbits():
    one = fleet_summary(BASE, "one_axis")
    assert one["sso_cf"] < 0.35
    assert one["inclined_cf"] > 0.5


def test_node_time_matters_slowly_near_dawn_dusk_and_a_lot_at_noon():
    s = ltan_sensitivity(BASE, hours=(6.0, 6.5, 12.0))
    assert s[6.0] > s[6.5] > s[12.0]
    assert s[6.0] - s[6.5] < 0.02
    assert s[12.0] == pytest.approx(0.65, abs=0.03)


def test_listed_inclination_of_the_middle_sun_synchronous_shell_is_inconsistent():
    case = published_inclination_case(BASE)
    need, listed, cf = case["707-744 km"]
    assert need == pytest.approx(98.26, abs=0.02) and listed == 97.2
    assert cf < shell_capacity_factor(BASE, [s for s in SHELLS if s.name == "707-744 km"][0]) - 0.05
    need, listed, _ = case["565-585 km"]
    assert abs(need - listed) < 0.1


def test_average_over_starting_orientations_is_converged():
    shell = SHELLS[0]
    base = shell_capacity_factor(BASE, shell)
    import starmind.capacity as cap
    old = cap.N_START_ORIENTATIONS
    try:
        cap.N_START_ORIENTATIONS = 36
        assert shell_capacity_factor(BASE, shell) == pytest.approx(base, abs=0.003)
    finally:
        cap.N_START_ORIENTATIONS = old


def test_energy_balance_is_judged_satellite_by_satellite():
    f = fleet_summary(BASE)
    for r in f["rows"]:
        assert r["supply_vs_load"] == pytest.approx(r["mean_power_kw"] * 1e3 / BASE.avg_load_w)
        assert r["supply_vs_load_life"] == pytest.approx(r["supply_vs_load"] * f["life_degradation_factor"])
        # the rated power listed makes supply equal load at the end of the life
        supply = r["capacity_factor"] * r["rated_needed_w"] * (1 - BASE.array_degradation_per_year) ** BASE.design_life_years
        assert supply == pytest.approx(BASE.avg_load_w)
    assert f["sso_supply_vs_load"] > 1.0 > f["inclined_supply_vs_load"]
    assert f["inclined_rated_needed_w"] > 1.3 * BASE.array_rated_w


def test_a_deficit_on_one_group_is_not_cancelled_by_a_surplus_on_the_other():
    """The fleet-average ratio looks close to 1 while one group is well short."""
    f = fleet_summary(BASE)
    pooled = f["capacity_factor"] * BASE.array_rated_w / BASE.avg_load_w
    assert abs(pooled - 1.0) < 0.05
    assert f["inclined_supply_vs_load"] < 0.9 and f["sso_supply_vs_load"] > 1.1


def test_fleet_factor_is_a_straight_line_in_the_sun_synchronous_share():
    f = fleet_summary(BASE)
    table = sso_share_table(BASE)
    assert table[0.0] == pytest.approx(f["inclined_cf"]) and table[1.0] == pytest.approx(f["sso_cf"])
    assert table[0.5] == pytest.approx(f["capacity_factor"])
    assert table[0.25] == pytest.approx(0.75 * f["inclined_cf"] + 0.25 * f["sso_cf"])


def test_command_line_and_figure(capsys, tmp_path):
    main([])
    assert "SOLAR CAPACITY FACTOR" in capsys.readouterr().out
    main(["--pointing", "one_axis"])
    assert "single-axis" in capsys.readouterr().out
    paths = make_figures(tmp_path)
    assert all(p.exists() and p.stat().st_size > 10_000 for p in paths)
