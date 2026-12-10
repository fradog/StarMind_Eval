"""
Tests for starmind/reentry.py (surface-area scale check for re-entry alumina).

Uses hand calculations, exact scaling laws and the identity that the break-even
diameter really gives a ratio of one.
"""

import math

import pytest

from starmind.assumptions import Assumptions
from starmind.reentry import (
    AL2O3_MOLAR_MASS,
    STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM,
    accumulated_surface_m2,
    added_surface_per_year_m2,
    alumina_per_year_t,
    alumina_per_year_upper_bound_t,
    background_surface_m2,
    breakeven_diameter_nm,
    implied_conversion_fraction,
    main,
    make_figures,
    ratio_table,
    scenario_ratios,
    surface_area_per_kg_m2,
    surface_ratio,
    zone_area_fraction,
    zone_volume_m3,
)

BASE = Assumptions()


def test_stoichiometric_ratio_is_the_molar_mass_ratio():
    assert STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM == pytest.approx(1.8895, abs=1e-3)
    assert STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM == pytest.approx(AL2O3_MOLAR_MASS / 53.964, rel=1e-3)


def test_default_yield_is_about_a_fifth_of_full_conversion():
    assert implied_conversion_fraction(BASE) == pytest.approx(0.2117, abs=1e-3)


def test_upper_bound_is_the_yield_ratio_times_the_baseline():
    ratio = alumina_per_year_upper_bound_t(BASE) / alumina_per_year_t(BASE)
    assert ratio == pytest.approx(1.0 / implied_conversion_fraction(BASE), rel=1e-9)


def test_surface_per_kg_matches_hand_calculation():
    """6 / (3950 kg/m3 x 50e-9 m) = 30,380 m2 per kg."""
    assert surface_area_per_kg_m2(BASE) == pytest.approx(6.0 / (3950.0 * 50e-9), rel=1e-12)
    assert surface_area_per_kg_m2(BASE) == pytest.approx(30380.0, rel=1e-3)


def test_surface_per_kg_is_inversely_proportional_to_diameter():
    assert surface_area_per_kg_m2(BASE, 10.0) == pytest.approx(5.0 * surface_area_per_kg_m2(BASE, 50.0))


def test_a_sphere_check_on_the_surface_formula():
    """One 100 nm sphere: area / mass must equal 6/(rho d)."""
    d = 100e-9
    area = math.pi * d ** 2
    mass = BASE.alumina_density_kg_m3 * math.pi * d ** 3 / 6.0
    assert area / mass == pytest.approx(surface_area_per_kg_m2(BASE, 100.0), rel=1e-12)


def test_zone_area_fraction_known_values():
    assert zone_area_fraction(0.0) == pytest.approx(1.0)
    assert zone_area_fraction(30.0) == pytest.approx(0.5)
    assert zone_area_fraction(90.0) == pytest.approx(0.0, abs=1e-12)


def test_zone_volume_matches_thin_shell_estimate():
    a = BASE.with_overrides(aerosol_zone_min_latitude_deg=0.0)
    r_mid = (6371.0 + 22.5) * 1e3
    expected = 4.0 * math.pi * r_mid ** 2 * 15e3
    assert zone_volume_m3(a) == pytest.approx(expected, rel=5e-3)


def test_background_surface_unit_conversion():
    """1 um2/cm3 = 1e-6 m2/m3."""
    assert background_surface_m2(BASE) == pytest.approx(0.75e-6 * zone_volume_m3(BASE), rel=1e-12)


def test_ratio_is_linear_in_mass_and_residence_and_inverse_in_diameter():
    base = surface_ratio(BASE)
    assert surface_ratio(BASE, tonnes_per_year=2 * alumina_per_year_t(BASE)) == pytest.approx(2 * base)
    assert surface_ratio(BASE, residence_years=2 * BASE.alumina_residence_years) == pytest.approx(2 * base)
    assert surface_ratio(BASE, diameter_nm=2 * BASE.alumina_particle_diameter_nm) == pytest.approx(base / 2)


def test_ratio_scales_with_the_fraction_reaching_the_layer():
    half = BASE.with_overrides(alumina_fraction_reaching_layer=0.5)
    assert surface_ratio(half) == pytest.approx(0.5 * surface_ratio(BASE))


def test_breakeven_diameter_gives_a_ratio_of_one():
    d = breakeven_diameter_nm(BASE)
    assert surface_ratio(BASE, diameter_nm=d) == pytest.approx(1.0, rel=1e-9)
    assert surface_ratio(BASE, diameter_nm=d / 2) > 1.0 > surface_ratio(BASE, diameter_nm=2 * d)


def test_smaller_natural_aerosol_surface_makes_the_ratio_larger():
    clean = BASE.with_overrides(background_aerosol_sad_um2_cm3=0.375)
    assert surface_ratio(clean) == pytest.approx(2 * surface_ratio(BASE))


def test_golden_values_for_the_defaults():
    assert added_surface_per_year_m2(BASE) == pytest.approx(1.70e12, rel=0.01)
    assert background_surface_m2(BASE) == pytest.approx(2.06e12, rel=0.01)
    assert surface_ratio(BASE) == pytest.approx(1.65, rel=0.01)
    assert breakeven_diameter_nm(BASE) == pytest.approx(82.0, abs=1.0)


def test_published_scenarios_scale_by_tonnage():
    r = scenario_ratios(BASE)
    ai1 = r["AI1 at the assumed yield"]
    ferreira = r["360 t per year (re-entry ozone study) [R39]"]
    maloney = r["10,000 t per year (NOAA/CIRES model) [R50]"]
    assert ai1 / ferreira == pytest.approx(alumina_per_year_t(BASE) / 360.0, rel=1e-9)
    assert ai1 / maloney == pytest.approx(alumina_per_year_t(BASE) / 10000.0, rel=1e-9)


def test_ratio_table_is_monotonic():
    t = ratio_table(BASE)
    assert t[(5.0, 2.0)] > t[(50.0, 2.0)] > t[(200.0, 2.0)]
    assert t[(50.0, 10.0)] > t[(50.0, 2.0)] > t[(50.0, 1.0)]


def test_layer_top_must_be_above_bottom():
    with pytest.raises(ValueError):
        BASE.with_overrides(aerosol_layer_top_km=10.0)


def test_accumulated_is_added_times_residence():
    assert accumulated_surface_m2(BASE) == pytest.approx(
        added_surface_per_year_m2(BASE) * BASE.alumina_residence_years)


def test_command_line_prints_report(capsys):
    main([])
    out = capsys.readouterr().out
    assert "RE-ENTRY AEROSOL SCALE CHECK" in out and "Ratio to natural" in out


def test_figure_is_written(tmp_path):
    paths = make_figures(tmp_path)
    assert all(p.exists() and p.stat().st_size > 10_000 for p in paths)
