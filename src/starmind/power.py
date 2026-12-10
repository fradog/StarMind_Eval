# -*- coding: utf-8 -*-
"""
Power-system model for the StarMind AI1 satellite: solar array, eclipse and battery.

The questions
-------------
1. Is the published 210 kW solar array big enough to run the 175 kW average
   compute load, including after years of degradation in orbit?
2. A sun-synchronous orbit gets "continuous" sunlight, but not always. How long
   are the eclipses, and what battery would they require?
3. Peak compute (250 kW) is more than the array can supply. What battery would
   it take to ride through a peak of a given length, and how does that compare
   with how long the radiator can tolerate the peak?

Modeling choice: peaks are scheduled in sunlight; in eclipse the satellite runs
at (eclipse_load_fraction x average load).

How the model works (first pass, deliberately simple)
-----------------------------------------------------
- The orbit is circular and sun-synchronous. The Sun angle (beta) over the year
  comes from the orbit's inclination and local time, using a simple seasonal
  model of the Sun's declination.
- Eclipse duration comes from the same geometry used in thermal.py.
- In sunlight the array powers the load and recharges the battery; in eclipse
  the battery powers the load.
- Everything adjustable lives in assumptions.py.

Run it with:
    python -m starmind.power               # print the report
    python -m starmind.power --plot        # also save figures to figures/
"""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind.sensitivity import peak_duration_limit_min
from starmind.thermal import MU_EARTH, R_EARTH_M, eclipse_half_angle

AXIAL_TILT_DEG = 23.44          # Earth's tilt, sets the Sun's seasonal declination
SECONDS_PER_YEAR = 365.25 * 86400.0


# ---------------------------------------------------------------------------
# Orbit geometry
# ---------------------------------------------------------------------------
def orbit_period_s(altitude_km):
    r = R_EARTH_M + altitude_km * 1e3
    return 2.0 * math.pi * math.sqrt(r**3 / MU_EARTH)


def eclipse_s(altitude_km, beta_deg):
    """Seconds spent in Earth's shadow per orbit at the given beta angle."""
    rho = math.asin(R_EARTH_M / (R_EARTH_M + altitude_km * 1e3))
    half = eclipse_half_angle(math.radians(beta_deg), rho)
    return orbit_period_s(altitude_km) * half / math.pi


def sso_inclination_deg(altitude_km):
    """Inclination of a circular sun-synchronous orbit at this altitude.

    Uses the standard result cos(i) = -(a / 12352 km)^(7/2), where a is the
    orbit radius. (About 97.8 degrees at 600 km.)
    """
    a_km = (R_EARTH_M / 1e3) + altitude_km
    cos_i = -((a_km / 12352.0) ** 3.5)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos_i))))


def beta_over_year_deg(altitude_km, ltan_hours, days=365):
    """Absolute beta angle (degrees) for each day of the year.

    sin(beta) = sin(i) cos(dec) sin(node - sun) + cos(i) sin(dec)

    where dec is the Sun's declination (a simple seasonal sine model) and
    (node - sun) is set by the local time of the ascending node. This ignores
    small effects (Earth's orbital eccentricity, equation of time), so treat
    the results as first-pass estimates.
    """
    inc = math.radians(sso_inclination_deg(altitude_km))
    node_minus_sun = math.radians((ltan_hours - 12.0) * 15.0)
    day = np.arange(1, days + 1)
    dec = np.radians(-AXIAL_TILT_DEG) * np.cos(2.0 * np.pi * (day + 10) / 365.0)
    sin_beta = (math.sin(inc) * np.cos(dec) * math.sin(node_minus_sun)
                + math.cos(inc) * np.sin(dec))
    return np.degrees(np.abs(np.arcsin(np.clip(sin_beta, -1.0, 1.0))))


# ---------------------------------------------------------------------------
# Array and battery building blocks
# ---------------------------------------------------------------------------
def eclipse_free_beta_deg(altitude_km):
    """Beta angle above which the satellite never enters Earth's shadow.

    The shadow is a cylinder of Earth's radius, so an orbit stays sunlit when
    the Sun is far enough above the orbit plane: sin(beta) > R / (R + h).
    """
    return math.degrees(math.asin(R_EARTH_M / (R_EARTH_M + altitude_km * 1e3)))


def days_at_or_above_beta(altitude_km, ltan_hours, threshold_deg, days=365):
    """Number of days in a year with beta angle at or above a threshold."""
    return int(np.sum(beta_over_year_deg(altitude_km, ltan_hours, days) >= threshold_deg))


def array_area_m2(a):
    """Array area implied by the rated output and the specific power."""
    return a.array_rated_w / a.array_specific_power_w_m2


def array_output_w(a, years=0.0):
    """Array output (W) after the given years in orbit."""
    return a.array_rated_w * (1.0 - a.array_degradation_per_year) ** years


def array_needed_in_sun_w(a, eclipse_seconds, period_seconds):
    """Array output needed in sunlight to run the average load AND recharge
    the battery for the eclipse that follows."""
    sun_s = period_seconds - eclipse_seconds
    if eclipse_seconds <= 0:
        return a.avg_load_w
    energy_out_wh = a.avg_load_w * a.eclipse_load_fraction * eclipse_seconds / 3600.0
    recharge_w = (energy_out_wh / a.battery_round_trip_eff) / (sun_s / 3600.0)
    return a.avg_load_w + recharge_w


def max_avg_load_w(a, eclipse_seconds, period_seconds, years=None):
    """Largest average load the array can support (after `years` in orbit)
    given the eclipse. Solves array_needed_in_sun_w = array output."""
    years = a.design_life_years if years is None else years
    available = array_output_w(a, years)
    sun_s = period_seconds - eclipse_seconds
    # needed = L + (L * f * ecl / eta) / sun  =  L * (1 + f * ecl / (eta * sun))
    factor = 1.0 + a.eclipse_load_fraction * eclipse_seconds / (a.battery_round_trip_eff * sun_s)
    return available / factor


def battery_usable_wh(a, eclipse_seconds, peak_minutes=None, array_w=None):
    """Battery energy (Wh) that must be deliverable, taking the worse of:

    - eclipse at the (possibly throttled) average load, or
    - a compute peak in sunlight that exceeds what the array can supply.

    Modeling choice: compute peaks are scheduled in sunlight. In eclipse the
    satellite runs at eclipse_load_fraction x the average load. (A peak that
    landed inside an eclipse would need far more battery; see the docs.)
    """
    peak_minutes = a.peak_duration_min if peak_minutes is None else peak_minutes
    array_w = array_output_w(a, a.design_life_years) if array_w is None else array_w
    eclipse_only = a.avg_load_w * a.eclipse_load_fraction * eclipse_seconds / 3600.0
    peak_in_sun = max(0.0, a.power_w - array_w) * peak_minutes / 60.0
    return max(eclipse_only, peak_in_sun)


def battery_nameplate_wh(a, usable_wh):
    """Installed battery capacity so the usable energy is within the depth limit."""
    return usable_wh / a.battery_dod_max


# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
@dataclass
class PowerResult:
    """Everything the power analysis produces."""
    assumptions: Assumptions
    inclination_deg: float
    period_min: float
    beta_min_deg: float
    beta_max_deg: float
    eclipse_days_per_year: int
    eclipse_max_min: float
    # Array
    array_area_m2: float
    array_bol_w: float
    array_eol_w: float
    array_mass_kg: float
    # Worst day of the year
    needed_in_sun_w: float            # array output needed on the worst day
    max_avg_load_eol_w: float         # largest average load the EOL array can support
    array_margin_eol: float           # EOL output / needed (1.0 = exactly enough)
    # Battery
    battery_usable_wh: float
    battery_nameplate_wh: float
    battery_mass_kg: float
    eclipse_cycle_dod: float          # depth of discharge on a normal eclipse cycle
    eclipse_cycles_per_year: float
    # Peak
    peak_deficit_w: float             # peak minus what the EOL array supplies
    thermal_peak_limit_min: float     # minutes before GPUs hit the limit
    # Mass check
    allowed_mass_avg_kg: float
    allowed_mass_peak_kg: float
    array_plus_battery_kg: float


def analyze(assumptions=None, **overrides):
    """Run the full power analysis. Returns a PowerResult."""
    a = assumptions if assumptions is not None else Assumptions()
    if overrides:
        a = a.with_overrides(**overrides)

    period = orbit_period_s(a.altitude_km)
    inc = sso_inclination_deg(a.altitude_km)
    betas = beta_over_year_deg(a.altitude_km, a.ltan_hours)
    ecl_each_day = np.array([eclipse_s(a.altitude_km, b) for b in betas])
    worst_ecl = float(ecl_each_day.max())

    bol = a.array_rated_w
    eol = array_output_w(a, a.design_life_years)
    area = array_area_m2(a)
    needed = array_needed_in_sun_w(a, worst_ecl, period)
    max_load = max_avg_load_w(a, worst_ecl, period)

    usable = battery_usable_wh(a, worst_ecl, array_w=eol)
    nameplate = battery_nameplate_wh(a, usable)
    normal_cycle_wh = a.avg_load_w * a.eclipse_load_fraction * worst_ecl / 3600.0
    dod = normal_cycle_wh / nameplate if nameplate > 0 else 0.0
    cycles = SECONDS_PER_YEAR / period * float((ecl_each_day > 0).mean())

    array_mass = area * a.array_areal_density_kg_m2
    battery_mass = nameplate / a.battery_specific_energy_wh_kg

    return PowerResult(
        assumptions=a,
        inclination_deg=inc,
        period_min=period / 60.0,
        beta_min_deg=float(betas.min()),
        beta_max_deg=float(betas.max()),
        eclipse_days_per_year=int((ecl_each_day > 0).sum()),
        eclipse_max_min=worst_ecl / 60.0,
        array_area_m2=area,
        array_bol_w=bol,
        array_eol_w=eol,
        array_mass_kg=array_mass,
        needed_in_sun_w=needed,
        max_avg_load_eol_w=max_load,
        array_margin_eol=eol / needed,
        battery_usable_wh=usable,
        battery_nameplate_wh=nameplate,
        battery_mass_kg=battery_mass,
        eclipse_cycle_dod=dod,
        eclipse_cycles_per_year=cycles,
        peak_deficit_w=max(0.0, a.power_w - eol),
        thermal_peak_limit_min=peak_duration_limit_min(a),
        allowed_mass_avg_kg=a.avg_load_w / 1e3 / a.vehicle_kw_per_ton * 1000.0,
        allowed_mass_peak_kg=a.power_w / 1e3 / a.vehicle_kw_per_ton * 1000.0,
        array_plus_battery_kg=array_mass + battery_mass,
    )


def min_beta_for_average_load(a, years=None):
    """Smallest beta angle (degrees) at which the array can still support the
    average load, after `years` in orbit. 0 means it works even at beta = 0;
    math.inf means it fails even with no eclipse at all."""
    years = a.design_life_years if years is None else years
    period = orbit_period_s(a.altitude_km)

    def ok(beta):
        return max_avg_load_w(a, eclipse_s(a.altitude_km, beta), period, years) >= a.avg_load_w

    if ok(0.0):
        return 0.0
    if not ok(90.0):
        return math.inf
    lo, hi = 0.0, 90.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        if ok(mid):
            hi = mid
        else:
            lo = mid
    return hi


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def _kw(w):
    return f"{w / 1e3:.0f} kW"


def print_report(a=None):
    a = a or Assumptions()
    r = analyze(a)
    yrs = a.design_life_years
    print(f"Power analysis: {_kw(a.avg_load_w)} average / {_kw(a.power_w)} peak compute, "
          f"{a.altitude_km:.0f} km sun-synchronous, local node time {a.ltan_hours:.1f} h\n")

    print("ORBIT")
    print(f"  Inclination {r.inclination_deg:.1f}°, period {r.period_min:.1f} min")
    print(f"  Sun angle (beta) over the year: {r.beta_min_deg:.0f}° to {r.beta_max_deg:.0f}°")
    if r.eclipse_days_per_year == 0:
        print("  No eclipses at any time of year")
    else:
        print(f"  Eclipses on {r.eclipse_days_per_year} days a year, up to "
              f"{r.eclipse_max_min:.1f} min per orbit\n")

    print("SOLAR ARRAY")
    print(f"  Rated {_kw(r.array_bol_w)} at {a.array_specific_power_w_m2:.0f} W/m² "
          f"-> {r.array_area_m2:.0f} m² and about {r.array_mass_kg:.0f} kg "
          f"(at {a.array_areal_density_kg_m2:.1f} kg/m², unverified)")
    print(f"  After {yrs:.0f} years at {a.array_degradation_per_year * 100:.2f}%/yr: "
          f"{_kw(r.array_eol_w)}")
    print(f"  On the worst eclipse day the array must supply {_kw(r.needed_in_sun_w)} in "
          f"sunlight to carry the average load and recharge")
    verdict = "ENOUGH" if r.array_margin_eol >= 1.0 else "NOT ENOUGH"
    print(f"  End-of-life margin: {r.array_margin_eol:.2f}x -> {verdict} "
          f"(array can support an average load of {_kw(r.max_avg_load_eol_w)} that day)")
    min_beta = min_beta_for_average_load(a)
    if min_beta == 0.0:
        print("  The array supports the average load at every beta angle")
    elif math.isinf(min_beta):
        print("  The array cannot support the average load even with no eclipse")
    else:
        print(f"  The array supports the average load only when beta is above {min_beta:.0f}°\n")

    print("BATTERY")
    print(f"  Energy that must be deliverable: {r.battery_usable_wh / 1e3:.0f} kWh "
          f"(worse of: eclipse at {a.eclipse_load_fraction * 100:.0f}% of average load, "
          f"or a {a.peak_duration_min:.0f}-min peak in sunlight)")
    print(f"  Installed capacity at {a.battery_dod_max * 100:.0f}% depth limit: "
          f"{r.battery_nameplate_wh / 1e3:.0f} kWh -> about {r.battery_mass_kg:.0f} kg "
          f"(at {a.battery_specific_energy_wh_kg:.0f} Wh/kg, unverified)")
    print(f"  Normal eclipse cycle depth {r.eclipse_cycle_dod * 100:.0f}%, about "
          f"{r.eclipse_cycles_per_year:.0f} eclipse cycles a year\n")

    print("PEAK COMPUTE")
    print(f"  Peak {_kw(a.power_w)} exceeds the end-of-life array by {_kw(r.peak_deficit_w)}")
    if math.isinf(r.thermal_peak_limit_min):
        print("  The radiator can sustain the peak indefinitely")
    else:
        print(f"  Thermal limit: starting from average load, the GPUs reach their junction limit "
              f"in about {r.thermal_peak_limit_min:.0f} min at peak")
        need_wh = r.peak_deficit_w * r.thermal_peak_limit_min / 60.0
        print(f"  Battery energy to cover the array shortfall for that long: {need_wh / 1e3:.1f} kWh\n")

    print("MASS CHECK (published 75 kW per ton)")
    print(f"  Whole satellite would weigh {r.allowed_mass_avg_kg:.0f} kg if 75 kW/ton refers to "
          f"average power, {r.allowed_mass_peak_kg:.0f} kg if it refers to peak")
    print(f"  Array plus battery alone: {r.array_plus_battery_kg:.0f} kg "
          f"({r.array_plus_battery_kg / r.allowed_mass_avg_kg * 100:.0f}% of the lighter figure)")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures(outdir="figures", a=None):
    """Save the two power-analysis figures. Returns their paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    period = orbit_period_s(a.altitude_km)
    paths = []

    # Figure 1: array needed versus beta angle
    betas = np.linspace(0, 90, 91)
    needed = [array_needed_in_sun_w(a, eclipse_s(a.altitude_km, b), period) / 1e3 for b in betas]
    year_beta = beta_over_year_deg(a.altitude_km, a.ltan_hours)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(betas, needed, color="#c0392b", linewidth=2.5,
            label=f"Array output needed in sunlight ({a.avg_load_w / 1e3:.0f} kW average load)")
    ax.axhline(a.array_rated_w / 1e3, color="#16a085", linewidth=2,
               label=f"Published array rating, start of life ({a.array_rated_w / 1e3:.0f} kW)")
    ax.axhline(array_output_w(a, a.design_life_years) / 1e3, color="#16a085", linestyle="--",
               linewidth=2, label=f"Same array after {a.design_life_years:.0f} years "
               f"({array_output_w(a, a.design_life_years) / 1e3:.0f} kW)")
    ax.axvspan(year_beta.min(), year_beta.max(), color="#2c3e50", alpha=0.12,
               label=f"Beta range over the year for a {a.ltan_hours:.0f}:00 node "
                     f"({year_beta.min():.0f}° to {year_beta.max():.0f}°)")
    ax.set_xlabel("Beta angle (degrees): low = long eclipses, high = continuous sunlight",
                  fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Array output needed (kW)", fontsize=11, fontweight="bold")
    ax.set_title("Can the array carry the average load through the eclipse season?",
                 fontsize=11.5, fontweight="bold")
    ax.set_xlim(0, 90)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=8.5)
    fig.tight_layout()
    path = outdir / "power_array_vs_beta.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)

    # Figure 2: battery needed versus how long the peak lasts
    r = analyze(a)
    minutes = np.linspace(0, 120, 121)
    worst_ecl = r.eclipse_max_min * 60.0
    eol = r.array_eol_w
    kwh = [battery_nameplate_wh(a, battery_usable_wh(a, worst_ecl, m, eol)) / 1e3 for m in minutes]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(minutes, kwh, color="#c0392b", linewidth=2.5,
            label="Installed battery needed (worst eclipse day)")
    ax.set_xlabel("How long the peak load lasts (minutes)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Installed battery capacity (kWh)", fontsize=11, fontweight="bold")
    if math.isfinite(r.thermal_peak_limit_min):
        ax.axvline(r.thermal_peak_limit_min, color="#8e44ad", linestyle="-.", linewidth=1.6,
                   label=f"Radiator limit: GPUs overheat after about "
                         f"{r.thermal_peak_limit_min:.0f} min at peak")
    ax.set_xlim(0, 120)
    ax.set_ylim(bottom=0)
    ax2 = ax.secondary_yaxis("right", functions=(
        lambda kwh_: kwh_ * 1e3 / a.battery_specific_energy_wh_kg,
        lambda kg: kg * a.battery_specific_energy_wh_kg / 1e3))
    ax2.set_ylabel(f"Battery mass (kg, at {a.battery_specific_energy_wh_kg:.0f} Wh/kg)",
                   fontsize=10.5, fontweight="bold")
    ax.set_title(f"Battery needed to ride through a {a.power_w / 1e3:.0f} kW peak\n"
                 f"({a.altitude_km:.0f} km, {a.ltan_hours:.0f}:00 node, depth limit "
                 f"{a.battery_dod_max * 100:.0f}%)", fontsize=11.5, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), fontsize=9)
    fig.tight_layout()
    path = outdir / "power_battery_vs_peak.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)
    return paths


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind power-system analysis")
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
