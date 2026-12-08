"""
Tests for starmind/astronomy.py (brightness scaling, sky counts, streaks).

Includes hand calculations, exact scaling laws, geometric checks against known
results (e.g. the fraction of a uniform shell above the horizon), and golden
values for the default case.
"""

import math

import numpy as np
import pytest

from starmind.assumptions import Assumptions
from starmind.astronomy import (
    BLUEWALKER_3,
    CALIBRATIONS,
    IAU_LIMIT_MAG,
    NAKED_EYE_MAG,
    STARLINK_MINI,
    STARLINK_V1,
    _observer_position,
    _satellite_samples,
    apparent_magnitude,
    brightness_table,
    dimming_factor,
    magnitude_at_1000km,
    main,
    make_figures,
    normalized_magnitude,
    per_area_magnitude_needed,
    reflecting_area_m2,
    sky_counts,
    streaks_per_exposure,
    sunlit_mask,
    visible_sample,
    zenith_magnitude,
)
from starmind.debris import SHELLS

BASE = Assumptions()
R_E = 6371.0


# ---------------------------------------------------------------------------
# Calibration from measured satellites
# ---------------------------------------------------------------------------
def test_normalized_magnitude_hand_calculation():
    assert normalized_magnitude(7.22, 116.0) == pytest.approx(7.22 + 2.5 * math.log10(116.0))


def test_starlink_mini_calibration_value():
    assert STARLINK_MINI == pytest.approx(12.38, abs=0.01)


def test_starlink_v1_calibration_value():
    assert STARLINK_V1 == pytest.approx(9.44, abs=0.01)


def test_calibrations_are_ordered_from_faintest_to_brightest():
    assert STARLINK_MINI > STARLINK_V1 > BLUEWALKER_3
    assert [c[1] for c in CALIBRATIONS] == [STARLINK_MINI, STARLINK_V1, BLUEWALKER_3]


def test_mini_is_about_fifteen_times_fainter_per_area_than_v1():
    ratio = 10 ** (0.4 * (STARLINK_MINI - STARLINK_V1))
    assert 12 < ratio < 18


def test_default_per_area_magnitude_is_the_starlink_mini_value():
    assert BASE.per_area_magnitude == pytest.approx(STARLINK_MINI, abs=0.01)


# ---------------------------------------------------------------------------
# Brightness scaling laws
# ---------------------------------------------------------------------------
def test_reflecting_area_is_array_plus_radiator():
    assert reflecting_area_m2(BASE) == pytest.approx(1000.0)


def test_doubling_area_makes_the_satellite_0_753_magnitudes_brighter():
    small = magnitude_at_1000km(BASE.with_overrides(array_rated_w=105e3, rad_area_m2=80.0))
    big = magnitude_at_1000km(BASE.with_overrides(array_rated_w=210e3, rad_area_m2=160.0))
    assert small - big == pytest.approx(2.5 * math.log10(2.0), rel=1e-6)


def test_doubling_distance_makes_it_1_505_magnitudes_fainter():
    assert apparent_magnitude(5.0, 2000.0) - apparent_magnitude(5.0, 1000.0) == pytest.approx(
        5.0 * math.log10(2.0), rel=1e-9)


def test_apparent_magnitude_at_1000_km_equals_the_1000_km_magnitude():
    assert float(apparent_magnitude(4.4, 1000.0)) == pytest.approx(4.4)


def test_zenith_magnitude_hand_calculation():
    expected = (STARLINK_MINI - 2.5 * math.log10(1000.0)) + 5 * math.log10(575.0 / 1000.0)
    assert zenith_magnitude(BASE) == pytest.approx(expected, abs=0.01)
    assert zenith_magnitude(BASE) == pytest.approx(3.68, abs=0.02)


def test_brighter_calibration_gives_smaller_magnitude():
    mags = [zenith_magnitude(BASE, c[1]) for c in CALIBRATIONS]
    assert mags == sorted(mags, reverse=True)       # Mini faintest ... BW3 brightest


def test_needed_per_area_magnitude_hits_the_target_exactly():
    needed = per_area_magnitude_needed(BASE, 7.0)
    assert zenith_magnitude(BASE, needed) == pytest.approx(7.0, abs=1e-9)


def test_golden_dimming_needed_to_reach_magnitude_7():
    rows = {r["label"].split()[1]: r for r in brightness_table(BASE)}
    mini = brightness_table(BASE)[0]
    v1 = brightness_table(BASE)[1]
    assert mini["dimming_needed_for_7"] == pytest.approx(21, rel=0.05)
    assert v1["dimming_needed_for_7"] == pytest.approx(319, rel=0.05)
    assert mini["dimming_needed_for_6"] == pytest.approx(8, rel=0.1)


def test_dimming_factor_is_one_magnitude_difference_of_2_512():
    assert dimming_factor(10.0, 11.0) == pytest.approx(10 ** 0.4)


def test_every_calibration_is_brighter_than_the_professional_limit_overhead():
    for row in brightness_table(BASE):
        assert row["zenith_mag"] < IAU_LIMIT_MAG
        assert row["times_brighter_than_limit7"] > 1.0


def test_even_the_faintest_calibration_is_visible_to_the_naked_eye():
    assert zenith_magnitude(BASE, STARLINK_MINI) < NAKED_EYE_MAG


# ---------------------------------------------------------------------------
# Geometry building blocks
# ---------------------------------------------------------------------------
def test_observer_sun_elevation_matches_the_requested_depression():
    for dep, lat in ((6, -30), (18, 20), (18, 50), (30, 0)):
        obs = _observer_position(dep, lat)
        sun_sin_alt = obs[0] / np.linalg.norm(obs)       # Sun is along +x
        assert math.degrees(math.asin(sun_sin_alt)) == pytest.approx(-dep, abs=1e-6)


def test_observer_has_the_requested_latitude():
    obs = _observer_position(18, 35.0)
    assert math.degrees(math.asin(obs[2] / np.linalg.norm(obs))) == pytest.approx(35.0, abs=1e-6)


def test_impossible_depression_returns_none():
    """At 80° latitude the Sun never gets 40° below the horizon at equinox."""
    assert _observer_position(40, 80.0) is None


def test_earth_shadow_logic():
    behind_earth = np.array([[-7000.0, 0.0, 0.0]])
    behind_but_off_axis = np.array([[-7000.0, 7000.0, 0.0]])
    in_front = np.array([[7000.0, 0.0, 0.0]])
    assert not sunlit_mask(behind_earth)[0]
    assert sunlit_mask(behind_but_off_axis)[0]
    assert sunlit_mask(in_front)[0]


def test_samples_lie_on_the_shell_radius_with_circular_speed():
    rng = np.random.default_rng(0)
    for shell in SHELLS:
        pos, vel = _satellite_samples(shell, BASE, 2000, rng)
        r = R_E + shell.mid_km
        assert np.linalg.norm(pos, axis=1) == pytest.approx(r, rel=1e-9)
        expected_speed = math.sqrt(3.986004418e14 / (r * 1e3)) / 1e3
        assert np.linalg.norm(vel, axis=1) == pytest.approx(expected_speed, rel=1e-9)
        assert np.abs(np.sum(pos * vel, axis=1)).max() < 1e-6 * r * expected_speed  # velocity is tangential


def test_inclined_shell_never_exceeds_its_inclination_in_latitude():
    rng = np.random.default_rng(1)
    shell = SHELLS[0]                                         # 29 degrees
    pos, _ = _satellite_samples(shell, BASE, 5000, rng)
    lat = np.degrees(np.arcsin(pos[:, 2] / np.linalg.norm(pos, axis=1)))
    assert np.abs(lat).max() <= shell.inclination_deg + 1e-6


def test_dawn_dusk_shell_stays_within_its_tilt_of_the_terminator():
    """A dawn-dusk orbit plane is tilted (inclination - 90) degrees from the terminator,
    so its satellites never stray farther than that from it."""
    rng = np.random.default_rng(2)
    shell = SHELLS[1]                                         # 97.7 degrees
    pos, _ = _satellite_samples(shell, BASE, 5000, rng)
    angle_from_terminator = np.degrees(np.arcsin(np.abs(pos[:, 0]) / np.linalg.norm(pos, axis=1)))
    assert angle_from_terminator.max() == pytest.approx(shell.inclination_deg - 90.0, abs=0.01)


def test_uniform_sphere_fraction_above_horizon_matches_the_spherical_cap_formula():
    """Known result: the fraction of a uniform shell above elevation e is (1 - cos(theta)) / 2,
    where theta is the Earth-central angle of the visibility cap."""
    rng = np.random.default_rng(3)
    h = 575.0
    r = R_E + h
    n = 400_000
    v = rng.normal(size=(n, 3))
    pos = r * v / np.linalg.norm(v, axis=1, keepdims=True)
    observer = np.array([0.0, 0.0, R_E])
    for e_min in (0.0, 20.0, 45.0):
        vis = visible_sample(pos, np.zeros_like(pos), observer, e_min, sunlit_only=False)
        e = math.radians(e_min)
        theta = math.acos(R_E * math.cos(e) / r) - e
        expected = (1.0 - math.cos(theta)) / 2.0
        assert len(vis["range_km"]) / n == pytest.approx(expected, rel=0.06)


def test_visible_range_is_never_below_altitude_or_above_the_horizon_distance():
    rng = np.random.default_rng(4)
    shell = SHELLS[0]
    pos, vel = _satellite_samples(shell, BASE, 50_000, rng)
    vis = visible_sample(pos, vel, _observer_position(12, 20.0), 0.0)
    horizon_range = math.sqrt((R_E + shell.mid_km) ** 2 - R_E**2)
    assert vis["range_km"].min() >= shell.mid_km - 1e-6
    assert vis["range_km"].max() <= horizon_range + 1e-6


def test_angular_speed_is_largest_for_close_satellites():
    rng = np.random.default_rng(5)
    pos, vel = _satellite_samples(SHELLS[0], BASE, 50_000, rng)
    vis = visible_sample(pos, vel, _observer_position(12, 20.0), 0.0)
    near = vis["omega_rad_s"][vis["range_km"] < 800].mean()
    far = vis["omega_rad_s"][vis["range_km"] > 1800].mean()
    assert near > far


# ---------------------------------------------------------------------------
# Sky counts
# ---------------------------------------------------------------------------
def test_counts_scale_linearly_with_constellation_size():
    small = sky_counts(BASE.with_overrides(constellation_size=5e5), 18)
    big = sky_counts(BASE, 18)
    assert big["total_sunlit"] == pytest.approx(2 * small["total_sunlit"], rel=1e-9)


def test_counts_are_reproducible():
    one = sky_counts(BASE, 18)["total_sunlit"]
    two = sky_counts(BASE, 18)["total_sunlit"]
    assert one == two


def test_brighter_counts_never_exceed_sunlit_counts():
    for dep in (6, 18, 30):
        r = sky_counts(BASE, dep)
        assert r["total_bright6"] <= r["total_bright7"] + 1e-9
        assert r["total_bright7"] <= r["total_sunlit"] * 1.05    # scatter can lift a few above


def test_fainter_satellites_mean_fewer_bright_ones_but_the_same_number_sunlit():
    mini = sky_counts(BASE, 18)
    faint = sky_counts(BASE, 18, per_area=STARLINK_MINI + 5.0)
    assert faint["total_sunlit"] == pytest.approx(mini["total_sunlit"])
    assert faint["total_bright6"] < mini["total_bright6"]


def test_sky_empties_late_at_night():
    counts = [sky_counts(BASE, d)["total_sunlit"] for d in (18, 30, 40)]
    assert counts == sorted(counts, reverse=True)
    assert counts[-1] < 0.1 * counts[0]


def test_dawn_dusk_shells_are_invisible_at_astronomical_twilight_from_chile():
    """They sit on the terminator, more than the 20-degree-elevation visibility radius away."""
    r = sky_counts(BASE, 18)
    for entry in r["shells"]:
        if entry["shell"].sun_synchronous:
            assert entry["sunlit"] == 0.0


def test_dawn_dusk_shells_do_show_up_in_civil_twilight():
    r = sky_counts(BASE, 6)
    assert sum(e["sunlit"] for e in r["shells"] if e["shell"].sun_synchronous) > 0


def test_spreading_sso_planes_over_all_local_times_adds_satellites_at_night():
    spread = sky_counts(BASE.with_overrides(sso_ltan_spread_hours=12.0), 18)["total_sunlit"]
    dusk = sky_counts(BASE, 18)["total_sunlit"]
    assert spread > dusk


def test_high_latitude_observers_see_sun_synchronous_satellites_at_twilight():
    r = sky_counts(BASE, 18, latitude_deg=50.0)
    assert sum(e["sunlit"] for e in r["shells"] if e["shell"].sun_synchronous) > 0


def test_inclined_shells_do_not_reach_high_latitude_observers():
    r = sky_counts(BASE, 18, latitude_deg=60.0)
    inclined = [e["sunlit"] for e in r["shells"] if not e["shell"].sun_synchronous]
    assert max(inclined) == pytest.approx(0.0, abs=1.0)


def test_impossible_geometry_gives_zero_counts():
    r = sky_counts(BASE, 40, latitude_deg=80.0)
    assert not r["possible"] and r["total_sunlit"] == 0.0


def test_golden_counts_at_astronomical_twilight():
    r = sky_counts(BASE, 18)
    assert r["total_sunlit"] == pytest.approx(8270, rel=0.08)
    assert r["total_bright7"] == pytest.approx(7970, rel=0.08)
    assert r["total_bright6"] == pytest.approx(6430, rel=0.1)


# ---------------------------------------------------------------------------
# Streaks
# ---------------------------------------------------------------------------
def test_streak_expectation_grows_with_exposure_time():
    short = streaks_per_exposure(BASE, 18, exposure_s=5.0)["expected"]
    long = streaks_per_exposure(BASE, 18, exposure_s=60.0)["expected"]
    assert long > short


def test_streak_expectation_grows_with_field_of_view():
    narrow = streaks_per_exposure(BASE, 18, fov_deg=1.0)["expected"]
    wide = streaks_per_exposure(BASE, 18, fov_deg=3.5)["expected"]
    assert wide > narrow


def test_streak_probability_is_consistent_with_the_expectation():
    r = streaks_per_exposure(BASE, 30)
    assert r["probability"] == pytest.approx(1.0 - math.exp(-r["expected"]))
    assert 0.0 <= r["probability"] <= 1.0


def test_zero_exposure_still_catches_satellites_inside_the_field():
    inst = streaks_per_exposure(BASE, 18, exposure_s=0.0)
    area = math.pi * (3.5 / 2) ** 2
    assert inst["expected"] == pytest.approx(inst["sky_density_per_deg2"] * area, rel=1e-9)


def test_requiring_brighter_satellites_lowers_the_expectation():
    everything = streaks_per_exposure(BASE, 18)["expected"]
    bright = streaks_per_exposure(BASE, 18, magnitude_limit=4.0)["expected"]
    assert bright < everything


def test_golden_streak_numbers():
    assert streaks_per_exposure(BASE, 18)["expected"] == pytest.approx(16.4, rel=0.1)
    assert streaks_per_exposure(BASE, 30)["expected"] == pytest.approx(4.5, rel=0.15)
    assert streaks_per_exposure(BASE, 40)["probability"] == pytest.approx(0.32, abs=0.1)
    assert streaks_per_exposure(BASE, 50)["expected"] == 0.0


# ---------------------------------------------------------------------------
# Command line and figures
# ---------------------------------------------------------------------------
def test_command_line_report_has_all_sections(capsys):
    main([])
    out = capsys.readouterr().out
    for section in ("HOW BRIGHT IS ONE SATELLITE", "SATELLITES IN THE SKY",
                    "SAME COUNT AT DIFFERENT OBSERVATORY LATITUDES", "STREAKS PER"):
        assert section in out


def test_command_line_override_changes_the_report(capsys):
    main(["--set", "per_area_magnitude=16"])
    assert "16.00 per m²" in capsys.readouterr().out


def test_figures_are_created(tmp_path):
    paths = make_figures(tmp_path)
    assert len(paths) == 2
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000
