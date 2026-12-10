# -*- coding: utf-8 -*-
"""
Re-entry aerosol: a scale check on how much particle surface the satellites add.

The question
------------
When satellites burn up they make aluminum oxide (alumina) nanoparticles. One
way these could harm the ozone layer is by adding solid surface on which
chlorine is converted to its ozone-destroying forms. That depends on how much
particle SURFACE AREA is added, not on how many tonnes. This module turns the
tonnes of alumina from terrestrial.py into surface area and compares it with
the surface area of the natural stratospheric aerosol.

What this is, and is not
------------------------
It is an order-of-magnitude scale check with deliberately simple physics:

* Every particle is a sphere of one diameter, so surface per kg = 6 / (rho d).
* Particles accumulate in a layer at a steady state: area added per year times
  the residence time. Clumping, sinking and coating by sulfate are NOT
  modeled; they would reduce the area.
* The natural aerosol area is a single typical value spread through the same
  volume of air.
* It says nothing about the chemistry itself (how efficient alumina surfaces
  are), the sign of the warming effect, or what happens on bare versus
  sulfate-coated particles. docs/analysis_reentry.md discusses those.

Everything adjustable lives in assumptions.py (group "Re-entry and
atmosphere"). Run it with:
    python -m starmind.reentry             # print the report
    python -m starmind.reentry --plot      # also save a figure to figures/
"""

import argparse
import math
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind import terrestrial

R_EARTH_KM = 6371.0
AL_MOLAR_MASS = 26.982          # g/mol
AL2O3_MOLAR_MASS = 101.961      # g/mol

# Maximum alumina per kg of aluminum if all of it became Al2O3: 2 Al -> Al2O3
STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM = AL2O3_MOLAR_MASS / (2.0 * AL_MOLAR_MASS)

# Other published scenarios, for comparison (tonnes of alumina per year)
MALONEY_SCENARIO_T_PER_YEAR = 10_000.0      # [R50] 10 Gg per year
FERREIRA_SCENARIO_T_PER_YEAR = terrestrial.FERREIRA_PLANNED_ALUMINA_T_PER_YEAR   # [R39]


# ---------------------------------------------------------------------------
# 1. How much alumina
# ---------------------------------------------------------------------------
def alumina_per_year_t(a):
    """Alumina per year at the assumed yield (tonnes)."""
    return terrestrial.reentry_summary(a)["alumina_t_per_year"]


def alumina_per_year_upper_bound_t(a):
    """Alumina per year if every kg of aluminum became Al2O3 (tonnes).

    The re-entry study's yield (0.4 kg per kg) is about a fifth of this. The
    summaries I could read do not say why, so the larger figure is an upper
    bound, not an estimate.
    """
    aluminum_t = (terrestrial.satellites_per_year(a, "replacement")
                  * a.satellite_mass_kg * a.aluminum_mass_fraction / 1e3)
    return aluminum_t * STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM


def implied_conversion_fraction(a):
    """Share of the aluminum's possible oxide mass that the yield assumes."""
    return a.alumina_yield_per_kg_aluminum / STOICHIOMETRIC_ALUMINA_PER_KG_ALUMINUM


# ---------------------------------------------------------------------------
# 2. Surface area of the added particles
# ---------------------------------------------------------------------------
def surface_area_per_kg_m2(a, diameter_nm=None):
    """Surface area of spherical particles per kg: 6 / (density x diameter)."""
    d_m = (diameter_nm if diameter_nm is not None else a.alumina_particle_diameter_nm) * 1e-9
    return 6.0 / (a.alumina_density_kg_m3 * d_m)


def added_surface_per_year_m2(a, tonnes_per_year=None, diameter_nm=None):
    """Particle surface area delivered to the aerosol layer each year (m^2)."""
    tonnes = alumina_per_year_t(a) if tonnes_per_year is None else tonnes_per_year
    return tonnes * 1e3 * a.alumina_fraction_reaching_layer * surface_area_per_kg_m2(a, diameter_nm)


# ---------------------------------------------------------------------------
# 3. Natural aerosol surface in the same region
# ---------------------------------------------------------------------------
def zone_area_fraction(latitude_deg):
    """Fraction of Earth's surface poleward of +/- latitude (both hemispheres)."""
    return 1.0 - math.sin(math.radians(latitude_deg))


def zone_volume_m3(a):
    """Volume of the aerosol layer poleward of the zone latitude (m^3)."""
    r_bottom = R_EARTH_KM + a.aerosol_layer_bottom_km
    r_top = R_EARTH_KM + a.aerosol_layer_top_km
    shell_km3 = 4.0 * math.pi / 3.0 * (r_top ** 3 - r_bottom ** 3)
    return shell_km3 * 1e9 * zone_area_fraction(a.aerosol_zone_min_latitude_deg)


def background_surface_m2(a):
    """Surface area of the natural aerosol in that region (m^2).

    1 µm^2 per cm^3 equals 1e-6 m^2 per m^3.
    """
    return a.background_aerosol_sad_um2_cm3 * 1e-6 * zone_volume_m3(a)


# ---------------------------------------------------------------------------
# 4. The comparison
# ---------------------------------------------------------------------------
def accumulated_surface_m2(a, tonnes_per_year=None, diameter_nm=None, residence_years=None):
    """Steady-state surface area in the layer: added per year x residence time."""
    years = a.alumina_residence_years if residence_years is None else residence_years
    return added_surface_per_year_m2(a, tonnes_per_year, diameter_nm) * years


def surface_ratio(a, tonnes_per_year=None, diameter_nm=None, residence_years=None):
    """Re-entry particle surface as a multiple of the natural aerosol surface
    in the same region. A ratio of 1.0 means the re-entry particles carry as
    much surface as the natural aerosol, so the total surface doubles."""
    return accumulated_surface_m2(a, tonnes_per_year, diameter_nm, residence_years) / background_surface_m2(a)


def breakeven_diameter_nm(a, target_ratio=1.0, tonnes_per_year=None, residence_years=None):
    """Particle diameter at which the added surface equals target_ratio times
    the natural surface. Smaller particles give more surface, so anything below
    this diameter exceeds the target."""
    at_one_nm = accumulated_surface_m2(a, tonnes_per_year, 1.0, residence_years)
    return at_one_nm / (target_ratio * background_surface_m2(a))


def ratio_table(a, diameters_nm=(5.0, 10.0, 20.0, 50.0, 100.0, 200.0), residence_years=(1.0, 2.0, 10.0)):
    """{(diameter, residence): ratio} for the base case."""
    return {(d, y): surface_ratio(a, diameter_nm=d, residence_years=y)
            for d in diameters_nm for y in residence_years}


def scenario_ratios(a):
    """Ratios for AI1 and two published scenarios, with the same assumptions."""
    return {
        "AI1 at the assumed yield": surface_ratio(a),
        "AI1 if all aluminum became oxide": surface_ratio(a, tonnes_per_year=alumina_per_year_upper_bound_t(a)),
        "10,000 t per year (NOAA/CIRES model) [R50]": surface_ratio(a, tonnes_per_year=MALONEY_SCENARIO_T_PER_YEAR),
        "360 t per year (re-entry ozone study) [R39]": surface_ratio(a, tonnes_per_year=FERREIRA_SCENARIO_T_PER_YEAR),
    }


# ---------------------------------------------------------------------------
# Report and figure
# ---------------------------------------------------------------------------
def print_report(a=None):
    a = a or Assumptions()
    rs = terrestrial.reentry_summary(a)
    print("RE-ENTRY AEROSOL SCALE CHECK")
    print(f"  Satellites re-entering per year      {rs['reentries_per_year']:>12,.0f}")
    print(f"  Alumina per year (yield {a.alumina_yield_per_kg_aluminum:.2f})        {rs['alumina_t_per_year']:>12,.0f} t")
    print(f"  Alumina if all aluminum converted    {alumina_per_year_upper_bound_t(a):>12,.0f} t "
          f"(the assumed yield is {implied_conversion_fraction(a):.0%} of this)")
    print()
    print(f"  Particle diameter {a.alumina_particle_diameter_nm:.0f} nm, density {a.alumina_density_kg_m3:,.0f} kg/m3: "
          f"{surface_area_per_kg_m2(a) / 1e3:,.0f} m2 per gram")
    print(f"  Surface added per year               {added_surface_per_year_m2(a):>12.2e} m2")
    print(f"  Layer {a.aerosol_layer_bottom_km:.0f}-{a.aerosol_layer_top_km:.0f} km poleward of "
          f"{a.aerosol_zone_min_latitude_deg:.0f} deg: {zone_volume_m3(a):.2e} m3 "
          f"({zone_area_fraction(a.aerosol_zone_min_latitude_deg):.0%} of the globe)")
    print(f"  Natural aerosol surface there        {background_surface_m2(a):>12.2e} m2 "
          f"({a.background_aerosol_sad_um2_cm3:g} um2/cm3)")
    print(f"  Re-entry surface after {a.alumina_residence_years:g} years     {accumulated_surface_m2(a):>12.2e} m2")
    print(f"  Ratio to natural                     {surface_ratio(a):>12.2f}x")
    print(f"  Diameter at which the ratio is 1     {breakeven_diameter_nm(a):>12.0f} nm")
    print()
    print("  Same assumptions, other scenarios (ratio to natural surface):")
    for name, ratio in scenario_ratios(a).items():
        print(f"    {name:<48}{ratio:>8.2f}x")
    print()
    print("  Ratio by particle diameter and residence time:")
    table = ratio_table(a)
    years = sorted({y for _, y in table})
    print("    diameter  " + "".join(f"{y:>9g} yr" for y in years))
    for d in sorted({d for d, _ in table}):
        print(f"    {d:>5g} nm  " + "".join(f"{table[(d, y)]:>9.2f}x" for y in years))
    print("\n  Upper bound before clumping and coating; says nothing about chemistry.")


def make_figures(outdir="figures", a=None):
    """Save one figure: added surface relative to natural, by particle size."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    diameters = np.logspace(0, 3, 120)
    fig, ax = plt.subplots(figsize=(9.0, 5.4))
    series = (
        ("AI1, all aluminum converted", alumina_per_year_upper_bound_t(a), "#c0392b", ":"),
        ("AI1 at the assumed yield", alumina_per_year_t(a), "#c0392b", "-"),
        ("10,000 t per year (NOAA/CIRES model)", MALONEY_SCENARIO_T_PER_YEAR, "#e67e22", "-"),
        ("360 t per year (re-entry ozone study)", FERREIRA_SCENARIO_T_PER_YEAR, "#2980b9", "-"),
    )
    for label, tonnes, color, style in series:
        ax.plot(diameters, [surface_ratio(a, tonnes_per_year=tonnes, diameter_nm=d) for d in diameters],
                color=color, linestyle=style, linewidth=2.3, label=label)
    ax.axhline(1.0, color="#7f8c8d", linestyle="--", linewidth=1.3)
    ax.text(1.2, 1.15, "equal to the natural aerosol surface", fontsize=8.5, color="#555555")
    ax.axvspan(1, 100, color="#bdc3c7", alpha=0.18, lw=0)
    ax.text(1.2, 3e-4, "1 to 100 nm range of the\nre-entry ozone study", fontsize=8, color="#555555")
    ax.axvline(a.alumina_particle_diameter_nm, color="#16a085", linestyle=":", linewidth=1.5,
               label=f"Assumed diameter ({a.alumina_particle_diameter_nm:.0f} nm)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1, 1000)
    ax.set_xlabel("Particle diameter (nm)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Re-entry particle surface ÷ natural aerosol surface", fontsize=10.5, fontweight="bold")
    ax.set_title(f"Added aerosol surface after {a.alumina_residence_years:g} years "
                 f"(layer {a.aerosol_layer_bottom_km:.0f}-{a.aerosol_layer_top_km:.0f} km, poleward of "
                 f"{a.aerosol_zone_min_latitude_deg:.0f}°)", fontsize=11.5, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.3)
    ax.legend(loc="upper right", fontsize=8.5)
    fig.tight_layout()
    path = outdir / "reentry_surface_area.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return [path]


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind re-entry aerosol scale check")
    parser.add_argument("--config", help="JSON file of assumption overrides")
    parser.add_argument("--set", action="append", metavar="NAME=VALUE",
                        help="override one assumption; can be repeated")
    parser.add_argument("--plot", action="store_true", help="also save a figure")
    parser.add_argument("--outdir", default="figures", help="folder for figures")
    args = parser.parse_args(argv)

    from starmind.thermal import build_assumptions
    try:
        a = build_assumptions(args.config, args.set)
    except (KeyError, ValueError, FileNotFoundError) as err:
        raise SystemExit(f"Problem with assumptions: {err}")

    print_report(a)
    if args.plot:
        for path in make_figures(args.outdir, a):
            print(f"Saved {path}")


if __name__ == "__main__":
    main()
