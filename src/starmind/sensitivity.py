# -*- coding: utf-8 -*-
"""
Junction-temperature sensitivity analysis for the StarMind radiator.

The question
------------
At peak load, can a 110 m² radiator keep the GPUs below their temperature limit?
What would have to be true for the answer to be "yes"?

How the model answers it
------------------------
The physics fixes the radiator temperature: it depends on heat load, radiator
area, emissivity, orientation and the orbit environment, but NOT on the
junction-to-radiator temperature drop or the chip limit.

    junction temperature = radiator temperature + temperature drop (dt)
    margin               = junction limit - junction temperature

So the analysis computes the radiator temperature first, then asks how large
the drop can be (or how big the radiator must be) for the margin to reach zero.

Run it with:
    python -m starmind.sensitivity                # print the tables
    python -m starmind.sensitivity --plot         # also save figures to figures/
"""

import argparse
import math
from pathlib import Path

from starmind.assumptions import Assumptions
from starmind.thermal import run_orbital_thermal_sim

# Beta angles checked when looking for the worst case. A sun-synchronous orbit
# sweeps through a range of beta angles over the year.
DEFAULT_BETAS = (0.0, 30.0, 60.0, 85.0, 90.0)


# ---------------------------------------------------------------------------
# Building blocks
# ---------------------------------------------------------------------------
def worst_case_radiator_temp_c(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """Hottest radiator surface temperature (°C) seen over an orbit, in the
    worst of the given beta angles."""
    return max(
        run_orbital_thermal_sim(b, a, track_sun_yaw=track_sun_yaw).t_trace_c.max()
        for b in betas
    )


def junction_temp_c(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """Implied peak GPU junction temperature (°C)."""
    return worst_case_radiator_temp_c(a, track_sun_yaw, betas) + a.dt_junction_to_rad_k


def junction_margin_k(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """Junction limit minus implied junction temperature. Positive = OK."""
    return a.t_junction_limit_c - junction_temp_c(a, track_sun_yaw, betas)


def max_tolerable_dt_k(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """Largest junction-to-radiator drop (K) that still meets the junction limit."""
    return a.t_junction_limit_c - worst_case_radiator_temp_c(a, track_sun_yaw, betas)


def _smallest_passing(margin, lo, hi, tolerance, max_iter=60):
    """Smallest x in [lo, hi] where margin(x) >= 0, for a margin that rises with x.

    Returns lo if the margin is already met at lo, and math.inf if it is not
    met even at hi (meaning: impossible within the range searched).
    """
    if margin(lo) >= 0:
        return lo
    if margin(hi) < 0:
        return math.inf
    for _ in range(max_iter):
        mid = 0.5 * (lo + hi)
        if margin(mid) < 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tolerance:
            break
    return hi


def breakeven_area_m2(a, track_sun_yaw=True, betas=DEFAULT_BETAS,
                      area_range=(20.0, 2000.0)):
    """Smallest radiator area (m², one face) that meets the junction limit,
    keeping every other assumption fixed. math.inf if even the largest area
    searched is not enough."""
    def margin(area):
        return junction_margin_k(a.with_overrides(rad_area_m2=area), track_sun_yaw, betas)
    return _smallest_passing(margin, area_range[0], area_range[1], tolerance=0.05)


def required_emissivity(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """Smallest emissivity that meets the junction limit with the radiator
    area as given. math.inf means even an emissivity of 1.0 is not enough."""
    def margin(eps):
        return junction_margin_k(a.with_overrides(emissivity=eps), track_sun_yaw, betas)
    result = _smallest_passing(margin, 0.05, 1.0, tolerance=1e-4)
    return result  # math.inf if not achievable even at emissivity 1.0


def max_heat_load_w(a, track_sun_yaw=True, betas=DEFAULT_BETAS,
                    power_range=(10e3, 1e6)):
    """Largest heat load (W) the radiator can handle within the junction limit,
    keeping every other assumption fixed."""
    def margin(power):
        return junction_margin_k(a.with_overrides(power_w=power), track_sun_yaw, betas)
    lo, hi = power_range
    if margin(lo) < 0:
        return 0.0
    if margin(hi) >= 0:
        return math.inf
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if margin(mid) >= 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < 10.0:
            break
    return lo


def peak_duration_limit_min(a, track_sun_yaw=True, betas=DEFAULT_BETAS,
                            peak_w=None, start_w=None, max_minutes=600.0):
    """How many minutes the satellite can run at peak load before the GPUs
    reach their junction limit, starting from steady operation at the average
    load. Returns math.inf if the peak load can be sustained indefinitely.

    Uses the radiator's thermal mass (assumptions: masses and specific heats),
    so this is a first-pass estimate: the peak arrives on top of an
    already-warm radiator, and the radiator heats up at a rate set by the
    surplus heat divided by its heat capacity.

    peak_w   : heat load during the peak (default: a.power_w)
    start_w  : heat load before the peak (default: a.avg_load_w)
    """
    from starmind.thermal import SIGMA, SPACE_TEMP_K

    peak_w = a.power_w if peak_w is None else peak_w
    start_w = a.avg_load_w if start_w is None else start_w
    limit_k = a.radiator_design_temp_c + 273.15            # radiator temp at the limit
    c_th = (a.rad_mass_kg * a.rad_cp_j_kg_k + a.coolant_mass_kg * a.coolant_cp_j_kg_k
            + a.server_mass_kg * a.server_cp_j_kg_k)

    # Worst-case beta: the one with the least heat-rejection ability
    worst = max(betas, key=lambda b: run_orbital_thermal_sim(
        b, a.with_overrides(power_w=start_w), track_sun_yaw=track_sun_yaw).t_trace_c.max())
    pre = run_orbital_thermal_sim(worst, a.with_overrides(power_w=start_w),
                                  track_sun_yaw=track_sun_yaw)
    q_abs = pre.q_abs_mean_w_m2
    t_k = pre.t_trace_c.max() + 273.15                    # start from the warm end

    def rejected_w(temp_k):
        return (2.0 * a.emissivity * SIGMA * (temp_k**4 - SPACE_TEMP_K**4) - q_abs) * a.rad_area_m2

    if t_k >= limit_k:
        return 0.0
    dt_s = 5.0
    elapsed = 0.0
    while elapsed < max_minutes * 60.0:
        t_k += (peak_w - rejected_w(t_k)) / c_th * dt_s
        elapsed += dt_s
        if t_k >= limit_k:
            return elapsed / 60.0
        if peak_w <= rejected_w(t_k):                      # settled below the limit
            return math.inf
    return math.inf


def what_must_change(a, track_sun_yaw=True, betas=DEFAULT_BETAS):
    """For a case that runs too hot, the single change that would fix it,
    taken one at a time, all else unchanged."""
    t_rad = worst_case_radiator_temp_c(a, track_sun_yaw, betas)
    return {
        "radiator_temp_c": t_rad,
        "max_dt_k": a.t_junction_limit_c - t_rad,
        "min_junction_limit_c": t_rad + a.dt_junction_to_rad_k,
        "min_area_m2": breakeven_area_m2(a, track_sun_yaw, betas),
        "min_emissivity": required_emissivity(a, track_sun_yaw, betas),
        "max_load_w": max_heat_load_w(a, track_sun_yaw, betas),
    }


# ---------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------
def standard_scenarios(base=None):
    """The cases examined in docs/analysis_junction_temperature.md.

    Returns a list of (label, assumptions, track_sun_yaw).
    """
    base = base or Assumptions()
    peak = f"Peak {base.power_w / 1e3:.0f} kW"
    avg = f"Average {base.avg_load_w / 1e3:.0f} kW"
    return [
        (f"{peak}, sun-tracking", base, True),
        (f"{avg}, sun-tracking", base.with_overrides(power_w=base.avg_load_w), True),
        (f"{peak}, fixed blade", base, False),
        (f"{peak}, fixed blade, end-of-life coating (α=0.30)",
         base.with_overrides(solar_absorptivity=0.30), False),
    ]


def scenario_row(label, a, track_sun_yaw):
    """Compute the headline numbers for one scenario."""
    t_rad = worst_case_radiator_temp_c(a, track_sun_yaw)
    return {
        "label": label,
        "radiator_temp_c": t_rad,
        "junction_temp_c": t_rad + a.dt_junction_to_rad_k,
        "margin_k": a.t_junction_limit_c - (t_rad + a.dt_junction_to_rad_k),
        "max_dt_k": a.t_junction_limit_c - t_rad,
        "breakeven_area_m2": breakeven_area_m2(a, track_sun_yaw),
        "required_emissivity": required_emissivity(a, track_sun_yaw),
    }


def junction_limit_table(a=None, limits=(85.0, 90.0, 95.0, 100.0, 105.0)):
    """Margin for the baseline peak case under different assumed junction limits.

    The 95 °C limit is unverified, so this shows how much the conclusion
    depends on it.
    """
    a = a or Assumptions()
    t_rad = worst_case_radiator_temp_c(a, True)
    return [(lim, lim - (t_rad + a.dt_junction_to_rad_k)) for lim in limits]


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def _fmt(value, spec, impossible="impossible"):
    return impossible if math.isinf(value) else format(value, spec)


def print_report(base=None):
    base = base or Assumptions()
    print(f"Baseline: {base.power_w/1e3:.0f} kW, {base.rad_area_m2:.0f} m² (one face), "
          f"emissivity {base.emissivity:.2f}, junction limit {base.t_junction_limit_c:.0f} °C, "
          f"drop {base.dt_junction_to_rad_k:.0f} K, {base.altitude_km:.0f} km")
    print(f"Worst case over beta = {', '.join(f'{b:.0f}°' for b in DEFAULT_BETAS)}\n")
    header = (f"{'Scenario':<58}{'T_rad':>7}{'T_junc':>8}{'Margin':>8}"
              f"{'Max dt':>8}{'Area':>8}{'Emiss.':>11}")
    print(header)
    print(f"{'':<58}{'(°C)':>7}{'(°C)':>8}{'(K)':>8}{'(K)':>8}{'(m²)':>8}{'needed':>11}")
    print("-" * len(header))
    for label, a, track in standard_scenarios(base):
        r = scenario_row(label, a, track)
        print(f"{r['label']:<58}{r['radiator_temp_c']:>7.1f}{r['junction_temp_c']:>8.1f}"
              f"{r['margin_k']:>8.1f}{r['max_dt_k']:>8.1f}"
              f"{_fmt(r['breakeven_area_m2'], '.0f'):>8}{_fmt(r['required_emissivity'], '.2f'):>11}")
    print("\nMargin  = junction limit - (radiator temp + drop). Negative means too hot.")
    print("Max dt  = largest junction-to-radiator drop that still meets the limit.")
    print("Area    = radiator area (one face) that would just meet the limit.")
    print("Emiss.  = emissivity that would just meet the limit at the given area.\n")
    w = what_must_change(base, True)
    print("Baseline peak case, sun-tracking. To meet the junction limit, ANY ONE of these would do:")
    print(f"  - junction-to-radiator drop of {w['max_dt_k']:.1f} K or less "
          f"(model assumes {base.dt_junction_to_rad_k:.0f} K)")
    print(f"  - chips rated for a junction temperature of {w['min_junction_limit_c']:.1f} °C or more "
          f"(model assumes {base.t_junction_limit_c:.0f} °C)")
    print(f"  - radiator area of {_fmt(w['min_area_m2'], '.0f')} m² or more "
          f"(published: {base.rad_area_m2:.0f} m²)")
    if math.isinf(w["min_emissivity"]):
        print(f"  - (emissivity cannot fix it: even a perfect 1.00 is not enough; "
              f"model assumes {base.emissivity:.2f})")
    else:
        print(f"  - emissivity of {w['min_emissivity']:.2f} or more "
              f"(model assumes {base.emissivity:.2f})")
    print(f"  - heat load of {_fmt(w['max_load_w'] / 1e3, '.0f')} kW or less "
          f"(model assumes {base.power_w / 1e3:.0f} kW)\n")
    limit_min = peak_duration_limit_min(base, True)
    shown = "indefinitely" if math.isinf(limit_min) else f"about {limit_min:.0f} minutes"
    print(f"Peak duration: starting from average load, the GPUs can run at "
          f"{base.power_w / 1e3:.0f} kW {shown} before reaching the junction limit.\n")
    print("Baseline peak case, margin under different junction limits:")
    for lim, margin in junction_limit_table(base):
        print(f"  limit {lim:5.0f} °C -> margin {margin:+6.1f} K")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures(outdir="figures", base=None):
    """Save the two analysis figures as PNG files. Returns their paths."""
    import matplotlib
    matplotlib.use("Agg")  # draw to files, no window needed
    import matplotlib.pyplot as plt
    import numpy as np

    base = base or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    peak = base
    avg = base.with_overrides(power_w=base.avg_load_w)
    peak_label = f"Peak load, {base.power_w / 1e3:.0f} kW"
    avg_label = f"Average load, {base.avg_load_w / 1e3:.0f} kW"
    paths = []

    # Figure 1: how large a temperature drop can the design tolerate?
    eps_values = np.linspace(0.70, 1.00, 13)
    fig, ax = plt.subplots(figsize=(8, 5))
    for label, a, color in [(peak_label, peak, "#c0392b"),
                            (avg_label, avg, "#16a085")]:
        y = [max_tolerable_dt_k(a.with_overrides(emissivity=e)) for e in eps_values]
        ax.plot(eps_values, y, marker="o", markersize=4, linewidth=2.2, color=color,
                label=f"{label}, {a.rad_area_m2:.0f} m²")
    ax.axhline(base.dt_junction_to_rad_k, color="#7f8c8d", linestyle="--", linewidth=1.3,
               label=f"Placeholder drop assumed in model ({base.dt_junction_to_rad_k:.0f} K)")
    ax.set_xlabel("Radiator emissivity", fontsize=11, fontweight="bold")
    ax.set_ylabel("Largest tolerable junction-to-radiator drop (K)", fontsize=11, fontweight="bold")
    ax.set_title(f"What cooling-loop drop can the design tolerate?\n"
                 f"(junction limit {base.t_junction_limit_c:.0f} °C, sun-tracking radiator, "
                 f"worst-case beta)", fontsize=11, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=9)
    ax.text(0.99, 0.03, "Design works only where a line is above the dashed line",
            transform=ax.transAxes, ha="right", fontsize=8.5, style="italic")
    fig.tight_layout()
    path = outdir / "max_tolerable_drop.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    # Figure 2: radiator temperature versus radiator area
    areas = np.arange(60.0, 261.0, 10.0)
    fig, ax = plt.subplots(figsize=(8, 5))
    for label, a, color in [(peak_label, peak, "#c0392b"),
                            (avg_label, avg, "#16a085")]:
        y = [worst_case_radiator_temp_c(a.with_overrides(rad_area_m2=x)) for x in areas]
        ax.plot(areas, y, marker="o", markersize=4, linewidth=2.2, color=color, label=label)
    ax.axvline(base.rad_area_m2, color="#2c3e50", linestyle=":", linewidth=1.5)
    ax.text(base.rad_area_m2 + 2, ax.get_ylim()[1] - 3,
            f"Published\n{base.rad_area_m2:.0f} m²", fontsize=8.5, va="top")
    design_t = base.radiator_design_temp_c
    ax.axhline(design_t, color="#7f8c8d", linestyle="--", linewidth=1.3,
               label=f"Radiator temp that meets the limit with the placeholder drop "
                     f"({design_t:.0f} °C)")
    ax.axhline(45.0, color="#8e44ad", linestyle="-.", linewidth=1.3,
               label="45 °C: NVIDIA's validated rack coolant inlet (an inlet, not an average)")
    ax.set_xlabel("Radiator area, one face (m²); both faces radiate", fontsize=11, fontweight="bold")
    ax.set_ylabel("Worst-case radiator surface temperature (°C)", fontsize=11, fontweight="bold")
    ax.set_title("How big must the radiator be for a given operating temperature?\n"
                 "(sun-tracking radiator, emissivity "
                 f"{base.emissivity:.2f}, worst-case beta)", fontsize=11, fontweight="bold")
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=8.5)
    fig.tight_layout()
    path = outdir / "radiator_temp_vs_area.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)
    return paths


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind junction-temperature sensitivity analysis")
    parser.add_argument("--config", help="JSON file of assumption overrides for the baseline")
    parser.add_argument("--plot", action="store_true", help="also save figures")
    parser.add_argument("--outdir", default="figures", help="folder for figures (default: figures)")
    args = parser.parse_args(argv)

    try:
        base = Assumptions.from_json(args.config) if args.config else Assumptions()
    except (KeyError, ValueError, FileNotFoundError) as err:
        raise SystemExit(f"Problem with assumptions: {err}")

    print_report(base)
    if args.plot:
        for path in make_figures(args.outdir, base):
            print(f"Saved {path}")


if __name__ == "__main__":
    main()
