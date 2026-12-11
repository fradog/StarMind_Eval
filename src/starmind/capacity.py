# -*- coding: utf-8 -*-
"""
Capacity factor of the constellation's solar arrays, from the six shells' orbits.

The question
------------
A terrestrial solar farm has a capacity factor of roughly a fifth to a third,
because the Sun sets. A satellite in a sun-synchronous dawn-dusk orbit almost
never sees night. What does the whole constellation, spread over six shells
with different altitudes and inclinations, actually average over a year?

    capacity factor = energy generated in a year
                      / (rated array power x 24 x 365.25 hours)

How it is computed
------------------
For every shell and every moment of a year:
  1. find the beta angle (the Sun's angle above the orbit plane);
  2. from beta and altitude, find the fraction of the orbit spent in sunlight
     (the same shadow geometry as power.py);
  3. multiply by how squarely the arrays face the Sun;
and average over the year. Annual energy per satellite is that average times
the rated power times the hours in a year. Shells are added up, weighted by
how many satellites each holds, and divided by the fleet's total rated power.

* Sun-synchronous shells (the three at about 97-99 degrees): the orbit plane
  keeps a fixed angle to the Sun, set by the local time of the ascending node
  (ltan_hours in assumptions.py). Beta then follows the same seasonal model as
  power.py.
* Inclined shells (the three at 29-30 degrees): the orbit plane drifts around
  the Earth's axis (nodal precession, caused by the Earth's bulge) at about 5
  to 6.5 degrees a day, so beta swings between 0 and about 53 degrees every two
  months or so. The year's average is also taken over a spread of starting
  orientations, since a large constellation fills many planes.

What it leaves out (all of these would LOWER the result)
-------------------------------------------------------
Penumbra, array temperature, cell and electrical losses beyond the yearly
degradation, battery round-trip losses, and any time spent pointing away from
the Sun. Satellites are split equally across the six shells; the order does
not give a split.

Pointing
--------
"two_axis" (the default) assumes the arrays always face the Sun squarely, as
power.py does. "one_axis" assumes arrays that rotate about a single axis
perpendicular to the orbit plane, which loses a factor cos(beta): a sensible
bound for a simple design, because it shows how much pointing freedom matters.
AI1's actual array pointing is not published.

Run it with:
    python -m starmind.capacity
    python -m starmind.capacity --pointing one_axis --plot
"""

import argparse
import math
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind import debris, power
from starmind.thermal import MU_EARTH, R_EARTH_M

J2 = 1.08263e-3                     # Earth's oblateness; drives nodal precession
HOURS_PER_YEAR = 24.0 * 365.25
DAYS_PER_YEAR = 365.25
POINTING_MODES = ("two_axis", "one_axis")
SOLAR_MEAN_MOTION_DEG_PER_DAY = 360.0 / 365.2422   # the Sun's mean motion around the sky
N_START_ORIENTATIONS = 12           # starting node angles averaged for inclined shells


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def nodal_precession_deg_per_day(altitude_km, inclination_deg):
    """Rate at which the orbit plane turns about the Earth's axis (degrees a
    day, negative = westward). Circular orbit, J2 only.

    For the ISS (51.6 degrees, 400 km) this gives about -5.0 degrees a day.
    """
    a = R_EARTH_M + altitude_km * 1e3
    n = math.sqrt(MU_EARTH / a ** 3)
    rate = -1.5 * J2 * n * (R_EARTH_M / a) ** 2 * math.cos(math.radians(inclination_deg))
    return math.degrees(rate) * 86400.0


def _sun_unit_vectors(day):
    """Direction of the Sun (equatorial axes) for days since 1 January.

    A circular Earth orbit: the Sun's ecliptic longitude advances evenly, and
    the equinox falls on day 81. Same level of approximation as power.py.
    """
    eps = math.radians(power.AXIAL_TILT_DEG)
    lam = 2.0 * np.pi * (day - 81.25) / 365.0
    return np.stack([np.cos(lam), np.sin(lam) * math.cos(eps), np.sin(lam) * math.sin(eps)], axis=1)


def beta_series_deg(altitude_km, inclination_deg, raan0_deg, days=DAYS_PER_YEAR, step_days=0.5,
                    ltan_start_hours=None):
    """Absolute beta angle (degrees) through a year for a drifting orbit plane.

    raan0_deg is the starting node angle. If ltan_start_hours is given, it is
    used instead: the node starts at that local time of day on 1 January.
    Returns (day, beta).
    """
    day = np.arange(0.0, days, step_days) + 1.0
    sun = _sun_unit_vectors(day)
    inc = math.radians(inclination_deg)
    if ltan_start_hours is not None:
        sun_ra0 = math.atan2(sun[0, 1], sun[0, 0])
        raan0 = sun_ra0 + math.radians((ltan_start_hours - 12.0) * 15.0)
    else:
        raan0 = math.radians(raan0_deg)
    raan = raan0 + math.radians(nodal_precession_deg_per_day(altitude_km, inclination_deg)) * (day - 1.0)
    normal = np.stack([math.sin(inc) * np.sin(raan), -math.sin(inc) * np.cos(raan),
                       np.full_like(day, math.cos(inc))], axis=1)
    sin_beta = np.sum(sun * normal, axis=1)
    return day, np.degrees(np.abs(np.arcsin(np.clip(sin_beta, -1.0, 1.0))))


def sunlit_fraction(altitude_km, beta_deg):
    """Fraction of each orbit spent in sunlight, for an array of beta angles.

    The same shadow geometry as power.eclipse_s, applied to many angles at once.
    """
    beta = np.radians(np.asarray(beta_deg, dtype=float))
    rho = math.asin(R_EARTH_M / (R_EARTH_M + altitude_km * 1e3))
    ratio = math.cos(rho) / np.maximum(np.cos(beta), 1e-12)
    in_shadow = np.abs(beta) < rho
    half = np.where(in_shadow, np.arccos(np.clip(ratio, -1.0, 1.0)), 0.0)
    return 1.0 - half / math.pi


def pointing_factor(beta_deg, pointing="two_axis"):
    """Share of the available sunlight the arrays capture, by pointing mode."""
    if pointing not in POINTING_MODES:
        raise ValueError(f"pointing must be one of {POINTING_MODES}, not {pointing!r}")
    if pointing == "two_axis":
        return np.ones_like(np.asarray(beta_deg, dtype=float))
    return np.cos(np.radians(np.asarray(beta_deg, dtype=float)))


# ---------------------------------------------------------------------------
# One shell
# ---------------------------------------------------------------------------
def shell_beta_series(a, shell, sso_inclination="required"):
    """Beta angles through the year for a shell: list of arrays (one per
    starting orientation; a single array for a sun-synchronous shell).

    sso_inclination: "required" treats a shell marked sun-synchronous as truly
    so, at the inclination that altitude demands. "published" uses the listed
    inclination, which makes the node drift relative to the Sun.
    """
    h = shell.mid_km
    if shell.sun_synchronous and sso_inclination == "required":
        return [power.beta_over_year_deg(h, a.ltan_hours, days=365)]
    if shell.sun_synchronous:
        return [beta_series_deg(h, shell.inclination_deg, 0.0, ltan_start_hours=a.ltan_hours)[1]]
    starts = np.linspace(0.0, 360.0, N_START_ORIENTATIONS, endpoint=False)
    return [beta_series_deg(h, shell.inclination_deg, r)[1] for r in starts]


def shell_capacity_factor(a, shell, pointing="two_axis", sso_inclination="required"):
    """Average over a year of (sunlit fraction x pointing factor), at start of life."""
    h = shell.mid_km
    values = [float(np.mean(sunlit_fraction(h, b) * pointing_factor(b, pointing)))
              for b in shell_beta_series(a, shell, sso_inclination)]
    return float(np.mean(values))


def mean_eclipse_minutes(a, shell, sso_inclination="required"):
    """Average minutes in shadow per orbit over the year."""
    h = shell.mid_km
    frac = np.mean([np.mean(1.0 - sunlit_fraction(h, b)) for b in shell_beta_series(a, shell, sso_inclination)])
    return float(frac) * power.orbit_period_s(h) / 60.0


def life_average_degradation(a, years=None):
    """Average array output over the design life as a share of start-of-life output."""
    years = a.design_life_years if years is None else years
    k = -math.log(1.0 - a.array_degradation_per_year)
    return (1.0 - math.exp(-k * years)) / (k * years)


# ---------------------------------------------------------------------------
# The whole constellation
# ---------------------------------------------------------------------------
def shell_table(a=None, pointing="two_axis", sso_inclination="required"):
    """One row (dict) per shell, with energy per satellite and per shell."""
    a = a or Assumptions()
    per_shell = a.constellation_size / len(debris.SHELLS)
    life = life_average_degradation(a)
    rows = []
    for shell in debris.SHELLS:
        cf = shell_capacity_factor(a, shell, pointing, sso_inclination)
        inc = (power.sso_inclination_deg(shell.mid_km)
               if shell.sun_synchronous and sso_inclination == "required" else shell.inclination_deg)
        energy_mwh = cf * a.array_rated_w * HOURS_PER_YEAR / 1e6
        rows.append({
            "shell": shell.name, "sun_synchronous": shell.sun_synchronous, "altitude_km": shell.mid_km,
            "inclination_deg": inc, "period_min": power.orbit_period_s(shell.mid_km) / 60.0,
            "eclipse_min_mean": mean_eclipse_minutes(a, shell, sso_inclination),
            "capacity_factor": cf, "energy_per_sat_mwh": energy_mwh,
            "satellites": per_shell, "shell_energy_twh": energy_mwh * per_shell / 1e6,
            "mean_power_kw": cf * a.array_rated_w / 1e3,
            "supply_vs_load": cf * a.array_rated_w / a.avg_load_w,
            "supply_vs_load_life": cf * life * a.array_rated_w / a.avg_load_w,
            "rated_needed_w": a.avg_load_w / (cf * (1.0 - a.array_degradation_per_year) ** a.design_life_years),
        })
    return rows


def fleet_summary(a=None, pointing="two_axis", sso_inclination="required"):
    """Constellation totals, following the definition: total energy generated in
    a year over (total rated power x hours in a year)."""
    a = a or Assumptions()
    rows = shell_table(a, pointing, sso_inclination)
    total_twh = sum(r["shell_energy_twh"] for r in rows)
    rated_gw = a.constellation_size * a.array_rated_w / 1e9
    cf = total_twh * 1e3 / (rated_gw * HOURS_PER_YEAR)
    life = life_average_degradation(a)
    load_gw = a.constellation_size * a.avg_load_w / 1e9
    sso_rows = [r for r in rows if r["sun_synchronous"]]
    inc_rows = [r for r in rows if not r["sun_synchronous"]]
    return {
        "rows": rows, "total_energy_twh": total_twh, "rated_gw": rated_gw,
        "capacity_factor": cf, "life_degradation_factor": life,
        "capacity_factor_life_average": cf * life,
        "mean_power_per_sat_kw": cf * a.array_rated_w / 1e3,
        "mean_power_per_sat_life_kw": cf * life * a.array_rated_w / 1e3,
        "load_gw": load_gw, "load_kw": a.avg_load_w / 1e3,
        "sso_cf": float(np.mean([r["capacity_factor"] for r in sso_rows])),
        "inclined_cf": float(np.mean([r["capacity_factor"] for r in inc_rows])),
        # Energy balance must be judged satellite by satellite: surplus power on a
        # dawn-dusk satellite cannot be passed to an inclined one.
        "sso_supply_vs_load": float(np.mean([r["supply_vs_load"] for r in sso_rows])),
        "inclined_supply_vs_load": float(np.mean([r["supply_vs_load"] for r in inc_rows])),
        "sso_supply_vs_load_life": float(np.mean([r["supply_vs_load_life"] for r in sso_rows])),
        "inclined_supply_vs_load_life": float(np.mean([r["supply_vs_load_life"] for r in inc_rows])),
        "inclined_rated_needed_w": float(np.mean([r["rated_needed_w"] for r in inc_rows])),
    }


def sso_share_table(a=None, shares=(0.0, 0.25, 0.5, 0.75, 1.0), pointing="two_axis"):
    """Fleet capacity factor if a given share of the satellites is in the
    sun-synchronous shells and the rest in the inclined shells. {share: factor}.

    The order does not say how satellites are split between shells, so the
    fleet factor is a scenario. It is a straight line between the two groups.
    """
    f = fleet_summary(a or Assumptions(), pointing)
    return {s: s * f["sso_cf"] + (1.0 - s) * f["inclined_cf"] for s in shares}


def ltan_sensitivity(a=None, hours=(6.0, 6.5, 7.0, 8.0, 10.5, 12.0)):
    """Capacity factor of the sun-synchronous shells for other local times of
    the ascending node. {ltan_hours: mean capacity factor of the three shells}."""
    a = a or Assumptions()
    out = {}
    for h in hours:
        a_h = a.with_overrides(ltan_hours=h)
        out[h] = float(np.mean([shell_capacity_factor(a_h, s) for s in debris.SHELLS if s.sun_synchronous]))
    return out


def published_inclination_case(a=None):
    """Sun-synchronous shells at their LISTED inclinations rather than the ones
    sun-synchronism demands. {shell name: (required deg, listed deg, capacity factor)}.

    The 707-744 km shell is listed at 97.2 degrees, but a sun-synchronous orbit
    at that altitude needs about 98.3; at the listed value the orbit plane drifts
    about 3 hours of local time per year relative to the Sun.
    """
    a = a or Assumptions()
    out = {}
    for s in debris.SHELLS:
        if s.sun_synchronous:
            out[s.name] = (power.sso_inclination_deg(s.mid_km), s.inclination_deg,
                           shell_capacity_factor(a, s, sso_inclination="published"))
    return out


# ---------------------------------------------------------------------------
# Report and figure
# ---------------------------------------------------------------------------
def print_report(a=None, pointing="two_axis"):
    a = a or Assumptions()
    f = fleet_summary(a, pointing)
    print(f"SOLAR CAPACITY FACTOR  ({'arrays always face the Sun' if pointing == 'two_axis' else 'single-axis arrays: lose cos(beta)'})")
    print(f"  Rated array power {a.array_rated_w / 1e3:.0f} kW per satellite, {a.constellation_size:,.0f} satellites "
          f"split equally over six shells = {f['rated_gw']:.0f} GW; average load {f['load_kw']:.0f} kW each\n")
    print(f"  {'Shell':<14}{'Alt':>6}{'Incl':>7}{'Eclipse':>10}{'Capacity':>10}{'Energy per':>12}{'Supply/load':>13}{'Rated to cover':>16}")
    print(f"  {'':<14}{'km':>6}{'deg':>7}{'min/orbit':>10}{'factor':>10}{'sat MWh/yr':>12}{'start / life':>13}{'load at end kW':>16}")
    for r in f["rows"]:
        tag = " SSO" if r["sun_synchronous"] else ""
        print(f"  {r['shell']:<14}{r['altitude_km']:>6.0f}{r['inclination_deg']:>7.1f}{r['eclipse_min_mean']:>10.1f}"
              f"{r['capacity_factor']:>10.3f}{r['energy_per_sat_mwh']:>12.0f}"
              f"{r['supply_vs_load']:>7.2f} /{r['supply_vs_load_life']:>5.2f}{r['rated_needed_w'] / 1e3:>16.0f}{tag}")
    print("  (Supply/load is judged satellite by satellite: surplus on one satellite cannot power another.)")
    print(f"\n  Fleet energy per year           {f['total_energy_twh']:>10,.0f} TWh")
    print(f"  Fleet capacity factor           {f['capacity_factor']:>10.3f}   (start of life, equal shares)")
    print(f"  Life average ({a.design_life_years:g} y, {a.array_degradation_per_year:.2%}/yr loss)  {f['capacity_factor_life_average']:>10.3f}")
    print(f"  Sun-synchronous shells alone    {f['sso_cf']:>10.3f}")
    print(f"  Inclined shells alone           {f['inclined_cf']:>10.3f}")
    print("\n  Fleet capacity factor by share of satellites in the sun-synchronous shells:")
    print("    " + "   ".join(f"{int(s * 100)}%: {v:.3f}" for s, v in sso_share_table(a, pointing=pointing).items()))
    print("\n  Sun-synchronous shells at other local times of node (capacity factor):")
    print("    " + "   ".join(f"{h:g}h: {v:.3f}" for h, v in ltan_sensitivity(a).items()))
    print("\n  Sun-synchronous shells at their LISTED inclinations (node drifts away from dawn-dusk):")
    for name, (need, listed, cf) in published_inclination_case(a).items():
        print(f"    {name:<14} needs {need:.2f}, listed {listed:.1f}: capacity factor {cf:.3f}")
    print("\n  'Rated' is taken as the start-of-life output in sunlight at normal incidence. Ignores penumbra,")
    print("  battery losses, array temperature and time spent pointing away from the Sun; each lowers the result.")


def make_figures(outdir="figures", a=None):
    """Save one figure: capacity factor by shell, and the effect of pointing."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    two = fleet_summary(a, "two_axis")
    one = fleet_summary(a, "one_axis")
    names = [r["shell"] for r in two["rows"]]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(9.4, 5.4))
    w = 0.38
    ax.bar(x - w / 2, [r["capacity_factor"] for r in two["rows"]], w, color="#c0392b",
           label="Arrays always face the Sun")
    ax.bar(x + w / 2, [r["capacity_factor"] for r in one["rows"]], w, color="#7f8c8d",
           label="Single-axis arrays (lose cos beta)")
    ax.axhline(two["capacity_factor"], color="#c0392b", linestyle="--", linewidth=1.3)
    box = dict(facecolor="white", alpha=0.88, edgecolor="none", pad=1.5)
    ax.text(-0.45, two["capacity_factor"] - 0.06, f"fleet average = {two['capacity_factor']:.2f}",
            fontsize=9, color="#c0392b", bbox=box)
    ax.axhline(a.avg_load_w / a.array_rated_w, color="#2980b9", linestyle=":", linewidth=1.5)
    ax.text(-0.45, a.avg_load_w / a.array_rated_w + 0.015,
            f"average load ÷ rated array power = {a.avg_load_w / a.array_rated_w:.2f}", fontsize=9, color="#2980b9", bbox=box)
    for i, r in enumerate(two["rows"]):
        ax.text(i - w / 2, r["capacity_factor"] + 0.01, f"{r['capacity_factor']:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{n}\n{'sun-sync' if r['sun_synchronous'] else 'inclined'}" for n, r in zip(names, two["rows"])],
                       fontsize=8.5)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Capacity factor (start of life)", fontsize=11, fontweight="bold")
    ax.set_title("Solar capacity factor by shell", fontsize=12, fontweight="bold")
    ax.grid(True, axis="y", linestyle="--", alpha=0.3)
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    path = outdir / "capacity_factor.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return [path]


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind solar capacity factor by shell")
    parser.add_argument("--config", help="JSON file of assumption overrides")
    parser.add_argument("--set", action="append", metavar="NAME=VALUE", help="override one assumption; can be repeated")
    parser.add_argument("--pointing", choices=POINTING_MODES, default="two_axis")
    parser.add_argument("--plot", action="store_true", help="also save a figure")
    parser.add_argument("--outdir", default="figures", help="folder for figures")
    args = parser.parse_args(argv)

    from starmind.thermal import build_assumptions
    try:
        a = build_assumptions(args.config, args.set)
    except (KeyError, ValueError, FileNotFoundError) as err:
        raise SystemExit(f"Problem with assumptions: {err}")

    print_report(a, args.pointing)
    if args.plot:
        for path in make_figures(args.outdir, a):
            print(f"Saved {path}")


if __name__ == "__main__":
    main()
