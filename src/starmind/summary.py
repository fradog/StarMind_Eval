# -*- coding: utf-8 -*-
"""
Headline results of all five analyses, computed from the models.

docs/summary.md is written by hand, but every headline number in it comes from
this file. tests/test_summary.py checks that each number printed here appears
in the document, so the summary cannot drift out of step with the models
without a test failing.

Run it with:
    python -m starmind.summary
"""

from collections import namedtuple

from starmind.assumptions import Assumptions

Headline = namedtuple("Headline", "analysis key label text")


def headline_numbers(a=None):
    """Return a list of Headline(analysis, key, label, text).

    'text' is the exact string that docs/summary.md must contain.
    """
    from starmind import astronomy, debris, power, sensitivity, terrestrial as t

    a = a or Assumptions()
    out = []

    def add(analysis, key, label, text):
        out.append(Headline(analysis, key, label, text))

    # --- Thermal ----------------------------------------------------------
    average = a.with_overrides(power_w=a.avg_load_w)
    add("Thermal", "avg_margin", "Margin at the average load",
        f"{sensitivity.junction_margin_k(average):+.1f} K")
    add("Thermal", "peak_margin", "Margin if the peak were sustained",
        f"{sensitivity.junction_margin_k(a):+.1f} K")
    need = sensitivity.what_must_change(a)
    add("Thermal", "peak_area", "Radiator area a sustained peak needs",
        f"{need['min_area_m2']:.0f} m²")
    add("Thermal", "peak_minutes", "How long the peak can last",
        f"about {sensitivity.peak_duration_limit_min(a):.0f} minutes")

    realistic = sensitivity.junction_margin_k(a, betas=(60.0, 85.0, 90.0))
    add("Thermal", "dawn_dusk_margin", "Margin at the peak using only beta angles the dawn-dusk orbit reaches",
        f"{realistic:+.1f} K")

    # --- Power ------------------------------------------------------------
    p = power.analyze(a)
    add("Power", "inclination", "Sun-synchronous inclination at the default altitude",
        f"{p.inclination_deg:.1f}°")
    add("Power", "period", "Orbital period", f"{p.period_min:.1f} minutes")
    add("Power", "beta_range", "Beta angle range over the year",
        f"{p.beta_min_deg:.0f}° to {p.beta_max_deg:.0f}°")
    add("Power", "days_85", "Days a year with beta at or above 85 degrees",
        f"{power.days_at_or_above_beta(a.altitude_km, a.ltan_hours, 85.0)} days")
    add("Power", "days_89", "Days a year with beta at or above 89 degrees",
        f"{power.days_at_or_above_beta(a.altitude_km, a.ltan_hours, 89.0)} days")
    free = power.days_at_or_above_beta(a.altitude_km, a.ltan_hours, power.eclipse_free_beta_deg(a.altitude_km))
    add("Power", "free_days", "Eclipse-free days per year", f"{free} days")
    add("Power", "eclipse_days", "Eclipse days per year", f"{p.eclipse_days_per_year} days")
    add("Power", "eclipse_max", "Longest eclipse", f"{p.eclipse_max_min:.1f} minutes")
    add("Power", "array_margin", "Array margin on the worst eclipse day after 5 years",
        f"{p.array_margin_eol:.2f}x")
    add("Power", "battery", "Installed battery capacity", f"{p.battery_nameplate_wh / 1e3:.0f} kWh")
    add("Power", "mass_fraction", "Array plus battery share of the mass budget",
        f"{p.array_plus_battery_kg / p.allowed_mass_avg_kg:.0%}")

    from starmind import capacity
    fleet = capacity.fleet_summary(a)
    add("Power", "capacity_factor", "Solar capacity factor of the whole constellation (start of life, equal shares)",
        f"{fleet['capacity_factor']:.3f}")
    add("Power", "capacity_factor_life", "Same, averaged over the design life",
        f"{fleet['capacity_factor_life_average']:.3f}")
    add("Power", "fleet_twh", "Solar energy generated per year", f"{fleet['total_energy_twh']:,.0f} TWh")
    add("Power", "sso_supply", "Sun-synchronous shells: average array output versus load (start of life)",
        f"{fleet['sso_supply_vs_load']:.2f} times")
    add("Power", "inclined_supply", "Inclined shells: average array output versus load (start of life)",
        f"{fleet['inclined_supply_vs_load']:.2f} times")
    add("Power", "inclined_rated", "Rated array power an inclined-shell satellite needs to cover the load at end of life",
        f"{fleet['inclined_rated_needed_w'] / 1e3:.0f} kW")

    # --- Debris -----------------------------------------------------------
    inventories = [debris.derelict_inventory(a, s) for s in debris.SHELLS]
    add("Debris", "dead_mass", "Dead-satellite mass after the license term",
        f"{sum(i['mass_tonnes'] for i in inventories):,.0f} tonnes")
    add("Debris", "dead_count", "Dead satellites after the license term",
        f"{sum(i['count'] for i in inventories):,.0f}")
    risks = [debris.shell_collision_risk(a, s) for s in debris.SHELLS]
    dead_dead = sum(r["derelict_vs_derelict_per_year"] for r in risks)
    add("Debris", "dead_dead", "Dead-dead collisions per year", f"{dead_dead:.0f} a year")
    needed = debris.max_failure_rate_for_target(a, debris.SHELLS[-1], 1.0)
    add("Debris", "failure_gap", "Failure-rate improvement for one dead-dead collision a year",
        f"{a.failure_rate_per_year / needed:.0f} times better")

    # --- Astronomy --------------------------------------------------------
    add("Astronomy", "zenith_mag", "Brightness of one satellite overhead",
        f"{astronomy.zenith_magnitude(a):.1f}")
    factor = astronomy.dimming_factor(
        a.per_area_magnitude, astronomy.per_area_magnitude_needed(a, 7.0))
    add("Astronomy", "dimming", "Darkening needed to reach magnitude 7", f"{factor:.0f} times")
    sunlit = astronomy.sky_counts(a, 18)["total_sunlit"]
    add("Astronomy", "sunlit", "Sunlit satellites above 20 degrees at 18 degrees depression",
        f"{round(sunlit, -2):,.0f}")
    add("Astronomy", "streaks", "Streaks per 15 s exposure at 18 degrees",
        f"{astronomy.streaks_per_exposure(a, 18)['expected']:.0f}")

    # --- Terrestrial ------------------------------------------------------
    add("Terrestrial", "twh_ratio", "Compute versus the IEA 2030 world data-center projection",
        f"{t.energy_scale(a)['times_iea_2030']:.1f} times")
    launches = t.launch_summary(a, "replacement")
    add("Terrestrial", "launches", "Launches per year to keep the constellation up",
        f"{launches['launches_per_year']:,.0f}")
    add("Terrestrial", "launch_co2", "Launch CO2 per year", f"{launches['co2_mt_per_year']:.1f} Mt")
    add("Terrestrial", "alumina", "Aluminum oxide from re-entry per year",
        f"{round(t.reentry_summary(a)['alumina_t_per_year'], -3):,.0f} tonnes")
    from starmind import reentry
    add("Terrestrial", "surface_ratio", "Re-entry particle surface versus natural aerosol (50 nm, 2 years)",
        f"{reentry.surface_ratio(a):.2f} times")
    add("Terrestrial", "surface_breakeven", "Particle diameter at which the two are equal",
        f"{reentry.breakeven_diameter_nm(a):.0f} nm")
    add("Terrestrial", "carbon_ratio", "Ground carbon versus space (launch only)",
        f"{t.ground_co2_per_kw_year(a) / t.space_co2_per_kw_year(a):.0f} times")
    add("Terrestrial", "breakeven_grid", "Grid intensity where ground matches space",
        f"{t.breakeven_grid_intensity(a) * 1000:.1f} g")
    add("Terrestrial", "cost_ratio", "Space cost versus ground",
        f"{t.space_cost_per_kw_year(a) / t.ground_cost_per_kw_year(a):.1f} times")
    add("Terrestrial", "breakeven_life", "Satellite life where costs match",
        f"{t.breakeven_design_life_years(a):.0f} years")
    return out


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description="StarMind headline numbers")
    parser.add_argument("--config", help="JSON file of assumption overrides")
    parser.add_argument("--set", action="append", metavar="NAME=VALUE",
                        help="override one assumption; can be repeated")
    args = parser.parse_args(argv)

    from starmind.thermal import build_assumptions
    try:
        a = build_assumptions(args.config, args.set)
    except (KeyError, ValueError, FileNotFoundError) as err:
        raise SystemExit(f"Problem with assumptions: {err}")

    rows = headline_numbers(a)
    width = max(len(r.label) for r in rows)
    current = None
    for r in rows:
        if r.analysis != current:
            current = r.analysis
            print(f"\n{current.upper()}")
        print(f"  {r.label:<{width}}  {r.text}")


if __name__ == "__main__":
    main()
