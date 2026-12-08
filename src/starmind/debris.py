# -*- coding: utf-8 -*-
"""
Debris and collision-risk analysis for the StarMind constellation.

The questions
-------------
1. DECAY. If a satellite fails and cannot dispose of itself, how long does it
   take to fall out of orbit in each of the six FCC-authorized shells? Does that
   meet the FCC five-year rule? (It depends heavily on the dead satellite's
   attitude: tumbling, or staying sun-pointing with its arrays edge-on.)
2. DERELICTS. With a realistic failure rate, how many dead satellites (and how
   many tonnes) accumulate in each shell over the license term?
3. COLLISIONS. How often is a satellite hit by background debris, and how often
   would dead satellites hit working ones or each other? What happens in one
   collision?

How it works (first pass: order-of-magnitude, not a tracking tool)
------------------------------------------------------------------
- Decay: integrate the drag-driven shrinking of a circular orbit through an
  atmosphere table generated from the NRLMSIS model (src/starmind/data).
- Collisions: the "gas model". Objects are treated as molecules in a gas, so
  the encounter rate is  density x cross-section x relative speed.
- Fragments: the NASA Standard Breakup Model.
- Background debris comes from ESA's population figures; failure and avoidance
  rates come from SpaceX's own Starlink reports.

Everything adjustable lives in assumptions.py. Run it with:
    python -m starmind.debris             # print the report
    python -m starmind.debris --plot      # also save figures to figures/
"""

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind.power import array_area_m2
from starmind.thermal import MU_EARTH, R_EARTH_M

SECONDS_PER_YEAR = 365.25 * 86400.0
SOLAR_LEVELS = ("low", "moderate", "high")
ATTITUDES = ("tumbling", "edge_on", "broadside")

# Mass of everything now in low Earth orbit, tonnes (ESA Space Environment
# Report 2026, Table 3.3, row LEO). Used for scale. [R25]
ESA_LEO_MASS_TONNES = 8749.9
# Catalogued objects in LEO at the end of 2025 (same report, Table 3.1). [R25]
ESA_LEO_CATALOGUED_OBJECTS = 25060
FCC_DISPOSAL_LIMIT_YEARS = 5.0         # post-mission lifetime limit [R25][R26]
ESA_DISPOSAL_COLLISION_LIMIT = 1e-3    # max collision probability with >1 cm objects during disposal [R25]
CATASTROPHIC_ENERGY_J_PER_KG = 40e3    # NASA Standard Breakup Model, 40 J/g [R28]
ALUMINUM_DENSITY_KG_M3 = 2800.0


# ---------------------------------------------------------------------------
# The six FCC-authorized shells
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Shell:
    """One authorized orbital shell (nominal altitudes from the FCC order header)."""
    name: str
    alt_min_km: float
    alt_max_km: float
    inclination: str
    sun_synchronous: bool
    debris_plan_accepted: bool   # the FCC accepted the debris plan below 600 km only

    @property
    def mid_km(self):
        return 0.5 * (self.alt_min_km + self.alt_max_km)
    
    @property
    def inclination_deg(self) -> float:
        val = str(self.inclination).split("(")[0].replace("°", "").strip()
        if "-" in val:
            lo, hi = val.split("-")
            return 0.5 * (float(lo) + float(hi))
        return float(val)


# Source: FCC Order DA 26-1273 as reported in [R27]. Plan acceptance: [R26].
SHELLS = (
    Shell("550-568 km", 550, 568, "26-32°", False, True),
    Shell("565-585 km", 565, 585, "97.7° (SSO)", True, True),
    Shell("686-718 km", 686, 718, "30°", False, False),
    Shell("707-744 km", 707, 744, "97.2° (SSO)", True, False),
    Shell("946-978 km", 946, 978, "30°", False, False),
    Shell("967-1,002 km", 967, 1002, "99.4° (SSO)", True, False),
)


# ---------------------------------------------------------------------------
# Atmosphere
# ---------------------------------------------------------------------------
_TABLE = None


def _load_density_table():
    """Read the NRLMSIS density table shipped with the package."""
    global _TABLE
    if _TABLE is None:
        path = Path(__file__).parent / "data" / "atmosphere_density.csv"
        with open(path, "r", encoding="utf-8") as fh:
            lines = [line for line in fh if not line.startswith("#")]
        rows = list(csv.DictReader(lines))
        altitude = np.array([float(r["altitude_km"]) for r in rows])
        density = {lvl: np.log([float(r[f"density_{lvl}_kg_m3"]) for r in rows])
                   for lvl in SOLAR_LEVELS}
        _TABLE = (altitude, density)
    return _TABLE


def density_kg_m3(altitude_km, level="moderate"):
    """Atmospheric mass density (kg/m^3) at an altitude, for a solar activity level.

    level is 'low', 'moderate' or 'high' (F10.7 of 70, 150, 220). Interpolates
    the table in log-density; only valid between 150 and 1,100 km.
    """
    if level not in SOLAR_LEVELS:
        raise ValueError(f"level must be one of {SOLAR_LEVELS}")
    altitude, log_density = _load_density_table()
    alt = np.asarray(altitude_km, dtype=float)
    if alt.min() < altitude[0] or alt.max() > altitude[-1]:
        raise ValueError(f"altitude must be between {altitude[0]:.0f} and {altitude[-1]:.0f} km")
    return np.exp(np.interp(alt, altitude, log_density[level]))


# ---------------------------------------------------------------------------
# Satellite geometry
# ---------------------------------------------------------------------------
def attitude_areas_m2(a):
    """Cross-section (m^2) a dead satellite presents to the air stream.

    tumbling  : average over random orientations. For a flat body the mean
                projected area is a quarter of the total surface: both faces of
                the array and radiator, divided by four.
    edge_on   : stays sun-pointing in a dawn-dusk orbit, arrays edge-on.
    broadside : worst case, arrays and radiator facing the air stream.
    """
    face_area = array_area_m2(a) + a.rad_area_m2
    return {
        "tumbling": face_area / 2.0,
        "edge_on": a.min_drag_area_m2,
        "broadside": face_area,
    }


def operating_cross_section_m2(a):
    """Average cross-section of a working satellite seen from random directions
    (debris arrives from all directions even though the arrays face the Sun)."""
    return attitude_areas_m2(a)["tumbling"]


# ---------------------------------------------------------------------------
# Orbital decay
# ---------------------------------------------------------------------------
def decay_time_years_ballistic(altitude_km, area_to_mass, drag_coefficient=2.2,
                               level="moderate", end_km=200.0, step_km=1.0):
    """Years for a circular orbit to decay from altitude_km to end_km.

    For a circular orbit, drag lowers the altitude at the rate
        dh/dt = rho * Cd * (A/m) * sqrt(mu * r)
    so the time to fall is the sum of dh divided by that rate. Solar activity is
    held constant at the chosen level; real lifetimes follow the 11-year cycle,
    so treat 'low' (longest) and 'high' (shortest) as bounds.
    """
    if altitude_km <= end_km:
        return 0.0
    edges = np.arange(end_km, altitude_km, step_km)
    mids = edges + 0.5 * step_km
    # The last cell may be shorter than step_km
    widths = np.minimum(step_km, altitude_km - edges)
    mids = edges + 0.5 * widths
    rho = density_kg_m3(mids, level)
    r_m = (R_EARTH_M / 1e3 + mids) * 1e3
    rate_m_s = rho * drag_coefficient * area_to_mass * np.sqrt(MU_EARTH * r_m)
    seconds = (widths * 1e3 / rate_m_s).sum()
    return float(seconds / SECONDS_PER_YEAR)


def decay_time_years(altitude_km, area_m2, a, level="moderate"):
    """Decay time for a satellite of area_m2 and the assumed mass and drag."""
    return decay_time_years_ballistic(altitude_km, area_m2 / a.satellite_mass_kg,
                                      a.drag_coefficient, level)


def max_altitude_for_lifetime_km(years, area_m2, a, level="moderate",
                                 lo_km=250.0, hi_km=1100.0):
    """Highest starting altitude from which the satellite decays within `years`."""
    if decay_time_years(hi_km, area_m2, a, level) <= years:
        return hi_km
    if decay_time_years(lo_km, area_m2, a, level) > years:
        return lo_km
    lo, hi = lo_km, hi_km
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if decay_time_years(mid, area_m2, a, level) <= years:
            lo = mid
        else:
            hi = mid
    return lo


def starlink_check(level="moderate"):
    """Model decay time for the Starlink Gen 2 example in SpaceX's FCC report:
    area-to-mass 0.075 m^2/kg, 462 km, reported as 0.81 years [R23]."""
    return decay_time_years_ballistic(462.0, 0.075, 2.2, level)


def disposal_collision_probability(a, shell, attitude="tumbling", level="moderate"):
    """Chance that a failed satellite is hit by an object over 1 cm while it
    decays. ESA's disposal standard limits this to 1e-3 [R25].

    Uses the average LEO density of objects over 1 cm (assumptions), which ESA
    shows is uneven with altitude, so treat the result as order-of-magnitude.
    """
    area = attitude_areas_m2(a)[attitude]
    sigma = pair_cross_section_km2(area, math.pi * 0.005**2)
    rate = encounter_rate_per_year(a.background_density_1cm_per_km3, sigma, a.relative_velocity_km_s)
    tau = decay_time_years(shell.mid_km, area, a, level)
    return 1.0 - math.exp(-rate * tau)


def shell_decay_table(a):
    """Decay time for a failed satellite in each shell and attitude.

    Starts from the middle of the shell. Returns a list of dictionaries.
    """
    areas = attitude_areas_m2(a)
    rows = []
    for shell in SHELLS:
        for attitude in ATTITUDES:
            years = {lvl: decay_time_years(shell.mid_km, areas[attitude], a, lvl)
                     for lvl in SOLAR_LEVELS}
            rows.append({
                "shell": shell, "attitude": attitude, "area_m2": areas[attitude],
                "years": years,
                "meets_5yr_moderate": years["moderate"] <= FCC_DISPOSAL_LIMIT_YEARS,
                "meets_5yr_all": years["low"] <= FCC_DISPOSAL_LIMIT_YEARS,
                "hit_probability": disposal_collision_probability(a, shell, attitude, "moderate"),
            })
    return rows


# ---------------------------------------------------------------------------
# Populations and densities
# ---------------------------------------------------------------------------
def satellites_per_shell(a):
    """Equal split of the constellation across the six shells (not published)."""
    return a.constellation_size / len(SHELLS)


def shell_volume_km3(altitude_km, thickness_km):
    return 4.0 * math.pi * (R_EARTH_M / 1e3 + altitude_km) ** 2 * thickness_km


def spatial_density_per_km3(count, altitude_km, thickness_km):
    return count / shell_volume_km3(altitude_km, thickness_km)


def derelict_inventory(a, shell, attitude="tumbling", level="moderate", years=None):
    """Dead satellites accumulating in one shell.

    Failures per year = satellites in shell x failure rate. Each dead satellite
    stays until it decays (its decay time), so after t years the count is
    failures x min(t, decay time).
    """
    years = a.license_years if years is None else years
    n_shell = satellites_per_shell(a)
    failures_per_year = n_shell * a.failure_rate_per_year
    area = attitude_areas_m2(a)[attitude]
    tau = decay_time_years(shell.mid_km, area, a, level)
    count = failures_per_year * min(years, tau)
    return {
        "failures_per_year": failures_per_year,
        "decay_years": tau,
        "count": count,
        "steady_state": failures_per_year * tau,
        "mass_tonnes": count * a.satellite_mass_kg / 1e3,
        "area_m2": area,
    }


# ---------------------------------------------------------------------------
# Collision rates (gas model)
# ---------------------------------------------------------------------------
def pair_cross_section_km2(area1_m2, area2_m2):
    """Collision cross-section of two bodies with the given projected areas,
    treating each as a disc: (sqrt(A1) + sqrt(A2))^2, in km^2."""
    return (math.sqrt(area1_m2) + math.sqrt(area2_m2)) ** 2 / 1e6


def encounter_rate_per_year(density_per_km3, cross_section_km2, speed_km_s):
    """Gas-model rate: density x cross-section x speed (events per year)."""
    return density_per_km3 * cross_section_km2 * speed_km_s * SECONDS_PER_YEAR


def shell_collision_risk(a, shell, attitude="tumbling", level="moderate"):
    """Collision and loss rates for one shell. Returns a dictionary."""
    thickness = a.shell_thickness_km
    n_shell = satellites_per_shell(a)
    v = a.relative_velocity_km_s
    alt = shell.mid_km
    volume = shell_volume_km3(alt, thickness)
    n_active = n_shell / volume
    area_op = operating_cross_section_m2(a)
    debris10_area = math.pi * 0.05**2                    # a 10 cm object
    debris1_area = math.pi * 0.005**2                    # a 1 cm object
    sigma10 = pair_cross_section_km2(area_op, debris10_area)
    sigma1 = pair_cross_section_km2(area_op, debris1_area)

    # Background debris. Objects over 10 cm are tracked, so they can be avoided;
    # objects of 1 to 10 cm cannot.
    hits_10cm = encounter_rate_per_year(a.background_density_10cm_per_km3, sigma10, v)
    small_density = max(0.0, a.background_density_1cm_per_km3 - a.background_density_10cm_per_km3)
    hits_1_10cm = encounter_rate_per_year(small_density, sigma1, v)
    lost_10cm = hits_10cm * (1.0 - a.avoidance_success)
    lost_small = hits_1_10cm * a.lethal_fraction_small_hits
    loss_per_sat_year = lost_10cm + lost_small

    # Dead satellites in this shell
    inv = derelict_inventory(a, shell, attitude, level)
    n_derelict = inv["count"]
    derelict_density = n_derelict / volume
    sigma_dd = pair_cross_section_km2(inv["area_m2"], inv["area_m2"])
    sigma_da = pair_cross_section_km2(inv["area_m2"], area_op)
    derelict_hits_active_per_derelict = encounter_rate_per_year(n_active, sigma_da, v)
    derelict_vs_active = n_derelict * derelict_hits_active_per_derelict * (1.0 - a.avoidance_success)
    derelict_vs_derelict = 0.5 * n_derelict * encounter_rate_per_year(derelict_density, sigma_dd, v)

    # Reference: what would happen among working satellites with no coordination
    sigma_aa = pair_cross_section_km2(area_op, area_op)
    uncoordinated_per_sat = encounter_rate_per_year(n_active, sigma_aa, v)

    return {
        "n_satellites": n_shell,
        "density_per_km3": n_active,
        "density_vs_background": n_active / a.background_density_10cm_per_km3,
        "hits_10cm_per_sat_year": hits_10cm,
        "hits_1_10cm_per_sat_year": hits_1_10cm,
        "loss_per_sat_year": loss_per_sat_year,
        "loss_from_10cm_per_sat_year": lost_10cm,
        "loss_from_small_per_sat_year": lost_small,
        "satellites_lost_per_year": loss_per_sat_year * n_shell,
        "catastrophic_trackable_per_year": lost_10cm * n_shell,
        "mean_lifetime_collision_prob": loss_per_sat_year * a.design_life_years,
        "n_derelict": n_derelict,
        "derelict_vs_active_per_year": derelict_vs_active,
        "derelict_vs_derelict_per_year": derelict_vs_derelict,
        "uncoordinated_encounters_per_sat_year": uncoordinated_per_sat,
    }


def required_avoidance_success(a, shell, target_collisions_per_year, attitude="tumbling",
                               level="moderate"):
    """Avoidance success needed for derelict-involved collisions in this shell to
    stay at or below the target (events per year), all else as assumed.
    Returns a value between 0 and 1 (1 = impossible even with perfect avoidance)."""
    base = shell_collision_risk(a.with_overrides(avoidance_success=1e-9), shell, attitude, level)
    unavoided = base["derelict_vs_active_per_year"] / (1.0 - 1e-9)
    dd = base["derelict_vs_derelict_per_year"]
    if dd >= target_collisions_per_year:
        return 1.0             # derelict-derelict collisions alone exceed the target
    if unavoided <= 0:
        return 0.0
    return max(0.0, 1.0 - (target_collisions_per_year - dd) / unavoided)


def max_failure_rate_for_target(a, shell, target_collisions_per_year, attitude="tumbling",
                                level="moderate"):
    """Highest failure rate (per satellite-year) at which dead-satellite pairs
    in this shell collide no more than the target number of times per year."""
    def rate_at(failure_rate):
        case = a.with_overrides(failure_rate_per_year=failure_rate)
        return shell_collision_risk(case, shell, attitude, level)["derelict_vs_derelict_per_year"]

    lo, hi = 1e-9, 1.0
    if rate_at(hi) <= target_collisions_per_year:
        return hi
    for _ in range(60):
        mid = math.sqrt(lo * hi)               # search on a logarithmic scale
        if rate_at(mid) <= target_collisions_per_year:
            lo = mid
        else:
            hi = mid
    return lo


# ---------------------------------------------------------------------------
# One collision: what does it create?
# ---------------------------------------------------------------------------
def catastrophic_projectile_mass_kg(target_mass_kg, speed_km_s):
    """Smallest projectile mass that destroys a target of the given mass
    (specific energy at least 40 J/g, NASA Standard Breakup Model)."""
    v = speed_km_s * 1e3
    return CATASTROPHIC_ENERGY_J_PER_KG * 2.0 * target_mass_kg / v**2


def sphere_diameter_m(mass_kg, density_kg_m3=ALUMINUM_DENSITY_KG_M3):
    """Diameter of a solid sphere of the given mass and density."""
    return (6.0 * mass_kg / (math.pi * density_kg_m3)) ** (1.0 / 3.0)


def fragments_from_collision(target_mass_kg, projectile_mass_kg, speed_km_s,
                             min_size_m=0.1):
    """Number of fragments larger than min_size_m (NASA Standard Breakup Model)."""
    m_t = max(target_mass_kg, projectile_mass_kg)
    m_p = min(target_mass_kg, projectile_mass_kg)
    specific_energy = m_p * (speed_km_s * 1e3) ** 2 / (2.0 * m_t)
    if specific_energy >= CATASTROPHIC_ENERGY_J_PER_KG:
        effective_mass = m_t + m_p
    else:
        effective_mass = m_p * speed_km_s**2
    return 0.1 * effective_mass**0.75 * min_size_m**-1.71


# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------
def _fmt_years(y):
    if y >= 1000:
        return f"{y:,.0f}"
    if y >= 100:
        return f"{y:.0f}"
    if y >= 10:
        return f"{y:.0f}"
    return f"{y:.1f}"


def print_report(a=None):
    a = a or Assumptions()
    areas = attitude_areas_m2(a)
    print(f"Debris analysis: {a.constellation_size:,.0f} satellites in {len(SHELLS)} shells, "
          f"{a.satellite_mass_kg:.0f} kg each, {a.shell_thickness_km:.0f} km thick shells\n")

    print("SATELLITE GEOMETRY")
    print(f"  Cross-section when tumbling {areas['tumbling']:.0f} m², edge-on {areas['edge_on']:.0f} m², "
          f"broadside {areas['broadside']:.0f} m²")
    print(f"  Area-to-mass (tumbling): {areas['tumbling'] / a.satellite_mass_kg:.3f} m²/kg\n")

    print("MODEL CHECK AGAINST SPACEX'S STARLINK DATA POINT")
    print(f"  Starlink Gen 2 example (area-to-mass 0.075, 462 km): SpaceX reports 0.81 years; "
          f"this model gives {starlink_check('low'):.2f} (low) / {starlink_check():.2f} (moderate) / "
          f"{starlink_check('high'):.2f} (high solar activity)\n")

    print("DECAY OF A FAILED SATELLITE (years; low / moderate / high solar activity)")
    print(f"  {'Shell':<14}{'Attitude':<11}{'Low':>9}{'Moderate':>10}{'High':>9}  {'P(hit >1cm)':>12}   5-year rule")
    for row in shell_decay_table(a):
        y = row["years"]
        verdict = ("meets" if row["meets_5yr_all"] else
                   "meets (moderate only)" if row["meets_5yr_moderate"] else "FAILS")
        print(f"  {row['shell'].name:<14}{row['attitude']:<11}{_fmt_years(y['low']):>9}"
              f"{_fmt_years(y['moderate']):>10}{_fmt_years(y['high']):>9}  {row['hit_probability']:>12.3f}   {verdict}")
    print(f"  (ESA's disposal standard allows a hit probability of {ESA_DISPOSAL_COLLISION_LIMIT:g} during decay; "
          f"the column uses moderate activity and the assumed average debris density.)")
    print()
    for attitude in ATTITUDES:
        limits = {lvl: max_altitude_for_lifetime_km(FCC_DISPOSAL_LIMIT_YEARS, areas[attitude], a, lvl)
                  for lvl in SOLAR_LEVELS}
        print(f"  Highest altitude with a 5-year decay ({attitude}): "
              f"{limits['low']:.0f} / {limits['moderate']:.0f} / {limits['high']:.0f} km (low / moderate / high)")
    print()

    print(f"DEAD SATELLITES AFTER {a.license_years:.0f} YEARS (failure rate {a.failure_rate_per_year:.1e} per "
          f"satellite-year; tumbling; moderate activity)")
    print(f"  {'Shell':<14}{'Failures/yr':>12}{'Decay (yr)':>12}{'Dead sats':>11}{'Tonnes':>10}")
    total_mass = 0.0
    total_count = 0.0
    for shell in SHELLS:
        inv = derelict_inventory(a, shell)
        total_mass += inv["mass_tonnes"]
        total_count += inv["count"]
        print(f"  {shell.name:<14}{inv['failures_per_year']:>12.0f}{_fmt_years(inv['decay_years']):>12}"
              f"{inv['count']:>11,.0f}{inv['mass_tonnes']:>10,.0f}")
    print(f"  {'Total':<14}{'':>12}{'':>12}{total_count:>11,.0f}{total_mass:>10,.0f}")
    print(f"  For scale: everything now in LEO weighs about {ESA_LEO_MASS_TONNES:,.0f} tonnes "
          f"and numbers {ESA_LEO_CATALOGUED_OBJECTS:,} catalogued objects [ESA]\n")

    print("COLLISIONS (per shell; avoidance success "
          f"{a.avoidance_success:.4%}; tumbling dead satellites; moderate activity)")
    print(f"  {'Shell':<14}{'Sats/shell':>11}{'x debris':>10}{'Lost/sat-yr':>13}{'Sats lost/yr':>14}"
          f"{'Dead-active/yr':>16}{'Dead-dead/yr':>14}")
    for shell in SHELLS:
        r = shell_collision_risk(a, shell)
        print(f"  {shell.name:<14}{r['n_satellites']:>11,.0f}{r['density_vs_background']:>10.0f}"
              f"{r['loss_per_sat_year']:>13.3f}{r['satellites_lost_per_year']:>14,.0f}"
              f"{r['derelict_vs_active_per_year']:>16.2f}{r['derelict_vs_derelict_per_year']:>14.2f}")
    risks = [shell_collision_risk(a, s) for s in SHELLS]
    print(f"  {'All shells':<14}{'':>11}{'':>10}{'':>13}{sum(r['satellites_lost_per_year'] for r in risks):>14,.0f}"
          f"{sum(r['derelict_vs_active_per_year'] for r in risks):>16.2f}"
          f"{sum(r['derelict_vs_derelict_per_year'] for r in risks):>14.2f}")
    print(f"  Catastrophic collisions with TRACKED debris that avoidance fails to prevent: "
          f"{sum(r['catastrophic_trackable_per_year'] for r in risks):.1f} per year across the constellation")
    r0 = risks[1]
    print(f"  ('x debris' = satellite density relative to ESA's average density of objects over 10 cm.)")
    print(f"  Without any coordination, a working satellite in the 565-585 km shell would have about "
          f"{r0['uncoordinated_encounters_per_sat_year']:.1f} random collisions per year with other "
          f"satellites: coordination is essential.\n")

    print("WHAT WOULD HAVE TO BE TRUE (dead-satellite collisions in the 967-1,002 km shell)")
    top = SHELLS[-1]
    for target in (1.0, 0.1, 0.01):
        rate = max_failure_rate_for_target(a, top, target)
        print(f"  At most {target:g} dead-dead collision(s) a year needs a failure rate of "
              f"{rate:.1e} per satellite-year or better "
              f"({a.failure_rate_per_year / rate:.0f}x better than assumed)")
    print()
    print("ONE COLLISION")
    m = a.satellite_mass_kg
    v = a.relative_velocity_km_s
    crit = catastrophic_projectile_mass_kg(m, v)
    print(f"  At {v:.0f} km/s a projectile of about {crit:.1f} kg (an aluminum sphere roughly "
          f"{sphere_diameter_m(crit) * 100:.0f} cm across) destroys a {m:.0f} kg satellite")
    print(f"  Two satellites colliding: about {fragments_from_collision(m, m, v):,.0f} fragments "
          f"larger than 10 cm and {fragments_from_collision(m, m, v, 0.01):,.0f} larger than 1 cm "
          f"(NASA Standard Breakup Model)")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def make_figures(outdir="figures", a=None):
    """Save the two debris-analysis figures. Returns their paths."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    areas = attitude_areas_m2(a)
    paths = []

    # Figure 1: decay time versus altitude
    altitudes = np.arange(400, 1051, 25)
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    styles = {"tumbling": "#c0392b", "edge_on": "#2c3e50"}
    labels = {"tumbling": "Tumbling", "edge_on": "Stays sun-pointing (edge-on)"}
    for attitude in ("tumbling", "edge_on"):
        mod = [decay_time_years(h, areas[attitude], a, "moderate") for h in altitudes]
        low = [decay_time_years(h, areas[attitude], a, "low") for h in altitudes]
        high = [decay_time_years(h, areas[attitude], a, "high") for h in altitudes]
        ax.fill_between(altitudes, high, low, color=styles[attitude], alpha=0.15)
        ax.plot(altitudes, mod, color=styles[attitude], linewidth=2.3,
                label=f"{labels[attitude]} ({areas[attitude]:.0f} m²)")
    ax.axhline(FCC_DISPOSAL_LIMIT_YEARS, color="#16a085", linestyle="--", linewidth=1.6,
               label="FCC five-year limit")
    ax.axvline(600, color="#7f8c8d", linestyle=":", linewidth=1.3)
    ax.text(603, 0.012, "FCC accepted the debris\nplan only below 600 km", fontsize=8, va="bottom")
    for shell in SHELLS:
        ax.axvspan(shell.alt_min_km, shell.alt_max_km, color="#8e44ad", alpha=0.12)
    ax.set_yscale("log")
    ax.set_xlim(400, 1050)
    ax.set_ylim(0.01, 3000)
    ax.set_xlabel("Starting altitude (km). Purple bands: the six authorized shells.",
                  fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Years to decay (log scale)", fontsize=11, fontweight="bold")
    ax.set_title("How long does a failed satellite stay up?\n"
                 "(line: moderate solar activity; band: high to low activity)",
                 fontsize=11.5, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    path = outdir / "debris_decay_time.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    # Figure 2: dead satellite mass by shell after the license term
    names = [sh.name for sh in SHELLS] + ["All six shells"]
    fig, ax = plt.subplots(figsize=(8.8, 5.4))
    width = 0.38
    xs = np.arange(len(names))
    for offset, (attitude, color, label) in zip((-width / 2, width / 2),
            (("tumbling", "#c0392b", "Dead satellites tumble"),
             ("edge_on", "#2c3e50", "Dead satellites stay edge-on"))):
        masses = [derelict_inventory(a, sh, attitude)["mass_tonnes"] for sh in SHELLS]
        masses.append(sum(masses))
        bars = ax.bar(xs + offset, masses, width, color=color, label=label)
        ax.text(xs[-1] + offset, masses[-1] * 1.12, f"{masses[-1]:,.0f} t", ha="center", fontsize=8.5,
                fontweight="bold", color=color)
    ax.axhline(ESA_LEO_MASS_TONNES, color="#16a085", linestyle="--", linewidth=1.8,
               label=f"Everything now in LEO ({ESA_LEO_MASS_TONNES:,.0f} t, ESA)")
    ax.set_yscale("log")
    ax.set_ylim(1, 1e5)
    ax.set_xticks(xs)
    ax.set_xticklabels(names, rotation=20, ha="right")
    ax.set_ylabel(f"Dead-satellite mass after {a.license_years:.0f} years (tonnes, log scale)",
                  fontsize=10.5, fontweight="bold")
    ax.set_title(f"Dead satellites at a failure rate of {a.failure_rate_per_year:.1e} per satellite-year "
                 f"({a.failure_rate_per_year * 100:.2f}% a year)", fontsize=11.5, fontweight="bold")
    ax.grid(True, axis="y", which="both", linestyle="--", alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)
    fig.tight_layout()
    path = outdir / "debris_dead_mass.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)
    return paths


# ---------------------------------------------------------------------------
def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind debris and collision analysis")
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
