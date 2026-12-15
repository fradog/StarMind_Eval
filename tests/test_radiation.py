"""Tests for starmind/radiation.py (dose, upsets, array exposure, shielding)."""

import numpy as np
import pytest

from starmind import debris, power, radiation as rad
from starmind.assumptions import Assumptions

A = Assumptions()
SHELLS = rad.shell_names()


# ---- physics building blocks ------------------------------------------------
def test_proton_stopping_power_matches_reference_values():
    # NIST PSTAR: silicon at 10 MeV is about 34.8 MeV cm2/g; aluminum at 100 MeV about 5.68
    assert 34.0 < float(rad.proton_stopping_power(10.0, rad.SI_Z_OVER_A, rad.SI_I_EV)) < 36.5
    assert 5.5 < float(rad.proton_stopping_power(100.0, rad.AL_Z_OVER_A, rad.AL_I_EV)) < 5.9


def test_proton_range_grows_with_energy_and_matches_scale():
    e = np.array([5.0, 10.0, 50.0, 100.0, 200.0])
    r = rad.proton_range_al(e)
    assert np.all(np.diff(r) > 0)
    assert 0.12 < float(rad.proton_range_al(10.0)) < 0.22
    assert 9.0 < float(rad.proton_range_al(100.0)) < 11.5


def test_residual_energy_behaviour():
    assert float(rad.proton_residual_energy(50.0, 0.0)) == pytest.approx(50.0, rel=0.01)
    assert float(rad.proton_residual_energy(10.0, 5.0)) == 0.0            # stopped
    left = rad.proton_residual_energy(np.array([60.0, 100.0, 200.0]), 2.7)
    assert np.all(left > 0) and np.all(left < np.array([60.0, 100.0, 200.0]))
    assert np.all(np.diff(left) > 0)


def test_electron_stopping_power_and_range():
    assert 1.45 < float(rad.electron_stopping_power_si(1.0)) < 1.65     # ESTAR about 1.55
    assert 0.35 < float(rad.electron_range_al(1.0)) < 0.6
    assert float(rad.electron_range_al(5.0)) > float(rad.electron_range_al(2.0))
    assert float(rad.electron_residual_energy(0.5, 2.7)) == 0.0        # cannot cross 10 mm Al


def test_bremsstrahlung_yield_is_small_and_rises_with_energy():
    y = rad.bremsstrahlung_yield(np.array([0.5, 1.0, 5.0]))
    assert np.all(y > 0) and np.all(y < 0.1) and np.all(np.diff(y) > 0)


def test_shield_mass_thickness_conversion():
    assert rad.shield_g_cm2(10.0) == pytest.approx(2.699)


def test_differential_flux_sums_to_integral_difference():
    e = np.array([1.0, 10.0, 100.0])
    f = np.array([1000.0, 100.0, 1.0])
    centres, per_bin = rad.differential_flux(e, f)
    assert per_bin.sum() == pytest.approx(f[0] - f[-1], rel=1e-6)
    assert np.all(per_bin >= 0) and np.all(np.diff(centres) > 0)


# ---- the trapped-radiation table -------------------------------------------
def test_table_has_the_six_shells_and_reference_case():
    flux, orbit = rad.load_flux_table()
    assert SHELLS == [s.name for s in debris.SHELLS]
    assert rad.GOOGLE_REFERENCE_CASE in orbit
    for name in SHELLS + [rad.GOOGLE_REFERENCE_CASE]:
        for species in ("proton", "proton_max", "electron"):
            assert (name, species) in flux


def test_table_orbits_match_the_shells():
    for s in debris.SHELLS:
        alt, inc = rad.shell_orbit(s.name)
        assert alt == pytest.approx(s.mid_km)
        want = power.sso_inclination_deg(s.mid_km) if s.sun_synchronous else s.inclination_deg
        assert inc == pytest.approx(want, abs=0.01)


def test_integral_fluxes_never_rise_with_energy():
    flux, _ = rad.load_flux_table()
    for key, (e, f) in flux.items():
        assert np.all(np.diff(e) > 0), key
        assert np.all(f >= 0), key
        assert np.all(np.diff(f) <= 1e-9 * f[0] + 1e-12), key


def test_solar_max_has_fewer_trapped_protons_than_solar_min_at_these_altitudes():
    flux, _ = rad.load_flux_table()
    for name in SHELLS:
        assert flux[(name, "proton_max")][1][4] < flux[(name, "proton")][1][4]


# ---- dose -------------------------------------------------------------------
@pytest.mark.parametrize("name", SHELLS)
def test_dose_falls_as_the_shield_thickens(name):
    doses = [rad.dose_rad_per_year(name, mm)["total"] for mm in (0.5, 2, 5, 10, 20, 40)]
    assert all(b < a for a, b in zip(doses, doses[1:]))


def test_dose_parts_add_up_and_protons_dominate_at_10_mm():
    d = rad.dose_rad_per_year(SHELLS[1], 10.0)
    assert d["total"] == pytest.approx(d["protons"] + d["electrons"] + d["bremsstrahlung"])
    assert d["protons"] > 20 * (d["electrons"] + d["bremsstrahlung"])


def test_thin_shield_is_dominated_by_electrons():
    d = rad.dose_rad_per_year(SHELLS[1], 0.5)
    assert d["electrons"] > d["protons"]


def test_inclined_shells_get_more_dose_as_altitude_rises():
    inclined = [n for n, s in zip(SHELLS, debris.SHELLS) if not s.sun_synchronous]
    doses = [rad.dose_rad_per_year(n, 10.0)["total"] for n in inclined]
    assert doses == sorted(doses)
    assert doses[-1] > 3 * doses[0]


def test_solar_maximum_weight_lowers_the_dose():
    for name in SHELLS:
        hi = rad.dose_rad_per_year(name, 10.0, 0.0)["total"]
        lo = rad.dose_rad_per_year(name, 10.0, 1.0)["total"]
        mid = rad.dose_rad_per_year(name, 10.0, 0.5)["total"]
        assert lo < mid < hi


def test_agreement_with_googles_published_dose_is_within_a_factor_of_three():
    g = rad.google_check()
    assert g["published_rad_per_year"] == 150.0
    assert 0.5 < g["ratio"] < 3.0
    assert g["solar_max_rad_per_year"] < g["model_rad_per_year"] < g["solar_min_rad_per_year"]


# ---- chips ------------------------------------------------------------------
def test_life_dose_and_margin_are_consistent():
    for name in SHELLS:
        per_year = rad.dose_rad_per_year(name, A.radiation_shield_mm_al, A.proton_solar_max_weight)["total"]
        assert rad.life_dose_rad(A, name) == pytest.approx(per_year * A.design_life_years)
        assert rad.tid_margin(A, name) == pytest.approx(A.chip_tid_tolerance_rad / (per_year * A.design_life_years))
        assert rad.years_to_tolerance(A, name) * per_year == pytest.approx(A.chip_tid_tolerance_rad)


def test_more_shielding_gives_more_margin():
    thick = A.with_overrides(radiation_shield_mm_al=20.0)
    for name in SHELLS:
        assert rad.tid_margin(thick, name) > rad.tid_margin(A, name)


def test_upsets_scale_linearly_with_cross_section():
    double = A.with_overrides(gpu_see_cross_section_cm2=2 * A.gpu_see_cross_section_cm2)
    for name in SHELLS:
        assert rad.see_events_per_gpu_year(double, name) == pytest.approx(2 * rad.see_events_per_gpu_year(A, name))


def test_upsets_fall_as_the_threshold_energy_rises_and_vanish_above_the_belt():
    low = A.with_overrides(see_threshold_mev=10.0)
    high = A.with_overrides(see_threshold_mev=200.0)
    name = SHELLS[2]
    assert rad.see_events_per_gpu_year(low, name) > rad.see_events_per_gpu_year(A, name) > rad.see_events_per_gpu_year(high, name)
    beyond = A.with_overrides(see_threshold_mev=400.0, radiation_shield_mm_al=50.0)
    assert rad.see_events_per_gpu_year(beyond, name) == 0.0


def test_uncorrected_events_and_downtime_arithmetic():
    name = SHELLS[4]
    unc = rad.see_uncorrected_per_gpu_year(A, name)
    assert unc == pytest.approx(rad.see_events_per_gpu_year(A, name) * A.see_uncorrected_fraction)
    minutes_per_year = 365.25 * 24 * 60
    assert rad.see_downtime_fraction(A, name) == pytest.approx(unc * A.see_recovery_minutes / minutes_per_year)


def test_shielding_barely_changes_upsets_but_a_lot_changes_dose():
    thin = A.with_overrides(radiation_shield_mm_al=5.0)
    thick = A.with_overrides(radiation_shield_mm_al=20.0)
    name = SHELLS[4]
    dose_drop = rad.life_dose_rad(thin, name) / rad.life_dose_rad(thick, name)
    see_drop = rad.see_events_per_gpu_year(thin, name) / rad.see_events_per_gpu_year(thick, name)
    assert dose_drop > see_drop > 1.0


# ---- arrays and shielding mass ---------------------------------------------
def test_array_exposure_rises_with_altitude_and_thinner_glass():
    thin = A.with_overrides(array_coverglass_um=75.0)
    for name in SHELLS:
        assert rad.array_equivalent_fluence_life(thin, name) >= rad.array_equivalent_fluence_life(A, name)
    assert rad.array_equivalent_fluence_life(A, SHELLS[4]) > rad.array_equivalent_fluence_life(A, SHELLS[0])


def test_array_fluence_adds_protons_at_the_documented_exchange_rate():
    e, p = rad.array_fluence_per_year(A, SHELLS[1])
    life = A.design_life_years
    assert rad.array_equivalent_fluence_life(A, SHELLS[1]) == pytest.approx(
        (e + rad.PROTON_TO_ELECTRON_DAMAGE * p) * life)


def test_shield_mass_arithmetic():
    assert rad.shield_mass_kg(A) == pytest.approx(5.0 * 0.010 * 2.699 * 1000.0)
    assert rad.shield_mass_fraction(A) == pytest.approx(rad.shield_mass_kg(A) / A.satellite_mass_kg)
    assert rad.shield_mass_kg(A.with_overrides(radiation_shield_mm_al=20.0)) == pytest.approx(2 * rad.shield_mass_kg(A))


def test_thickness_for_target_dose_round_trips():
    name = SHELLS[1]
    mm = rad.shield_mm_for_dose(name, 150.0, A.proton_solar_max_weight)
    assert 0 < mm < 100
    # The dose-depth curve has small kinks (a few percent) where the tabulated
    # energies change slope, so the round trip is only good to that accuracy.
    assert rad.dose_rad_per_year(name, mm, A.proton_solar_max_weight)["total"] == pytest.approx(150.0, rel=0.07)
    assert rad.shield_mm_for_dose(name, 1e9) == 0.0


# ---- whole-model outputs ----------------------------------------------------
def test_shell_table_and_fleet_summary():
    rows = rad.shell_table(A)
    assert [r["shell"] for r in rows] == SHELLS
    fs = rad.fleet_summary(A)
    assert fs["fleet_events_per_year"] == pytest.approx(sum(r["fleet_events_per_year"] for r in rows))
    n_shell = A.constellation_size / 6
    r0 = rows[0]
    assert r0["fleet_events_per_year"] == pytest.approx(r0["see_per_gpu_year"] * A.gpus_per_satellite * n_shell)
    assert fs["worst"]["dose_rad_per_year"] == max(r["dose_rad_per_year"] for r in rows)
    assert fs["min_margin"] == min(r["tid_margin"] for r in rows)
    assert fs["total_gpus"] == A.constellation_size * A.gpus_per_satellite


def test_defaults_give_the_expected_picture():
    rows = {r["shell"]: r for r in rad.shell_table(A)}
    assert rows["565-585 km"]["tid_margin"] > 1.0
    assert rows["946-978 km"]["tid_margin"] < 1.0
    assert rows["946-978 km"]["dose_rad_per_year"] > 5 * rows["565-585 km"]["dose_rad_per_year"]


def test_cli_prints_report_and_writes_figures(tmp_path, capsys):
    rad.main(["--plot", "--outdir", str(tmp_path)])
    out = capsys.readouterr().out
    assert "RADIATION DAMAGE" in out and "Check against Google" in out
    assert (tmp_path / "radiation_dose_vs_shielding.png").exists()
    assert (tmp_path / "radiation_upsets.png").exists()
    assert (tmp_path / "radiation_dose_by_source.png").exists()


def test_cli_accepts_overrides(capsys):
    rad.main(["--set", "radiation_shield_mm_al=20"])
    assert "Shield 20 mm" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        rad.main(["--set", "not_a_name=1"])


def test_nuclear_losses_trim_the_proton_dose_slightly():
    name, x = SHELLS[1], rad.shield_g_cm2(10.0)
    centres, per_bin = rad._species_flux(name, "proton", 0.5)
    e_res = rad.proton_residual_energy(centres, x)
    s = np.where(e_res > 0, rad.proton_stopping_power(np.maximum(e_res, 1e-3), rad.SI_Z_OVER_A, rad.SI_I_EV), 0.0)
    plain = float(np.sum(per_bin * s)) * rad.MEV_CM2_PER_G_TO_GY_PER_S
    actual = rad.proton_dose_gy_per_s(name, x, 0.5)
    assert 0.90 < actual / plain < 0.999


def test_google_comparison_does_not_depend_on_the_users_shield_choice():
    # Google's figure is for 10 mm of aluminum only, so the comparison must stay at 10 mm.
    base = rad.fleet_summary(A)["google"]["ratio"]
    other = rad.fleet_summary(A.with_overrides(radiation_shield_mm_al=25.0))["google"]["ratio"]
    assert other == pytest.approx(base)
