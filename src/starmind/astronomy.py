# -*- coding: utf-8 -*-
"""
Astronomy impact of the StarMind constellation: brightness and sky counts.

The questions
-------------
1. BRIGHTNESS. How bright is one AI1 satellite compared with the limits
   astronomers use (magnitude 6 is visible to the unaided eye; magnitude 7 is
   the limit recommended to protect professional work)? How much darker would
   it have to be to meet those limits?
2. SKY COUNTS. How many sunlit satellites would be above the horizon at an
   observatory during twilight and night, and how many would be brighter than
   those limits?
3. STREAKS. How likely is a telescope exposure to catch a streak?

How it works (first pass: scaling and geometry, not an optical simulation)
-------------------------------------------------------------------------
- Brightness is SCALED from measurements of real satellites. Astronomers have
  measured the brightness of Starlink satellites of known surface area, which
  gives a brightness per square metre of surface. Multiplying by AI1's surface
  area (array plus radiator) estimates AI1, with no guesses about mirror-like
  glints. The calibration choices bracket what is possible: Starlink Mini
  (strong brightness mitigation), Starlink V1 (none) and BlueWalker 3 (a very
  bright large array).
- Sky counts use a Monte Carlo model: thousands of random satellite positions
  per shell, drawn from realistic orbit planes (the inclination of each shell,
  and dawn-dusk planes for the sun-synchronous ones), tested for being above
  the observer's horizon and out of Earth's shadow.
- Streaks per exposure combine the sky density with satellite angular speed.

Everything adjustable lives in assumptions.py. Run it with:
    python -m starmind.astronomy             # print the report
    python -m starmind.astronomy --plot      # also save figures to figures/
"""

import argparse
import math
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind.debris import SHELLS, satellites_per_shell
from starmind.power import array_area_m2
from starmind.thermal import MU_EARTH, R_EARTH_M

R_EARTH_KM = R_EARTH_M / 1e3
NAKED_EYE_MAG = 6.0     # brighter than this is visible to the unaided eye [R32]
IAU_LIMIT_MAG = 7.0     # brighter than this affects professional research [R32][R35]
RUBIN_FOV_DEG = 3.5     # diameter of the LSST camera field of view [R34]
RUBIN_EXPOSURE_S = 15.0 # one LSST exposure (typically two 15 s or one 30 s)


# ---------------------------------------------------------------------------
# Brightness calibration from measured satellites
# ---------------------------------------------------------------------------
def normalized_magnitude(mag_at_1000km, surface_area_m2):
    """Magnitude one square metre of surface would have at 1,000 km.

    A bigger number is fainter. Brightness adds up with area, so a satellite of
    area A is 2.5 log10(A) magnitudes brighter than one square metre of the
    same surface.
    """
    return mag_at_1000km + 2.5 * math.log10(surface_area_m2)


# Measured calibrations. Larger = fainter per square metre.
STARLINK_MINI = normalized_magnitude(7.22, 116.0)          # mitigated [R31][R32]
STARLINK_V1 = normalized_magnitude(5.89, 26.32)            # unmitigated [R31][R32]
# BlueWalker 3 is 143 times brighter per area than the Mini in [R30]'s table,
# which used a Mini magnitude of 7.87 at 1,000 km.
BLUEWALKER_3 = normalized_magnitude(7.87, 116.0) - 2.5 * math.log10(1.0 / 0.007)

CALIBRATIONS = (
    ("Starlink Mini-like (brightness mitigation)", STARLINK_MINI),
    ("Starlink V1-like (no mitigation)", STARLINK_V1),
    ("BlueWalker 3-like (very bright large array)", BLUEWALKER_3),
)


def reflecting_area_m2(a):
    """One-face surface area of array plus radiator (the same convention
    Starlink areas use: sum of the faces of each panel counted once)."""
    return array_area_m2(a) + a.rad_area_m2


def magnitude_at_1000km(a, per_area=None):
    """AI1's magnitude at 1,000 km for a given per-area calibration."""
    per_area = a.per_area_magnitude if per_area is None else per_area
    return per_area - 2.5 * math.log10(reflecting_area_m2(a))


def apparent_magnitude(mag_1000km, range_km):
    """Apparent magnitude at a range, using the inverse-square law."""
    return mag_1000km + 5.0 * np.log10(np.asarray(range_km, dtype=float) / 1000.0)


def zenith_magnitude(a, per_area=None, altitude_km=None):
    """Apparent magnitude of one AI1 directly overhead."""
    altitude_km = a.altitude_km if altitude_km is None else altitude_km
    return float(apparent_magnitude(magnitude_at_1000km(a, per_area), altitude_km))


def per_area_magnitude_needed(a, target_mag=IAU_LIMIT_MAG, altitude_km=None):
    """Per-area magnitude AI1 would need so that it appears at the target
    magnitude directly overhead."""
    altitude_km = a.altitude_km if altitude_km is None else altitude_km
    return (target_mag - 5.0 * math.log10(altitude_km / 1000.0)
            + 2.5 * math.log10(reflecting_area_m2(a)))


def dimming_factor(reference_per_area, needed_per_area):
    """How many times fainter per unit area than the reference the satellite must be."""
    return 10.0 ** (0.4 * (needed_per_area - reference_per_area))


def brightness_table(a):
    """One row per calibration: magnitudes and what it would take to meet limits."""
    rows = []
    needed7 = per_area_magnitude_needed(a, IAU_LIMIT_MAG)
    needed6 = per_area_magnitude_needed(a, NAKED_EYE_MAG)
    for label, per_area in CALIBRATIONS:
        zen = zenith_magnitude(a, per_area)
        rows.append({
            "label": label,
            "per_area": per_area,
            "mag_1000km": magnitude_at_1000km(a, per_area),
            "zenith_mag": zen,
            "times_brighter_than_limit7": 10.0 ** (0.4 * (IAU_LIMIT_MAG - zen)),
            "dimming_needed_for_7": max(1.0, dimming_factor(per_area, needed7)),
            "dimming_needed_for_6": max(1.0, dimming_factor(per_area, needed6)),
        })
    return rows


# ---------------------------------------------------------------------------
# Sky geometry (Monte Carlo)
# ---------------------------------------------------------------------------
def _satellite_samples(shell, a, n, rng):
    """Random satellite positions (km) and velocity directions in an inertial
    frame whose +x axis points at the Sun (equinox simplification).

    Inclined shells: orbit planes spread uniformly in right ascension.
    Sun-synchronous shells: planes at the assumed local time (ltan_hours) with
    the assumed spread (sso_ltan_spread_hours).
    """
    r = R_EARTH_KM + shell.mid_km
    inc = math.radians(shell.inclination_deg)
    u = rng.uniform(0.0, 2.0 * math.pi, n)
    if shell.sun_synchronous:
        spread = a.sso_ltan_spread_hours
        ltan = a.ltan_hours + rng.uniform(-0.5 * spread, 0.5 * spread, n)
        raan = np.radians((ltan - 12.0) * 15.0)
    else:
        raan = rng.uniform(0.0, 2.0 * math.pi, n)
    cu, su = np.cos(u), np.sin(u)
    co, so = np.cos(raan), np.sin(raan)
    ci, si = math.cos(inc), math.sin(inc)
    pos = r * np.column_stack((co * cu - so * ci * su,
                               so * cu + co * ci * su,
                               si * su))
    vdir = np.column_stack((-co * su - so * ci * cu,
                            -so * su + co * ci * cu,
                            si * cu))
    speed = math.sqrt(MU_EARTH / (r * 1e3)) / 1e3           # km/s
    return pos, vdir * speed


def _observer_position(depression_deg, latitude_deg):
    """Observer position (km) when the Sun is depression_deg below the horizon.

    Sun at +x on the equator (equinox). Sun elevation = cos(lat) cos(H), so the
    hour angle H follows; the evening side is used (the morning side mirrors it
    for symmetric orbit layouts). Returns None if the Sun never gets that low
    at this latitude.
    """
    lat = math.radians(latitude_deg)
    c = -math.sin(math.radians(depression_deg)) / max(math.cos(lat), 1e-9)
    if abs(c) > 1.0:
        return None
    h = math.acos(c)
    return R_EARTH_KM * np.array([math.cos(lat) * math.cos(h),
                                  math.cos(lat) * math.sin(h),
                                  math.sin(lat)])


def sunlit_mask(positions_km):
    """True where a position is in sunlight (outside Earth's cylindrical shadow).
    The Sun is along +x."""
    behind = positions_km[:, 0] < 0.0
    off_axis = np.hypot(positions_km[:, 1], positions_km[:, 2])
    return ~(behind & (off_axis < R_EARTH_KM))


def visible_sample(positions_km, velocities, observer_km, min_elevation_deg, sunlit_only=True):
    """Test samples for visibility from an observer.

    Returns a dict of arrays for the satellites that are above the elevation
    limit (and sunlit if requested): range (km), elevation (deg), angular speed
    (rad/s).
    """
    up = observer_km / np.linalg.norm(observer_km)
    rel = positions_km - observer_km
    rng_km = np.linalg.norm(rel, axis=1)
    sin_el = rel @ up / rng_km
    ok = sin_el >= math.sin(math.radians(min_elevation_deg))
    if sunlit_only:
        ok &= sunlit_mask(positions_km)
    los = rel[ok] / rng_km[ok, None]
    v = velocities[ok]
    v_perp = v - (np.sum(v * los, axis=1, keepdims=True)) * los
    omega = np.linalg.norm(v_perp, axis=1) / rng_km[ok]
    return {
        "range_km": rng_km[ok],
        "elevation_deg": np.degrees(np.arcsin(np.clip(sin_el[ok], -1, 1))),
        "omega_rad_s": omega,
        "n_total": len(positions_km),
    }


def sky_counts(a, depression_deg, latitude_deg=None, min_elevation_deg=None,
               per_area=None, n_samples=100_000, seed=1):
    """Satellites above the horizon, sunlit, and bright enough, per shell.

    Returns a dictionary with per-shell results and totals. Counts are numbers
    of satellites in the sky of one observer at one instant.
    """
    latitude_deg = a.observer_latitude_deg if latitude_deg is None else latitude_deg
    min_elevation_deg = a.observer_min_elevation_deg if min_elevation_deg is None else min_elevation_deg
    observer = _observer_position(depression_deg, latitude_deg)
    m1000 = magnitude_at_1000km(a, per_area)
    n_shell = satellites_per_shell(a)
    out = {"depression_deg": depression_deg, "possible": observer is not None, "shells": []}
    total = {"sunlit": 0.0, "bright6": 0.0, "bright7": 0.0}
    for k, shell in enumerate(SHELLS):
        rng = np.random.default_rng(seed + 1000 * k)
        entry = {"shell": shell, "sunlit": 0.0, "bright6": 0.0, "bright7": 0.0}
        if observer is not None:
            pos, vel = _satellite_samples(shell, a, n_samples, rng)
            vis = visible_sample(pos, vel, observer, min_elevation_deg)
            mags = (apparent_magnitude(m1000, vis["range_km"])
                    + rng.normal(0.0, a.brightness_scatter_mag, len(vis["range_km"])))
            scale = n_shell / n_samples
            entry["sunlit"] = len(mags) * scale
            entry["bright6"] = float(np.sum(mags < NAKED_EYE_MAG)) * scale
            entry["bright7"] = float(np.sum(mags < IAU_LIMIT_MAG)) * scale
        for key in total:
            total[key] += entry[key]
        out["shells"].append(entry)
    out.update({f"total_{k}": v for k, v in total.items()})
    return out


def streaks_per_exposure(a, depression_deg, latitude_deg=None, fov_deg=RUBIN_FOV_DEG,
                         exposure_s=RUBIN_EXPOSURE_S, per_area=None,
                         magnitude_limit=None, n_samples=100_000, seed=1):
    """Expected number of satellite streaks in one exposure of a wide-field camera.

    The sky density of sunlit satellites above the minimum elevation is spread
    over that part of the sky. A satellite leaves a streak if its track crosses
    the field of view during the exposure: the field's area plus the area swept
    out (field width x angular distance travelled).

    magnitude_limit: count only satellites brighter than this (None = all sunlit).
    Returns a dictionary including the probability of at least one streak.
    """
    latitude_deg = a.observer_latitude_deg if latitude_deg is None else latitude_deg
    e_min = a.observer_min_elevation_deg
    observer = _observer_position(depression_deg, latitude_deg)
    if observer is None:
        return {"expected": 0.0, "probability": 0.0, "sky_density_per_deg2": 0.0}
    m1000 = magnitude_at_1000km(a, per_area)
    n_shell = satellites_per_shell(a)
    solid_angle_deg2 = 2.0 * math.pi * (1.0 - math.sin(math.radians(e_min))) * (180.0 / math.pi) ** 2
    fov_area = math.pi * (fov_deg / 2.0) ** 2
    expected = 0.0
    density_total = 0.0
    for k, shell in enumerate(SHELLS):
        rng = np.random.default_rng(seed + 1000 * k)
        pos, vel = _satellite_samples(shell, a, n_samples, rng)
        vis = visible_sample(pos, vel, observer, e_min)
        if len(vis["range_km"]) == 0:
            continue
        keep = np.ones(len(vis["range_km"]), dtype=bool)
        if magnitude_limit is not None:
            mags = (apparent_magnitude(m1000, vis["range_km"])
                    + rng.normal(0.0, a.brightness_scatter_mag, len(vis["range_km"])))
            keep = mags < magnitude_limit
        omega_deg_s = np.degrees(vis["omega_rad_s"][keep])
        scale = n_shell / n_samples / solid_angle_deg2          # satellites per deg^2 per sample
        swept = fov_deg * omega_deg_s * exposure_s
        expected += float(np.sum(fov_area + swept)) * scale
        density_total += float(np.sum(keep)) * scale
    return {"expected": expected, "probability": 1.0 - math.exp(-expected),
            "sky_density_per_deg2": density_total}


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def print_report(a=None):
    a = a or Assumptions()
    area = reflecting_area_m2(a)
    print(f"Astronomy analysis: {a.constellation_size:,.0f} satellites, reflecting surface "
          f"{area:.0f} m² each (array {array_area_m2(a):.0f} + radiator {a.rad_area_m2:.0f}), "
          f"first shell at {a.altitude_km:.0f} km\n")

    print("HOW BRIGHT IS ONE SATELLITE (directly overhead, "
          f"{a.altitude_km:.0f} km)")
    print("  Scaled from measured Starlink brightness per square metre; magnitudes: smaller = brighter")
    print(f"  {'Calibration':<46}{'At 1,000 km':>12}{'Overhead':>10}{'vs mag 7':>11}{'Dimming for 7':>15}{'for 6':>9}")
    for r in brightness_table(a):
        print(f"  {r['label']:<46}{r['mag_1000km']:>12.2f}{r['zenith_mag']:>10.2f}"
              f"{r['times_brighter_than_limit7']:>10.0f}x{r['dimming_needed_for_7']:>14.0f}x"
              f"{r['dimming_needed_for_6']:>8.0f}x")
    print(f"  (For reference, measured Starlink Mini averages magnitude 6.36 and Starlink V1 5.05 at 550 km [R31].)")
    print(f"  Assumed calibration for the counts below: {a.per_area_magnitude:.2f} per m² "
          f"-> magnitude {zenith_magnitude(a):.2f} overhead\n")

    print(f"SATELLITES IN THE SKY of an observer at {a.observer_latitude_deg:.1f}° latitude, "
          f"above {a.observer_min_elevation_deg:.0f}° elevation, sunlit (one instant)")
    print(f"  {'Sun below horizon':<20}{'Sunlit':>9}{'Mag <6':>9}{'Mag <7':>9}   (naked-eye and IAU-limit counts)")
    for dep in (6, 12, 18, 24, 30, 40):
        r = sky_counts(a, dep)
        label = f"{dep}° ({'civil' if dep == 6 else 'nautical' if dep == 12 else 'astronomical' if dep == 18 else 'night'})"
        if not r["possible"]:
            print(f"  {label:<20}{'sun never gets this low here':>27}")
            continue
        print(f"  {label:<20}{r['total_sunlit']:>9,.0f}{r['total_bright6']:>9,.0f}{r['total_bright7']:>9,.0f}")
    r18 = sky_counts(a, 18)
    print(f"  At 18° (end of astronomical twilight), by shell:")
    for entry in r18["shells"]:
        print(f"    {entry['shell'].name:<14}{'SSO' if entry['shell'].sun_synchronous else 'inclined':<10}"
              f"{entry['sunlit']:>8,.0f} sunlit{entry['bright7']:>8,.0f} brighter than 7")
    print()

    print("SAME COUNT AT DIFFERENT OBSERVATORY LATITUDES (end of astronomical twilight, 18°)")
    print(f"  {'Latitude':<28}{'Sunlit':>9}{'Mag <7':>9}")
    for label, lat in (("Rubin / Chile (-30°)", a.observer_latitude_deg), ("Hawaii (20° N)", 20.0),
                       ("Arizona (32° N)", 32.0), ("Central Europe (50° N)", 50.0)):
        r = sky_counts(a, 18, latitude_deg=lat)
        print(f"  {label:<28}{r['total_sunlit']:>9,.0f}{r['total_bright7']:>9,.0f}")
    spread = sky_counts(a.with_overrides(sso_ltan_spread_hours=12.0), 18)
    print(f"  If the sun-synchronous planes were spread over all local times instead of dawn-dusk, "
          f"the count at 18° would be {spread['total_sunlit']:,.0f} sunlit "
          f"({spread['total_bright7']:,.0f} brighter than 7)\n")

    print(f"STREAKS PER {RUBIN_EXPOSURE_S:.0f} s EXPOSURE with a {RUBIN_FOV_DEG}° field of view (Rubin-like)")
    print(f"  {'Sun below horizon':<20}{'All sunlit':>14}{'P(at least 1)':>16}{'Brighter than 7':>18}{'P(at least 1)':>16}")
    for dep in (12, 18, 30, 40, 50):
        all_ = streaks_per_exposure(a, dep)
        bright = streaks_per_exposure(a, dep, magnitude_limit=IAU_LIMIT_MAG)
        print(f"  {dep:>2}°{'':<17}{all_['expected']:>14.2f}{all_['probability']:>15.0%}"
              f"{bright['expected']:>18.2f}{bright['probability']:>15.0%}")
    print("  (Rubin-team simulation: up to 80% of pointings contain a streak on some nights [R33].)")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures(outdir="figures", a=None):
    """Save the two astronomy figures. Returns their paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []

    # Figure 1: how bright is one satellite?
    rows = brightness_table(a)
    labels = ["AI1 if like\nStarlink Mini", "AI1 if like\nStarlink V1", "AI1 if like\nBlueWalker 3",
              "Starlink Mini\n(measured, 550 km)", "Starlink V1\n(measured, 550 km)"]
    values = [r["zenith_mag"] for r in rows] + [6.36, 5.05]
    colors = ["#c0392b", "#c0392b", "#c0392b", "#7f8c8d", "#7f8c8d"]
    fig, ax = plt.subplots(figsize=(8.8, 5.6))
    xs = np.arange(len(labels))
    ax.vlines(xs, IAU_LIMIT_MAG, values, colors=colors, linewidth=6, alpha=0.55)
    ax.scatter(xs, values, s=160, color=colors, zorder=3)
    for x, v in zip(xs, values):
        ax.text(x + 0.12, v, f"{v:.1f}", va="center", fontsize=11, fontweight="bold")
    ax.axhline(NAKED_EYE_MAG, color="#16a085", linestyle="--", linewidth=1.8,
               label="Magnitude 6: visible to the unaided eye")
    ax.axhline(IAU_LIMIT_MAG, color="#8e44ad", linestyle="-.", linewidth=1.8,
               label="Magnitude 7: limit recommended for professional astronomy")
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.6, len(labels) - 0.3)
    ax.set_ylim(8, -3)                       # inverted: brighter is up
    ax.set_ylabel("Apparent magnitude, directly overhead (brighter is up)", fontsize=10.5, fontweight="bold")
    ax.set_title(f"How bright would one AI1 look? ({reflecting_area_m2(a):.0f} m² of surface, "
                 f"{a.altitude_km:.0f} km)\nStem length = how far past the professional limit", fontsize=11.5,
                 fontweight="bold")
    ax.grid(True, axis="y", linestyle="--", alpha=0.35)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=9)
    fig.tight_layout()
    path = outdir / "astronomy_brightness.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)

    # Figure 2: satellites in the sky versus how dark the sky is
    depressions = [6, 9, 12, 15, 18, 21, 24, 28, 32, 36, 40, 45]
    fig, ax = plt.subplots(figsize=(8.8, 5.4))
    for spread, style, label in ((0.0, "-", "Planes at dawn-dusk"),
                                 (12.0, "--", "Planes spread over all local times")):
        case = a.with_overrides(sso_ltan_spread_hours=spread)
        sunlit, b6, b7 = [], [], []
        for d in depressions:
            r = sky_counts(case, d, n_samples=60_000)
            sunlit.append(r["total_sunlit"])
            b6.append(r["total_bright6"])
            b7.append(r["total_bright7"])
        sunlit, b6, b7 = ([v if v > 0 else np.nan for v in series] for series in (sunlit, b6, b7))
        ax.plot(depressions, sunlit, style, color="#2c3e50", linewidth=2.2,
                label=f"Sunlit above {a.observer_min_elevation_deg:.0f}° ({label})")
        ax.plot(depressions, b7, style, color="#c0392b", linewidth=2.2,
                label=f"Brighter than magnitude 7 ({label})")
        ax.plot(depressions, b6, style, color="#16a085", linewidth=2.2,
                label=f"Naked-eye, brighter than 6 ({label})")
    ax.axvline(18, color="#7f8c8d", linestyle=":", linewidth=1.3)
    ax.text(18.4, ax.get_ylim()[1] * 0.93, "end of astronomical\ntwilight", fontsize=8, va="top")
    ax.set_yscale("log")
    ax.set_xlabel("How far the Sun is below the horizon (degrees)", fontsize=11, fontweight="bold")
    ax.set_ylabel("Satellites in one observer's sky (log scale)", fontsize=11, fontweight="bold")
    ax.set_title(f"How many AI1 satellites would be overhead? ({a.observer_latitude_deg:.0f}° latitude)\n"
                 f"(brightness: {a.per_area_magnitude:.1f} per m², like Starlink Mini)", fontsize=11, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.3)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), fontsize=8, ncol=2)
    fig.tight_layout()
    path = outdir / "astronomy_sky_counts.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    paths.append(path)
    return paths


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind astronomy impact analysis")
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
