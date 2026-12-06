"""
Tests for starmind/debris.py (decay, dead satellites, collisions, fragments).

Mix of: hand calculations, scaling laws that must hold exactly, direction-of-
change checks, a check against SpaceX's own Starlink decay figure, and golden
values for the default case.
"""

import math

import numpy as np
import pytest

from starmind.assumptions import Assumptions
from starmind.debris import (
    ATTITUDES,
    ESA_LEO_MASS_TONNES,
    SHELLS,
    SOLAR_LEVELS,
    attitude_areas_m2,
    catastrophic_projectile_mass_kg,
    decay_time_years,
    decay_time_years_ballistic,
    density_kg_m3,
    derelict_inventory,
    disposal_collision_probability,
    encounter_rate_per_year,
    fragments_from_collision,
    main,
    make_figures,
    max_altitude_for_lifetime_km,
    max_failure_rate_for_target,
    pair_cross_section_km2,
    required_avoidance_success,
    satellites_per_shell,
    shell_collision_risk,
    shell_decay_table,
    shell_volume_km3,
    spatial_density_per_km3,
    sphere_diameter_m,
    starlink_check,
)

BASE = Assumptions()


# ---------------------------------------------------------------------------
# Atmosphere table
# ---------------------------------------------------------------------------
def test_density_falls_with_altitude():
    alts = np.arange(200, 1100, 50)
    for level in SOLAR_LEVELS:
        rho = density_kg_m3(alts, level)
        assert (np.diff(rho) < 0).all()


def test_more_solar_activity_means_denser_air_at_orbital_altitudes():
    for alt in (400, 600, 800, 1000):
        low, mod, high = (float(density_kg_m3(alt, lvl)) for lvl in SOLAR_LEVELS)
        assert low < mod < high


def test_density_at_600_km_is_in_the_expected_range():
    """Textbook values at 600 km span roughly 1e-14 to 1e-12 kg/m^3."""
    for level in SOLAR_LEVELS:
        assert 1e-15 < float(density_kg_m3(600, level)) < 1e-11


def test_density_outside_the_table_is_refused():
    with pytest.raises(ValueError):
        density_kg_m3(50)
    with pytest.raises(ValueError):
        density_kg_m3(2000)
    with pytest.raises(ValueError):
        density_kg_m3(600, "extreme")


# ---------------------------------------------------------------------------
# Decay time
# ---------------------------------------------------------------------------
def test_model_matches_spacexs_own_starlink_decay_figure():
    """SpaceX's FCC report gives 0.81 years for area-to-mass 0.075 at 462 km [R23].
    Solar activity is declining in 2026, so the low-activity case should agree."""
    assert starlink_check("low") == pytest.approx(0.81, rel=0.15)


def test_decay_time_is_zero_at_or_below_the_end_altitude():
    assert decay_time_years_ballistic(200.0, 0.1) == 0.0
    assert decay_time_years_ballistic(150.0, 0.1) == 0.0


def test_higher_orbits_last_longer():
    times = [decay_time_years_ballistic(h, 0.1) for h in (400, 500, 600, 700, 800, 900)]
    assert times == sorted(times)


def test_decay_time_is_inversely_proportional_to_area_to_mass():
    """Doubling the area-to-mass ratio exactly halves the lifetime."""
    one = decay_time_years_ballistic(650, 0.05)
    two = decay_time_years_ballistic(650, 0.10)
    assert one == pytest.approx(2.0 * two, rel=1e-9)


def test_solar_activity_ordering_of_lifetimes():
    low, mod, high = (decay_time_years(700, 500.0, BASE, lvl) for lvl in SOLAR_LEVELS)
    assert low > mod > high


def test_edge_on_satellite_lives_much_longer_than_a_tumbling_one():
    areas = attitude_areas_m2(BASE)
    tumbling = decay_time_years(575, areas["tumbling"], BASE)
    edge_on = decay_time_years(575, areas["edge_on"], BASE)
    assert edge_on / tumbling == pytest.approx(areas["tumbling"] / areas["edge_on"], rel=1e-6)


def test_max_altitude_for_five_years_is_consistent_with_decay_time():
    areas = attitude_areas_m2(BASE)
    alt = max_altitude_for_lifetime_km(5.0, areas["tumbling"], BASE, "moderate")
    assert decay_time_years(alt, areas["tumbling"], BASE, "moderate") == pytest.approx(5.0, rel=0.02)


def test_max_altitude_is_lower_for_a_longer_lived_attitude():
    areas = attitude_areas_m2(BASE)
    tumbling = max_altitude_for_lifetime_km(5.0, areas["tumbling"], BASE)
    edge_on = max_altitude_for_lifetime_km(5.0, areas["edge_on"], BASE)
    assert edge_on < tumbling


# ---------------------------------------------------------------------------
# Geometry and shells
# ---------------------------------------------------------------------------
def test_attitude_areas():
    areas = attitude_areas_m2(BASE)
    assert areas["tumbling"] == pytest.approx(500.0)       # (840 + 160) / 2
    assert areas["broadside"] == pytest.approx(1000.0)
    assert areas["edge_on"] == BASE.min_drag_area_m2
    assert set(areas) == set(ATTITUDES)


def test_six_shells_match_the_fcc_order_header():
    assert len(SHELLS) == 6
    assert [s.alt_min_km for s in SHELLS] == [550, 565, 686, 707, 946, 967]
    assert [s.alt_max_km for s in SHELLS] == [568, 585, 718, 744, 978, 1002]
    assert [s.sun_synchronous for s in SHELLS] == [False, True, False, True, False, True]
    assert [s.debris_plan_accepted for s in SHELLS] == [True, True, False, False, False, False]


def test_satellites_split_equally_across_shells():
    assert satellites_per_shell(BASE) == pytest.approx(1e6 / 6)


def test_shell_volume_hand_calculation():
    r = 6371.0 + 575.0
    assert shell_volume_km3(575.0, 50.0) == pytest.approx(4 * math.pi * r**2 * 50.0)


# ---------------------------------------------------------------------------
# Dead satellites
# ---------------------------------------------------------------------------
def test_failures_per_year_per_shell():
    inv = derelict_inventory(BASE, SHELLS[0])
    assert inv["failures_per_year"] == pytest.approx(1e6 / 6 * 8e-4)


def test_dead_count_is_failures_times_the_shorter_of_license_term_and_decay():
    for shell in SHELLS:
        inv = derelict_inventory(BASE, shell)
        expected = inv["failures_per_year"] * min(BASE.license_years, inv["decay_years"])
        assert inv["count"] == pytest.approx(expected)


def test_long_lived_dead_satellites_accumulate_linearly_in_the_top_shells():
    inv = derelict_inventory(BASE, SHELLS[-1])
    assert inv["decay_years"] > BASE.license_years
    assert inv["count"] == pytest.approx(inv["failures_per_year"] * BASE.license_years)


def test_dead_mass_is_count_times_satellite_mass():
    inv = derelict_inventory(BASE, SHELLS[3])
    assert inv["mass_tonnes"] == pytest.approx(inv["count"] * BASE.satellite_mass_kg / 1e3)


def test_no_failures_means_no_dead_satellites():
    inv = derelict_inventory(BASE.with_overrides(failure_rate_per_year=0.0), SHELLS[-1])
    assert inv["count"] == 0.0


def test_golden_dead_satellite_totals():
    """Default case: dead mass after 15 years exceeds everything now in LEO."""
    total_mass = sum(derelict_inventory(BASE, s)["mass_tonnes"] for s in SHELLS)
    assert total_mass == pytest.approx(10978, rel=0.05)
    assert total_mass > ESA_LEO_MASS_TONNES


def test_edge_on_dead_satellites_accumulate_more_than_tumbling_ones():
    tumbling = sum(derelict_inventory(BASE, s, "tumbling")["count"] for s in SHELLS)
    edge_on = sum(derelict_inventory(BASE, s, "edge_on")["count"] for s in SHELLS)
    assert edge_on > tumbling


# ---------------------------------------------------------------------------
# Gas-model collision rates
# ---------------------------------------------------------------------------
def test_pair_cross_section_of_identical_discs_is_four_times_the_area():
    assert pair_cross_section_km2(100.0, 100.0) == pytest.approx(4 * 100.0 / 1e6)


def test_encounter_rate_hand_calculation():
    rate = encounter_rate_per_year(1e-6, 1e-3, 10.0)
    assert rate == pytest.approx(1e-6 * 1e-3 * 10.0 * 365.25 * 86400)


def test_shell_density_is_count_over_volume():
    n = spatial_density_per_km3(166_667, 575.0, 50.0)
    assert n == pytest.approx(166_667 / shell_volume_km3(575.0, 50.0))


def test_each_shell_is_about_a_hundred_times_denser_than_the_tracked_background():
    r = shell_collision_risk(BASE, SHELLS[1])
    assert 50 < r["density_vs_background"] < 200


def test_perfect_avoidance_removes_tracked_debris_losses():
    r = shell_collision_risk(BASE.with_overrides(avoidance_success=1.0), SHELLS[1])
    assert r["loss_from_10cm_per_sat_year"] == pytest.approx(0.0, abs=1e-12)
    assert r["derelict_vs_active_per_year"] == pytest.approx(0.0, abs=1e-12)
    assert r["catastrophic_trackable_per_year"] == pytest.approx(0.0, abs=1e-12)


def test_small_untracked_debris_dominates_losses_at_default_settings():
    r = shell_collision_risk(BASE, SHELLS[1])
    assert r["loss_from_small_per_sat_year"] > 10 * r["loss_from_10cm_per_sat_year"]


def test_losses_scale_linearly_with_background_density():
    low = shell_collision_risk(BASE, SHELLS[1])["loss_per_sat_year"]
    high = shell_collision_risk(BASE.with_overrides(
        background_density_1cm_per_km3=BASE.background_density_1cm_per_km3 * 2,
        background_density_10cm_per_km3=BASE.background_density_10cm_per_km3 * 2), SHELLS[1])["loss_per_sat_year"]
    assert high == pytest.approx(2 * low, rel=1e-6)


def test_losses_scale_with_cross_section():
    """A satellite with a larger array is hit proportionally more often."""
    small = shell_collision_risk(BASE.with_overrides(array_rated_w=105e3), SHELLS[1])["loss_per_sat_year"]
    big = shell_collision_risk(BASE, SHELLS[1])["loss_per_sat_year"]
    assert big > small


def test_dead_dead_collisions_grow_with_the_square_of_the_failure_rate():
    """In the top shell dead satellites accumulate linearly, so doubling the
    failure rate doubles the count and quadruples pair collisions."""
    base = shell_collision_risk(BASE, SHELLS[-1])["derelict_vs_derelict_per_year"]
    doubled = shell_collision_risk(BASE.with_overrides(failure_rate_per_year=1.6e-3),
                                   SHELLS[-1])["derelict_vs_derelict_per_year"]
    assert doubled == pytest.approx(4 * base, rel=1e-6)


def test_dead_dead_collisions_scale_linearly_with_relative_speed():
    slow = shell_collision_risk(BASE.with_overrides(relative_velocity_km_s=5.0), SHELLS[-1])
    fast = shell_collision_risk(BASE.with_overrides(relative_velocity_km_s=10.0), SHELLS[-1])
    assert fast["derelict_vs_derelict_per_year"] == pytest.approx(
        2 * slow["derelict_vs_derelict_per_year"], rel=1e-6)


def test_thinner_shells_are_denser_and_riskier():
    thick = shell_collision_risk(BASE.with_overrides(shell_thickness_km=100.0), SHELLS[-1])
    thin = shell_collision_risk(BASE.with_overrides(shell_thickness_km=25.0), SHELLS[-1])
    assert thin["density_per_km3"] > thick["density_per_km3"]
    assert thin["derelict_vs_derelict_per_year"] > thick["derelict_vs_derelict_per_year"]


def test_high_shells_have_far_more_dead_dead_collisions_than_low_shells():
    low = shell_collision_risk(BASE, SHELLS[1])["derelict_vs_derelict_per_year"]
    high = shell_collision_risk(BASE, SHELLS[-1])["derelict_vs_derelict_per_year"]
    assert high > 100 * low


def test_golden_collision_numbers_for_the_default_case():
    risks = [shell_collision_risk(BASE, s) for s in SHELLS]
    assert sum(r["derelict_vs_derelict_per_year"] for r in risks) == pytest.approx(76.5, rel=0.1)
    assert sum(r["catastrophic_trackable_per_year"] for r in risks) == pytest.approx(0.9, rel=0.15)
    assert risks[1]["loss_per_sat_year"] == pytest.approx(0.029, rel=0.1)


def test_uncoordinated_working_satellites_would_collide_constantly():
    assert shell_collision_risk(BASE, SHELLS[1])["uncoordinated_encounters_per_sat_year"] > 1.0


# ---------------------------------------------------------------------------
# What would have to be true
# ---------------------------------------------------------------------------
def test_failure_rate_needed_for_a_target_actually_meets_the_target():
    shell = SHELLS[-1]
    rate = max_failure_rate_for_target(BASE, shell, 0.1)
    got = shell_collision_risk(BASE.with_overrides(failure_rate_per_year=rate),
                               shell)["derelict_vs_derelict_per_year"]
    assert got == pytest.approx(0.1, rel=0.02)


def test_stricter_targets_need_lower_failure_rates():
    shell = SHELLS[-1]
    rates = [max_failure_rate_for_target(BASE, shell, t) for t in (1.0, 0.1, 0.01)]
    assert rates == sorted(rates, reverse=True)
    assert rates[0] < BASE.failure_rate_per_year        # the default rate is too high


def test_required_avoidance_success_is_a_probability_and_rises_with_stricter_targets():
    loose = required_avoidance_success(BASE, SHELLS[1], 1.0)
    tight = required_avoidance_success(BASE, SHELLS[1], 0.001)
    assert 0.0 <= loose <= tight <= 1.0


# ---------------------------------------------------------------------------
# Compliance table
# ---------------------------------------------------------------------------
def test_decay_table_has_a_row_for_every_shell_and_attitude():
    rows = shell_decay_table(BASE)
    assert len(rows) == len(SHELLS) * len(ATTITUDES)


def test_lowest_shells_meet_the_five_year_rule_only_if_the_dead_satellite_tumbles():
    rows = {(r["shell"].name, r["attitude"]): r for r in shell_decay_table(BASE)}
    assert rows[("565-585 km", "tumbling")]["meets_5yr_all"]
    assert not rows[("565-585 km", "edge_on")]["meets_5yr_all"]
    assert rows[("565-585 km", "edge_on")]["years"]["low"] > 5.0


def test_top_shells_fail_the_five_year_rule_for_every_attitude():
    for row in shell_decay_table(BASE):
        if row["shell"].alt_min_km >= 946:
            assert not row["meets_5yr_moderate"]


def test_disposal_hit_probability_is_a_probability_and_grows_with_time_aloft():
    low = disposal_collision_probability(BASE, SHELLS[0])
    high = disposal_collision_probability(BASE, SHELLS[-1])
    assert 0.0 <= low < high <= 1.0


def test_the_satellite_cannot_meet_esas_disposal_hit_limit_at_default_density():
    """A 500 m^2 satellite exposes itself to a 1e-3 hit probability within days."""
    for row in shell_decay_table(BASE):
        assert row["hit_probability"] > 1e-3


# ---------------------------------------------------------------------------
# One collision
# ---------------------------------------------------------------------------
def test_catastrophic_projectile_is_about_two_kilograms_and_eleven_centimetres():
    mass = catastrophic_projectile_mass_kg(2333.0, 10.0)
    assert mass == pytest.approx(1.87, abs=0.05)
    assert sphere_diameter_m(mass) == pytest.approx(0.108, abs=0.005)


def test_two_satellites_colliding_produce_thousands_of_large_fragments():
    n = fragments_from_collision(2333.0, 2333.0, 10.0, 0.1)
    assert n == pytest.approx(2895, rel=0.02)


def test_smaller_fragments_are_far_more_numerous():
    big = fragments_from_collision(2333.0, 2333.0, 10.0, 0.1)
    small = fragments_from_collision(2333.0, 2333.0, 10.0, 0.01)
    assert small / big == pytest.approx(10 ** 1.71, rel=1e-6)


def test_a_small_projectile_makes_a_crater_not_a_catastrophe():
    """A 1 cm object (about 1.5 g) is far below the 40 J/g threshold."""
    cratering = fragments_from_collision(2333.0, 0.0015, 10.0, 0.1)
    catastrophic = fragments_from_collision(2333.0, 2333.0, 10.0, 0.1)
    assert cratering < catastrophic / 100


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_has_all_sections(capsys):
    main([])
    out = capsys.readouterr().out
    for section in ("SATELLITE GEOMETRY", "MODEL CHECK", "DECAY OF A FAILED SATELLITE",
                    "DEAD SATELLITES", "COLLISIONS", "WHAT WOULD HAVE TO BE TRUE", "ONE COLLISION"):
        assert section in out


def test_command_line_override_changes_the_report(capsys):
    main(["--set", "failure_rate_per_year=0"])
    out = capsys.readouterr().out
    assert "failure rate 0.0e+00" in out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
