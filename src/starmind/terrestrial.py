# -*- coding: utf-8 -*-
"""
Terrestrial footprint and the space-versus-ground comparison.

The questions
-------------
1. LAUNCH. How many launches does a million-satellite constellation need, and
   how much carbon dioxide do they emit?
2. RE-ENTRY. How much aluminum oxide do the burning-up satellites put into the
   upper atmosphere, compared with natural levels and with other studies?
3. CARBON, SPACE VERSUS GROUND. Per kilowatt of compute, how do the launch
   emissions of the space option compare with the electricity emissions of a
   ground data center? At what grid carbon intensity would they match?
4. COST, SPACE VERSUS GROUND. Per kilowatt of compute per year, what does each
   option cost? What launch price would make space competitive?

How it works (first pass)
-------------------------
Everything is expressed per kilowatt (kW) of average compute delivered, so the
two options are on the same footing. The computers themselves are assumed to
cost and weigh the same either way and refresh on the same cycle, so they drop
out; what differs is the satellite and its launch against the building, power
and electricity on the ground.

Everything adjustable lives in assumptions.py. Run it with:
    python -m starmind.terrestrial             # print the report
    python -m starmind.terrestrial --plot      # also save figures to figures/
"""

import argparse
import math
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions

HOURS_PER_YEAR = 8760.0

# Reference figures from the literature
IEA_DATACENTER_TWH_2024 = 415.0           # [R40]
IEA_DATACENTER_TWH_2030 = 945.0           # [R40]
FERREIRA_PLANNED_ALUMINA_T_PER_YEAR = 360.0   # all planned constellations [R39]
FERREIRA_PERCENT_OVER_NATURAL = 646.0         # [R39]
NATURAL_ALUMINA_T_PER_YEAR = FERREIRA_PLANNED_ALUMINA_T_PER_YEAR / (1.0 + FERREIRA_PERCENT_OVER_NATURAL / 100.0)


# ---------------------------------------------------------------------------
# Satellite mass per unit of compute
# ---------------------------------------------------------------------------
def kg_per_kw(a):
    """Whole-satellite mass per kW of average compute."""
    return a.satellite_mass_kg / (a.avg_load_w / 1e3)


# ---------------------------------------------------------------------------
# 1. Launch cadence and emissions
# ---------------------------------------------------------------------------
def satellites_per_year(a, phase):
    """Satellites launched per year: 'deployment' builds the constellation over
    deployment_years; 'replacement' keeps it at full size as satellites reach
    the end of their design life."""
    if phase == "deployment":
        return a.constellation_size / a.deployment_years
    if phase == "replacement":
        return a.constellation_size / a.design_life_years
    raise ValueError("phase must be 'deployment' or 'replacement'")


def launch_summary(a, phase):
    """Launches, mass to orbit and CO2 per year for one phase."""
    sats = satellites_per_year(a, phase)
    launches = sats / a.satellites_per_launch
    co2_mt = launches * a.launch_co2_t_per_launch * a.launch_climate_multiplier / 1e6
    return {
        "satellites_per_year": sats,
        "launches_per_year": launches,
        "launches_per_day": launches / 365.25,
        "mass_to_orbit_t_per_year": sats * a.satellite_mass_kg / 1e3,
        "co2_mt_per_year": co2_mt,
    }


def launch_co2_per_kg_payload(a):
    """Kilograms of CO2 emitted per kilogram of satellite launched."""
    payload_kg = a.satellites_per_launch * a.satellite_mass_kg
    return a.launch_co2_t_per_launch * 1e3 * a.launch_climate_multiplier / payload_kg


# ---------------------------------------------------------------------------
# 2. Re-entry
# ---------------------------------------------------------------------------
def reentry_summary(a):
    """Aluminum oxide from burning up satellites at the replacement rate."""
    alumina_per_satellite_kg = a.satellite_mass_kg * a.aluminum_mass_fraction * a.alumina_yield_per_kg_aluminum
    reentries = satellites_per_year(a, "replacement")
    alumina_t = reentries * alumina_per_satellite_kg / 1e3
    return {
        "reentries_per_year": reentries,
        "mass_reentering_t_per_year": reentries * a.satellite_mass_kg / 1e3,
        "alumina_kg_per_satellite": alumina_per_satellite_kg,
        "alumina_t_per_year": alumina_t,
        "times_all_planned_constellations": alumina_t / FERREIRA_PLANNED_ALUMINA_T_PER_YEAR,
        "times_natural_level": alumina_t / NATURAL_ALUMINA_T_PER_YEAR,
    }


# ---------------------------------------------------------------------------
# Scale of the compute
# ---------------------------------------------------------------------------
def energy_scale(a):
    """Size of the constellation's compute in energy terms."""
    gw = a.constellation_size * a.avg_load_w / 1e9
    twh = gw * HOURS_PER_YEAR / 1e3
    return {
        "average_compute_gw": gw,
        "twh_per_year": twh,
        "times_iea_2024": twh / IEA_DATACENTER_TWH_2024,
        "times_iea_2030": twh / IEA_DATACENTER_TWH_2030,
    }


# ---------------------------------------------------------------------------
# 3. Carbon: space versus ground (per kW of compute per year)
# ---------------------------------------------------------------------------
def space_co2_per_kw_year(a):
    """Launch emissions per kW of compute per year of satellite life (kg CO2)."""
    return launch_co2_per_kg_payload(a) * kg_per_kw(a) / a.design_life_years


def ground_co2_per_kw_year(a, intensity=None):
    """Electricity emissions of a ground data center per kW of compute per year (kg CO2)."""
    intensity = a.grid_carbon_kg_per_kwh if intensity is None else intensity
    return a.ground_pue * HOURS_PER_YEAR * intensity


def breakeven_grid_intensity(a):
    """Grid carbon intensity (kg CO2/kWh) at which the ground data center's
    electricity emissions equal the space option's launch emissions."""
    return space_co2_per_kw_year(a) / (a.ground_pue * HOURS_PER_YEAR)


def embodied_carbon_headroom_kg_per_kg(a):
    """How much embodied carbon (kg CO2 per kg of satellite, manufacturing
    included) the satellite could carry before space loses its carbon advantage
    over the assumed ground grid. Negative means space already loses."""
    spare_per_kw_year = ground_co2_per_kw_year(a) - space_co2_per_kw_year(a)
    return spare_per_kw_year * a.design_life_years / kg_per_kw(a)


# ---------------------------------------------------------------------------
# 4. Cost: space versus ground (dollars per kW of compute per year)
# ---------------------------------------------------------------------------
def space_cost_per_kw_year(a, launch_cost_per_kg=None, build_cost_per_kw=None):
    """Annualized cost of the satellite and its launch."""
    launch = a.launch_cost_per_kg if launch_cost_per_kg is None else launch_cost_per_kg
    build = a.spacecraft_build_cost_per_kw if build_cost_per_kw is None else build_cost_per_kw
    return (build + launch * kg_per_kw(a)) / a.design_life_years


def ground_cost_per_kw_year(a, electricity_price=None):
    """Annualized cost of the ground building and power, plus electricity."""
    price = a.electricity_price_per_kwh if electricity_price is None else electricity_price
    return a.ground_capex_per_kw / a.ground_life_years + a.ground_pue * HOURS_PER_YEAR * price


def breakeven_launch_cost_per_kg(a):
    """Launch price ($/kg) at which space and ground cost the same per kW-year.
    Negative means space loses even with free launch."""
    target = ground_cost_per_kw_year(a) * a.design_life_years
    return (target - a.spacecraft_build_cost_per_kw) / kg_per_kw(a)


def breakeven_electricity_price(a):
    """Electricity price ($/kWh) at which a ground data center costs as much as
    the space option."""
    return (space_cost_per_kw_year(a) - a.ground_capex_per_kw / a.ground_life_years) / (a.ground_pue * HOURS_PER_YEAR)


def breakeven_design_life_years(a):
    """Satellite design life (years) at which space and ground cost the same per
    kW-year, all else as assumed."""
    total = a.spacecraft_build_cost_per_kw + a.launch_cost_per_kg * kg_per_kw(a)
    return total / ground_cost_per_kw_year(a)


def turyshev_breakeven_per_kg(a):
    """The simple break-even in the JPL study [R43]: ground capital cost per kW
    divided by the satellite's mass per kW, the most that launch plus build
    can cost per kg to match the ground's capital cost."""
    return a.ground_capex_per_kw / kg_per_kw(a)


def space_cost_per_kg_of_satellite(a):
    """Launch plus build cost per kg of satellite, to compare with the break-even."""
    return a.launch_cost_per_kg + a.spacecraft_build_cost_per_kw / kg_per_kw(a)


def fleet_cost_billion_per_year(a):
    """Annual replacement bill in billions of dollars: space versus ground."""
    kw = a.constellation_size * a.avg_load_w / 1e3
    return {
        "space": space_cost_per_kw_year(a) * kw / 1e9,
        "ground": ground_cost_per_kw_year(a) * kw / 1e9,
        "space_launch_only": a.launch_cost_per_kg * kg_per_kw(a) / a.design_life_years * kw / 1e9,
    }


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def print_report(a=None):
    a = a or Assumptions()
    print(f"Terrestrial footprint and space-versus-ground comparison: {a.constellation_size:,.0f} "
          f"satellites of {a.satellite_mass_kg:.0f} kg, {a.avg_load_w / 1e3:.0f} kW average compute each "
          f"({kg_per_kw(a):.1f} kg per kW)\n")

    e = energy_scale(a)
    print("SCALE OF THE COMPUTE")
    print(f"  Average compute {e['average_compute_gw']:.0f} GW = {e['twh_per_year']:,.0f} TWh a year "
          f"= {e['times_iea_2024']:.1f}x all data centers in 2024 and {e['times_iea_2030']:.1f}x the IEA's "
          f"2030 projection\n")

    print("LAUNCHES AND LAUNCH CO2 (Starship, " f"{a.satellites_per_launch:.0f} satellites per launch, "
          f"{a.launch_co2_t_per_launch:,.0f} t CO2 each)")
    print(f"  {'':<26}{'Satellites/yr':>15}{'Launches/yr':>13}{'Per day':>9}{'Tonnes to orbit/yr':>20}{'Mt CO2/yr':>11}")
    for label, phase in (("Building it (deployment)", "deployment"), ("Keeping it up (replacement)", "replacement")):
        s = launch_summary(a, phase)
        print(f"  {label:<26}{s['satellites_per_year']:>15,.0f}{s['launches_per_year']:>13,.0f}"
              f"{s['launches_per_day']:>9.1f}{s['mass_to_orbit_t_per_year']:>20,.0f}{s['co2_mt_per_year']:>11.1f}")
    print(f"  Launch CO2 per kg of satellite: {launch_co2_per_kg_payload(a):.0f} kg (CO2 only unless the "
          f"climate multiplier is raised)\n")

    r = reentry_summary(a)
    print("RE-ENTRY (satellites burn up at end of life)")
    print(f"  {r['reentries_per_year']:,.0f} satellites and {r['mass_reentering_t_per_year']:,.0f} tonnes "
          f"re-enter each year")
    print(f"  Aluminum oxide: {r['alumina_kg_per_satellite']:.0f} kg per satellite, "
          f"{r['alumina_t_per_year']:,.0f} tonnes a year")
    print(f"  That is {r['times_all_planned_constellations']:.0f}x the 360 t a year projected for ALL other "
          f"planned constellations, and {r['times_natural_level']:,.0f}x the natural level [Ferreira 2024]\n")

    space_c, ground_c = space_co2_per_kw_year(a), ground_co2_per_kw_year(a)
    print("CARBON PER kW OF COMPUTE PER YEAR")
    print(f"  Space (launch only): {space_c:.0f} kg CO2")
    print(f"  Ground at {a.grid_carbon_kg_per_kwh:.2f} kg CO2/kWh and PUE {a.ground_pue:.2f}: {ground_c:,.0f} kg CO2 "
          f"({ground_c / space_c:.0f}x space)")
    print(f"  Ground matches space when the grid is cleaner than {breakeven_grid_intensity(a) * 1000:.1f} g CO2/kWh")
    print(f"  Space keeps its advantage unless the satellite's manufacturing carries more than "
          f"{embodied_carbon_headroom_kg_per_kg(a):,.0f} kg CO2 per kg of satellite")
    sat = launch_summary(a, "replacement")["co2_mt_per_year"]
    print(f"  Whole fleet: launch {sat:.0f} Mt CO2/yr versus ground "
          f"{ground_c * a.constellation_size * a.avg_load_w / 1e3 / 1e9:,.0f} Mt CO2/yr at this grid intensity\n")

    sc, gc = space_cost_per_kw_year(a), ground_cost_per_kw_year(a)
    print("COST PER kW OF COMPUTE PER YEAR (computers excluded: assumed the same either way)")
    print(f"  Space:  ({a.spacecraft_build_cost_per_kw:,.0f} build + {a.launch_cost_per_kg:,.0f} $/kg x "
          f"{kg_per_kw(a):.1f} kg/kW launch) / {a.design_life_years:.0f} years = ${sc:,.0f}")
    print(f"  Ground: {a.ground_capex_per_kw:,.0f} / {a.ground_life_years:.0f} years + electricity "
          f"({a.ground_pue:.2f} x 8,760 h x ${a.electricity_price_per_kwh:.2f}) = ${gc:,.0f}")
    print(f"  Space costs {sc / gc:.1f}x the ground option")
    be = breakeven_launch_cost_per_kg(a)
    if be < 0:
        print(f"  Break-even launch price: NONE. Even free launch leaves space ${-be * kg_per_kw(a) / a.design_life_years:,.0f} per kW-year "
              f"dearer, because the satellite build alone costs more per year than the ground option")
    else:
        print(f"  Break-even launch price: ${be:,.0f} per kg (assumed: ${a.launch_cost_per_kg:,.0f})")
    print(f"  Break-even satellite life: {breakeven_design_life_years(a):.1f} years (assumed: {a.design_life_years:.0f})")
    print(f"  Break-even electricity price: ${breakeven_electricity_price(a):.2f}/kWh (assumed: ${a.electricity_price_per_kwh:.2f})")
    print(f"  Simple JPL-style break-even (capital vs capital): launch plus build must be under "
          f"${turyshev_breakeven_per_kg(a):,.0f}/kg; this case is ${space_cost_per_kg_of_satellite(a):,.0f}/kg")
    f = fleet_cost_billion_per_year(a)
    print(f"  Whole fleet per year: space ${f['space']:,.0f} billion (of which launch ${f['space_launch_only']:,.0f} billion) "
          f"versus ground ${f['ground']:,.0f} billion\n")

    print("LAUNCH PRICE SENSITIVITY (space cost per kW-year; ground = $%s)" % f"{gc:,.0f}")
    print(f"  {'Launch $/kg':>12}{'Space $/kW-yr':>16}{'vs ground':>12}")
    for price in (3000, 1500, 650, 300, 200, 100, 0):
        c = space_cost_per_kw_year(a, launch_cost_per_kg=price)
        print(f"  {price:>12,}{c:>16,.0f}{c / gc:>11.1f}x")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures(outdir="figures", a=None):
    """Save the two comparison figures. Returns their paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []

    # Figure 1: carbon per kW-year
    space_c = space_co2_per_kw_year(a)
    allowance = 5.0
    space_allow = space_c / a.launch_climate_multiplier * allowance
    cases = [("Space,\nlaunch CO₂ only", space_c, "#2c3e50", None),
             (f"Space, with a\n{allowance:.0f}x allowance for\nsoot and vapor", space_allow, "#2c3e50", "//")]
    for label, intensity in (("Ground,\nworld data-\ncenter average", a.grid_carbon_kg_per_kwh),
                             ("Ground,\ngrid 0.20", 0.20), ("Ground,\ngrid 0.10", 0.10),
                             ("Ground,\ngrid 0.05", 0.05), ("Ground,\ngrid 0.01", 0.01)):
        cases.append((f"{label}\n({intensity:.2f})" if "average" in label else label,
                      ground_co2_per_kw_year(a, intensity), "#c0392b", None))
    fig, ax = plt.subplots(figsize=(10.0, 5.8))
    xs = np.arange(len(cases))
    for x, c in zip(xs, cases):
        ax.bar(x, c[1], color=c[2], hatch=c[3], edgecolor="white" if c[3] else None)
        ax.text(x, c[1] * 1.12, f"{c[1]:,.0f}", ha="center", fontsize=10, fontweight="bold")
    ax.set_yscale("log")
    ax.set_ylim(10, 2e4)
    ax.set_xticks(xs)
    ax.set_xticklabels([c[0] for c in cases], fontsize=8.5)
    ax.set_ylabel("kg CO₂ per kW of compute per year (log scale)", fontsize=10.5, fontweight="bold")
    ax.set_title("Carbon per unit of compute: space launch versus ground electricity\n"
                 "(ground grid values are kg CO₂ per kWh)", fontsize=11, fontweight="bold")
    ax.text(0.99, 0.97, "Space bars EXCLUDE manufacturing and re-entry effects.\n"
            f"Break-even grid: {breakeven_grid_intensity(a) * 1000:.1f} g/kWh (CO₂ only), "
            f"{breakeven_grid_intensity(a) * allowance / a.launch_climate_multiplier * 1000:.0f} g/kWh (with allowance)",
            transform=ax.transAxes, ha="right", va="top", fontsize=8.8, style="italic",
            bbox=dict(boxstyle="round", facecolor="white", edgecolor="#bbbbbb"))
    ax.grid(True, axis="y", which="both", linestyle="--", alpha=0.3)
    fig.tight_layout()
    path = outdir / "terrestrial_carbon.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    # Figure 2: cost per kW-year versus launch price
    prices = np.linspace(0, 3500, 141)
    fig, ax = plt.subplots(figsize=(9.0, 5.4))
    for build, color, label in ((a.spacecraft_build_cost_per_kw, "#c0392b", f"Space, build ${a.spacecraft_build_cost_per_kw:,.0f}/kW"),
                                (a.spacecraft_build_cost_per_kw / 2, "#e67e22", f"Space, build ${a.spacecraft_build_cost_per_kw / 2:,.0f}/kW (half)"),
                                (0.0, "#8e44ad", "Space, free satellite (launch only)")):
        ax.plot(prices, [space_cost_per_kw_year(a, p, build) for p in prices], color=color, linewidth=2.3, label=label)
    for price_label, price in (("Ground at $%.2f/kWh" % a.electricity_price_per_kwh, a.electricity_price_per_kwh),
                               ("Ground at $0.15/kWh", 0.15)):
        ax.axhline(ground_cost_per_kw_year(a, price), color="#16a085", linestyle="--" if price == a.electricity_price_per_kwh else ":",
                   linewidth=2, label=price_label)
    for x, text in ((2700, "Falcon 9\ntoday"), (a.launch_cost_per_kg, "2027 Starship\nmodel"), (200, "Google's\n$200/kg")):
        ax.axvline(x, color="#7f8c8d", linestyle=":", linewidth=1.2)
        ax.text(x + 25, ax.get_ylim()[1] * 0.97, text, fontsize=8, va="top")
    ax.set_xlim(0, 3500)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("Launch price ($ per kg to orbit)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Cost per kW of compute per year ($, computers excluded)", fontsize=10.5, fontweight="bold")
    ax.set_title(f"Space versus ground cost ({kg_per_kw(a):.1f} kg per kW, {a.design_life_years:.0f}-year satellites)",
                 fontsize=11.5, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), fontsize=8.5, ncol=2)
    fig.tight_layout()
    path = outdir / "terrestrial_cost.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)
    return paths


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind terrestrial footprint and cost comparison")
    parser.add_argument("--config", help="JSON file of assumption overrides")
    parser.add_argument("--set", action="append", metavar="NAME=VALUE",
                        help="override one assumption; can be repeated")
    parser.add_argument("--plot", action="store_true", help="also save figures")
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
