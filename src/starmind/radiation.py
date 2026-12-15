# -*- coding: utf-8 -*-
"""
Radiation damage to the satellites: chips, memory, solar arrays and shielding.

The question
------------
Space is not benign for a rack of commercial AI chips. Trapped protons and
electrons in the Earth's radiation belts (and the South Atlantic Anomaly, where
the inner belt dips to satellite altitudes) do four things this module sizes:

1. TOTAL IONIZING DOSE (TID). Dose builds up in the chips over the satellite's
   life. Compare it with the dose at which test chips began to misbehave.
2. SINGLE-EVENT EFFECTS (SEE). A single energetic proton can flip a bit or
   crash a processor. Count events per GPU and for the whole constellation.
3. SOLAR ARRAY EXPOSURE. Particles reaching the solar cells displace atoms
   and reduce output. This module compares exposure between shells and with
   published reference points; it does NOT predict a power loss (see below).
4. SHIELDING MASS. Aluminum around the chips reduces dose, at a mass cost.

How the dose is found
---------------------
* The environment is the NASA AP-8 (protons) and AE-8 (electrons) trapped
  radiation models, run once with SpacePy/IRBEM for each of the six shells and
  saved in src/starmind/data/trapped_flux.csv (scripts/make_trapped_flux_table.py).
  The table holds the orbit-averaged integral flux above each energy.
* Behind an aluminum shell (spherical shielding), each proton loses energy
  in the continuous-slowing-down approximation (Bethe stopping power). The
  dose is the stopping power in silicon of the protons that get through.
  Electrons use a published range-energy fit; bremsstrahlung (X-rays made as
  electrons stop in the shield) is added with a simple yield formula.

What this is, and is not
------------------------
A first-principles scale check, checked against one published number (Google's
5-year dose for a shielded TPU in a 650 km dawn-dusk orbit). It is NOT a
replacement for SHIELDOSE-2 or a Monte Carlo transport code. Known gaps:

* AP-8/AE-8 are old models (1970s data) and have no auroral or polar-cap
  electrons, and no solar proton events (flares), which can add a lot of dose
  for polar orbits. Both make the dose here an UNDERestimate in those respects.
* No nuclear interactions or secondary particles for protons (a few percent
  at these shield thicknesses); only a rough bremsstrahlung term for electrons.
* The chip's own cross-sections and dose tolerance for Rubin are not
  published. The defaults come from other chips' public tests.

Everything adjustable lives in assumptions.py (group "Radiation"). Run it with:
    python -m starmind.radiation             # print the report
    python -m starmind.radiation --plot      # also save figures to figures/
"""

import argparse
import csv
import math
from pathlib import Path

import numpy as np

from starmind.assumptions import Assumptions
from starmind import debris

# --- physical constants -----------------------------------------------------
MEV_CM2_PER_G_TO_GY_PER_S = 1.602177e-10      # 1 MeV/g = 1.602e-10 Gy
SECONDS_PER_YEAR = 365.25 * 86400.0
M_E_C2_MEV = 0.510999
M_P_C2_MEV = 938.272
K_BETHE = 0.307075                            # MeV cm2 / mol
K_ELECTRON = 0.153537                         # MeV cm2 / mol (2 pi r_e^2 m_e c^2 N_A)

AL_DENSITY_G_CM3 = 2.699
AL_NUCLEAR_INTERACTION_G_CM2 = 107.2          # protons are removed by nuclear reactions (PDG value)
DEFAULT_SOLAR_MAX_WEIGHT = 0.5
AL_Z_OVER_A, AL_I_EV = 13.0 / 26.982, 166.0
SI_Z_OVER_A, SI_I_EV = 14.0 / 28.086, 173.0
GLASS_DENSITY_G_CM3 = 2.5                     # solar-cell cover glass (cerium-doped, approx.)

# Approximate photon constants near 0.5 MeV (NIST XCOM), for bremsstrahlung
MU_AL_CM2_G = 0.0845                          # mass attenuation, aluminum
MU_EN_SI_CM2_G = 0.0296                       # mass energy absorption, silicon
BREMS_COEFF = 6.0e-4                          # yield Y = c Z E / (1 + c Z E), E in MeV
AL_Z = 13.0

# Published reference points (see references in assumptions.py)
GOOGLE_SHIELD_MM_AL = 10.0                    # [R61]
GOOGLE_DOSE_RAD_PER_YEAR = 150.0              # [R61] (750 rad over 5 years [R60])
GOOGLE_REFERENCE_CASE = "reference 650 km SSO"
SI_CELL_FLUENCE_UNDER_30_PERCENT = 1.0e15     # 1 MeV e/cm2 [R69]
PROTON_TO_ELECTRON_DAMAGE = 3000.0            # 1 MeV e per 10 MeV p [R63]
ARRAY_ELECTRON_THRESHOLD_MEV = 1.0

DATA_PATH = Path(__file__).parent / "data" / "trapped_flux.csv"


# ---------------------------------------------------------------------------
# 1. The trapped-radiation table
# ---------------------------------------------------------------------------
_TABLE = None


def load_flux_table():
    """Read the AP-8 / AE-8 table. Returns {(shell, species): (energies, mean flux)}
    and {shell: (altitude_km, inclination_deg)}."""
    global _TABLE
    if _TABLE is None:
        with open(DATA_PATH, "r", encoding="utf-8") as fh:
            lines = [line for line in fh if not line.startswith("#")]
        flux, orbit = {}, {}
        for r in csv.DictReader(lines):
            key = (r["shell"], r["species"])
            e, f = flux.setdefault(key, ([], []))
            e.append(float(r["energy_mev"]))
            f.append(float(r["integral_flux_mean_cm2_s"]))
            orbit[r["shell"]] = (float(r["altitude_km"]), float(r["inclination_deg"]))
        flux = {k: (np.array(e), np.array(f)) for k, (e, f) in flux.items()}
        _TABLE = (flux, orbit)
    return _TABLE


def shell_names():
    """The six FCC shells, in order (the validation case is excluded)."""
    _, orbit = load_flux_table()
    return [s.name for s in debris.SHELLS if s.name in orbit]


def shell_orbit(name):
    """(altitude_km, inclination_deg) the table was computed for."""
    return load_flux_table()[1][name]


def differential_flux(energies, integral_flux, n=1500):
    """Turn integral fluxes at a few energies into flux per energy bin on a fine grid.

    The integral flux is interpolated in log-log between the tabulated energies
    (zero above the last one). Returns (bin_centres_MeV, flux_in_bin_cm2_s).
    """
    grid = np.geomspace(energies[0], energies[-1], n)
    logf = np.log(np.maximum(integral_flux, 1e-30))
    integral = np.exp(np.interp(np.log(grid), np.log(energies), logf))
    integral[integral <= 1.1e-30] = 0.0
    per_bin = integral[:-1] - integral[1:]
    per_bin = np.maximum(per_bin, 0.0)
    centres = np.sqrt(grid[:-1] * grid[1:])
    return centres, per_bin


# ---------------------------------------------------------------------------
# 2. Protons: stopping power, range, residual energy
# ---------------------------------------------------------------------------
def _beta2_gamma(ke_mev, rest_mev):
    gamma = 1.0 + ke_mev / rest_mev
    return 1.0 - 1.0 / gamma ** 2, gamma


def proton_stopping_power(e_mev, z_over_a, i_ev):
    """Collision stopping power of a proton, MeV cm2/g (Bethe formula).
    Below 0.3 MeV a simple power law (S rises as E^0.45 downward is wrong, so
    S is held proportional to E^0.45) keeps the curve sensible; that region
    carries almost none of the range at the thicknesses used here."""
    e = np.asarray(e_mev, dtype=float)
    ec = 0.3
    ee = np.maximum(e, ec)
    beta2, gamma = _beta2_gamma(ee, M_P_C2_MEV)
    i_mev = i_ev * 1e-6
    tmax_term = 2.0 * M_E_C2_MEV * beta2 * gamma ** 2
    s = K_BETHE * z_over_a / beta2 * (np.log(tmax_term / i_mev) - beta2)
    s_ec = K_BETHE * z_over_a / _beta2_gamma(ec, M_P_C2_MEV)[0] * (
        np.log(2.0 * M_E_C2_MEV * _beta2_gamma(ec, M_P_C2_MEV)[0]
               * _beta2_gamma(ec, M_P_C2_MEV)[1] ** 2 / i_mev) - _beta2_gamma(ec, M_P_C2_MEV)[0])
    low = s_ec * (np.maximum(e, 1e-6) / ec) ** 0.45
    return np.where(e >= ec, s, low)


_PROTON_GRID = None


def _proton_range_table():
    """Range (g/cm2) in aluminum on a fine log energy grid."""
    global _PROTON_GRID
    if _PROTON_GRID is None:
        e = np.geomspace(0.01, 2000.0, 6000)
        s = proton_stopping_power(e, AL_Z_OVER_A, AL_I_EV)
        inv = 1.0 / s
        r = np.concatenate(([0.0], np.cumsum(0.5 * (inv[1:] + inv[:-1]) * np.diff(e))))
        _PROTON_GRID = (e, r)
    return _PROTON_GRID


def proton_range_al(e_mev):
    """Continuous-slowing-down range of a proton in aluminum, g/cm2."""
    e, r = _proton_range_table()
    return np.interp(np.asarray(e_mev, dtype=float), e, r)


def proton_residual_energy(e_mev, shield_g_cm2):
    """Energy left (MeV) after crossing aluminum of the given mass thickness (0 if stopped)."""
    e, r = _proton_range_table()
    left = proton_range_al(e_mev) - shield_g_cm2
    out = np.interp(np.maximum(left, 0.0), r, e)
    return np.where(left > 0.0, out, 0.0)


# ---------------------------------------------------------------------------
# 3. Electrons: stopping power, range, bremsstrahlung
# ---------------------------------------------------------------------------
def electron_stopping_power_si(e_mev):
    """Collision stopping power of an electron in silicon, MeV cm2/g (Berger-Seltzer
    form, no density-effect correction, so it runs a few percent high above 2 MeV)."""
    tau = np.maximum(np.asarray(e_mev, dtype=float), 0.01) / M_E_C2_MEV
    beta2 = 1.0 - 1.0 / (tau + 1.0) ** 2
    i_over_mc2 = SI_I_EV * 1e-6 / M_E_C2_MEV
    f_minus = (1.0 - beta2 + (tau ** 2 / 8.0 - (2.0 * tau + 1.0) * math.log(2.0))
               / (tau + 1.0) ** 2)
    arg = tau ** 2 * (tau + 2.0) / (2.0 * i_over_mc2 ** 2)
    return K_ELECTRON * SI_Z_OVER_A / beta2 * (np.log(arg) + f_minus)


def electron_range_al(e_mev):
    """Extrapolated electron range in aluminum, g/cm2 (Katz-Penfold fit)."""
    e = np.asarray(e_mev, dtype=float)
    low = 0.412 * np.maximum(e, 1e-3) ** (1.265 - 0.0954 * np.log(np.maximum(e, 1e-3)))
    high = 0.530 * e - 0.106
    return np.where(e <= 2.5, low, high)


_ELECTRON_GRID = None


def electron_residual_energy(e_mev, shield_g_cm2):
    global _ELECTRON_GRID
    if _ELECTRON_GRID is None:
        e = np.geomspace(0.005, 20.0, 4000)
        _ELECTRON_GRID = (e, electron_range_al(e))
    eg, rg = _ELECTRON_GRID
    left = electron_range_al(e_mev) - shield_g_cm2
    out = np.interp(np.maximum(left, 0.0), rg, eg)
    return np.where(left > 0.0, out, 0.0)


def bremsstrahlung_yield(e_mev):
    """Fraction of an electron's energy radiated as X-rays while it stops in aluminum."""
    x = BREMS_COEFF * AL_Z * np.asarray(e_mev, dtype=float)
    return x / (1.0 + x)


# ---------------------------------------------------------------------------
# 4. Dose behind a shield
# ---------------------------------------------------------------------------
def shield_g_cm2(mm_al):
    """Mass thickness of an aluminum shield of the given thickness."""
    return mm_al * 0.1 * AL_DENSITY_G_CM3


def _species_flux(shell, species, solar_max_weight=DEFAULT_SOLAR_MAX_WEIGHT):
    """Flux per energy bin for 'proton' or 'electron'.

    Protons are a blend of the AP-8 solar-minimum and solar-maximum tables:
    weight 0 is all solar minimum (the conservative end), 1 is all solar maximum."""
    flux, _ = load_flux_table()
    if species == "proton":
        e, f_min = flux[(shell, "proton")]
        _, f_max = flux[(shell, "proton_max")]
        w = float(solar_max_weight)
        return differential_flux(e, (1.0 - w) * f_min + w * f_max)
    e, f = flux[(shell, species)]
    return differential_flux(e, f)


def proton_dose_gy_per_s(shell, shield, solar_max_weight=DEFAULT_SOLAR_MAX_WEIGHT):
    """Dose rate in silicon from trapped protons behind `shield` g/cm2 of aluminum.

    Includes the loss of protons to nuclear reactions along their path in the
    shield; the secondary particles those reactions make are NOT added."""
    centres, per_bin = _species_flux(shell, "proton", solar_max_weight)
    e_res = proton_residual_energy(centres, shield)
    s = np.where(e_res > 0.0, proton_stopping_power(np.maximum(e_res, 1e-3), SI_Z_OVER_A, SI_I_EV), 0.0)
    path = np.minimum(shield, proton_range_al(centres))
    survive = np.exp(-path / AL_NUCLEAR_INTERACTION_G_CM2)
    return float(np.sum(per_bin * s * survive)) * MEV_CM2_PER_G_TO_GY_PER_S


def electron_dose_gy_per_s(shell, shield):
    """Dose rate in silicon from trapped electrons that get through the shield."""
    centres, per_bin = _species_flux(shell, "electron")
    e_res = electron_residual_energy(centres, shield)
    s = np.where(e_res > 0.0, electron_stopping_power_si(np.maximum(e_res, 0.01)), 0.0)
    return float(np.sum(per_bin * s)) * MEV_CM2_PER_G_TO_GY_PER_S


def bremsstrahlung_dose_gy_per_s(shell, shield):
    """Dose rate in silicon from X-rays made by electrons stopping in the shield.

    Electrons that cannot cross the shield radiate a fraction Y of their energy.
    On a spherical shell the energy fluence at the centre is one quarter of
    (omnidirectional flux x energy x yield); the X-rays are absorbed in silicon
    with mu_en/rho and weakened by the shield with mu/rho."""
    centres, per_bin = _species_flux(shell, "electron")
    stopped = electron_range_al(centres) <= shield
    energy_flux = np.sum(np.where(stopped, per_bin * centres * bremsstrahlung_yield(centres), 0.0))
    fluence = 0.25 * energy_flux * math.exp(-MU_AL_CM2_G * shield * 0.5)
    return float(fluence * MU_EN_SI_CM2_G) * MEV_CM2_PER_G_TO_GY_PER_S


def dose_rad_per_year(shell, mm_al, solar_max_weight=DEFAULT_SOLAR_MAX_WEIGHT):
    """Dose per year behind `mm_al` of aluminum, rad(Si), by source."""
    x = shield_g_cm2(mm_al)
    conv = 100.0 * SECONDS_PER_YEAR
    p = proton_dose_gy_per_s(shell, x, solar_max_weight) * conv
    e = electron_dose_gy_per_s(shell, x) * conv
    b = bremsstrahlung_dose_gy_per_s(shell, x) * conv
    return {"protons": p, "electrons": e, "bremsstrahlung": b, "total": p + e + b}


# ---------------------------------------------------------------------------
# 5. Chips
# ---------------------------------------------------------------------------
def life_dose_rad(a, shell):
    return dose_rad_per_year(shell, a.radiation_shield_mm_al, a.proton_solar_max_weight)["total"] * a.design_life_years


def tid_margin(a, shell):
    """Tolerance divided by the dose over the design life (above 1 is margin)."""
    d = life_dose_rad(a, shell)
    return float("inf") if d <= 0 else a.chip_tid_tolerance_rad / d


def years_to_tolerance(a, shell):
    per_year = dose_rad_per_year(shell, a.radiation_shield_mm_al, a.proton_solar_max_weight)["total"]
    return float("inf") if per_year <= 0 else a.chip_tid_tolerance_rad / per_year


def damaging_proton_flux_cm2_s(a, shell):
    """Protons per cm2 per second that arrive at the chips with at least the
    threshold energy for causing upsets, after the shield."""
    centres, per_bin = _species_flux(shell, "proton", a.proton_solar_max_weight)
    e_res = proton_residual_energy(centres, shield_g_cm2(a.radiation_shield_mm_al))
    return float(np.sum(per_bin[e_res >= a.see_threshold_mev]))


def see_events_per_gpu_year(a, shell):
    """Upsets per GPU per year (before error correction)."""
    return a.gpu_see_cross_section_cm2 * damaging_proton_flux_cm2_s(a, shell) * SECONDS_PER_YEAR


def see_uncorrected_per_gpu_year(a, shell):
    return see_events_per_gpu_year(a, shell) * a.see_uncorrected_fraction


def see_downtime_fraction(a, shell):
    """Fraction of GPU time lost to recovering from uncorrected events."""
    lost_min = see_uncorrected_per_gpu_year(a, shell) * a.see_recovery_minutes
    return lost_min / (SECONDS_PER_YEAR / 60.0)


# ---------------------------------------------------------------------------
# 6. Solar arrays (exposure only)
# ---------------------------------------------------------------------------
def array_shield_g_cm2(a):
    return a.array_coverglass_um * 1e-4 * GLASS_DENSITY_G_CM3


def array_fluence_per_year(a, shell):
    """Particles per cm2 per year reaching the cells through the cover glass.

    Returns (electrons above 1 MeV, protons above 1 MeV after the glass)."""
    x = array_shield_g_cm2(a)
    ec, ef = _species_flux(shell, "electron")
    keep_e = electron_residual_energy(ec, x) >= ARRAY_ELECTRON_THRESHOLD_MEV
    pc, pf = _species_flux(shell, "proton", a.proton_solar_max_weight)
    keep_p = proton_residual_energy(pc, x) >= 1.0
    return (float(np.sum(ef[keep_e])) * SECONDS_PER_YEAR,
            float(np.sum(pf[keep_p])) * SECONDS_PER_YEAR)


def array_equivalent_fluence_life(a, shell):
    """LOWER BOUND on the equivalent 1 MeV electron fluence over the design life.

    Each proton is counted as a 10 MeV proton (3000 electrons each [R63]). Protons
    that arrive with lower energy do more damage per particle, so this is a floor."""
    e, p = array_fluence_per_year(a, shell)
    return (e + PROTON_TO_ELECTRON_DAMAGE * p) * a.design_life_years


# ---------------------------------------------------------------------------
# 7. Shielding mass
# ---------------------------------------------------------------------------
def shield_mass_kg(a):
    return a.shielded_area_m2 * a.radiation_shield_mm_al * 1e-3 * AL_DENSITY_G_CM3 * 1000.0


def shield_mass_fraction(a):
    return shield_mass_kg(a) / a.satellite_mass_kg


def shield_mm_for_dose(shell, target_rad_per_year, solar_max_weight=DEFAULT_SOLAR_MAX_WEIGHT):
    """Aluminum thickness (mm) that brings the yearly dose down to the target."""
    lo, hi = 0.0, 200.0
    if dose_rad_per_year(shell, hi, solar_max_weight)["total"] > target_rad_per_year:
        return float("inf")
    if dose_rad_per_year(shell, lo, solar_max_weight)["total"] <= target_rad_per_year:
        return 0.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if dose_rad_per_year(shell, mid, solar_max_weight)["total"] > target_rad_per_year:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------------------
# 8. Check against the one published number, and the whole picture
# ---------------------------------------------------------------------------
def google_check(mm_al=GOOGLE_SHIELD_MM_AL, solar_max_weight=DEFAULT_SOLAR_MAX_WEIGHT):
    """Model dose for the Project Suncatcher orbit and shield, versus Google's figure.

    Also returns the dose at the two ends of the solar cycle, because Google did
    not say which it used."""
    d = dose_rad_per_year(GOOGLE_REFERENCE_CASE, mm_al, solar_max_weight)
    lo = dose_rad_per_year(GOOGLE_REFERENCE_CASE, mm_al, 1.0)["total"]
    hi = dose_rad_per_year(GOOGLE_REFERENCE_CASE, mm_al, 0.0)["total"]
    return {"model_rad_per_year": d["total"], "published_rad_per_year": GOOGLE_DOSE_RAD_PER_YEAR,
            "ratio": d["total"] / GOOGLE_DOSE_RAD_PER_YEAR, "parts": d,
            "solar_max_rad_per_year": lo, "solar_min_rad_per_year": hi}


def shell_table(a=None):
    a = a or Assumptions()
    n_per_shell = a.constellation_size / len(debris.SHELLS)
    rows = []
    for name in shell_names():
        alt, inc = shell_orbit(name)
        dose = dose_rad_per_year(name, a.radiation_shield_mm_al, a.proton_solar_max_weight)
        per_gpu = see_events_per_gpu_year(a, name)
        fleet_per_year = per_gpu * a.gpus_per_satellite * n_per_shell
        rows.append({
            "shell": name, "altitude_km": alt, "inclination_deg": inc,
            "dose_rad_per_year": dose["total"], "dose_parts": dose,
            "life_dose_rad": dose["total"] * a.design_life_years,
            "tid_margin": tid_margin(a, name), "years_to_tolerance": years_to_tolerance(a, name),
            "damaging_flux_cm2_s": damaging_proton_flux_cm2_s(a, name),
            "see_per_gpu_year": per_gpu,
            "uncorrected_per_gpu_year": see_uncorrected_per_gpu_year(a, name),
            "downtime_fraction": see_downtime_fraction(a, name),
            "fleet_events_per_year": fleet_per_year,
            "array_fluence_life": array_equivalent_fluence_life(a, name),
            "array_fluence_vs_si_limit": array_equivalent_fluence_life(a, name) / SI_CELL_FLUENCE_UNDER_30_PERCENT,
        })
    return rows


def fleet_summary(a=None):
    """Constellation-wide numbers (equal satellites per shell)."""
    a = a or Assumptions()
    rows = shell_table(a)
    n_shell = a.constellation_size / len(rows)
    worst = max(rows, key=lambda r: r["dose_rad_per_year"])
    best = min(rows, key=lambda r: r["dose_rad_per_year"])
    gpus = a.constellation_size * a.gpus_per_satellite
    mean_down = float(np.mean([r["downtime_fraction"] for r in rows]))
    return {
        "rows": rows, "worst": worst, "best": best,
        "min_margin": min(r["tid_margin"] for r in rows),
        "fleet_events_per_year": sum(r["fleet_events_per_year"] for r in rows),
        "fleet_uncorrected_per_second":
            sum(r["uncorrected_per_gpu_year"] for r in rows) * n_shell * a.gpus_per_satellite
            / SECONDS_PER_YEAR,
        "total_gpus": gpus,
        "mean_downtime_fraction": mean_down,
        "shield_mass_kg": shield_mass_kg(a), "shield_mass_fraction": shield_mass_fraction(a),
        "google": google_check(GOOGLE_SHIELD_MM_AL, a.proton_solar_max_weight),
    }


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------
def print_report(a=None):
    a = a or Assumptions()
    fs = fleet_summary(a)
    g = fs["google"]
    print("RADIATION DAMAGE")
    print(f"  Shield {a.radiation_shield_mm_al:g} mm aluminum ({shield_g_cm2(a.radiation_shield_mm_al):.2f} g/cm2), "
          f"protons weighted {a.proton_solar_max_weight:.0%} to solar maximum, life {a.design_life_years:g} yr, chip dose tolerance {a.chip_tid_tolerance_rad:,.0f} rad(Si)")
    print()
    print(f"  Check against Google (650 km dawn-dusk, 10 mm Al): model {g['model_rad_per_year']:.0f} rad/yr "
          f"vs published {g['published_rad_per_year']:.0f} rad/yr (ratio {g['ratio']:.2f}); "
          f"solar max {g['solar_max_rad_per_year']:.0f}, solar min {g['solar_min_rad_per_year']:.0f}")
    print()
    print("  TOTAL DOSE BY SHELL")
    print(f"    {'shell':<14}{'inc':>7}{'rad/yr':>9}{'life dose':>11}{'margin':>8}{'protons':>9}{'electrons':>10}")
    for r in fs["rows"]:
        p = r["dose_parts"]
        print(f"    {r['shell']:<14}{r['inclination_deg']:>6.1f}°{r['dose_rad_per_year']:>9.0f}"
              f"{r['life_dose_rad']:>11.0f}{r['tid_margin']:>7.1f}x{p['protons']:>9.0f}"
              f"{p['electrons'] + p['bremsstrahlung']:>10.1f}")
    print()
    print("  SINGLE-EVENT EFFECTS")
    print(f"    {'shell':<14}{'upsets/GPU/yr':>15}{'needing recovery':>18}{'downtime':>11}")
    for r in fs["rows"]:
        print(f"    {r['shell']:<14}{r['see_per_gpu_year']:>15.2f}{r['uncorrected_per_gpu_year']:>18.3f}"
              f"{r['downtime_fraction'] * 100:>10.4f}%")
    print(f"    Constellation: {fs['fleet_events_per_year']:.2e} upsets per year, "
          f"{fs['fleet_uncorrected_per_second']:.1f} needing recovery per second")
    print()
    print("  SOLAR ARRAY EXPOSURE (equivalent 1 MeV electrons over the design life, lower bound)")
    for r in fs["rows"]:
        print(f"    {r['shell']:<14}{r['array_fluence_life']:>10.2e} e/cm2   "
              f"{r['array_fluence_vs_si_limit']:>6.2f}x the 1e15 at which silicon cells lost under 30%")
    print()
    print(f"  SHIELD MASS  {fs['shield_mass_kg']:,.0f} kg over {a.shielded_area_m2:g} m2 "
          f"= {fs['shield_mass_fraction'] * 100:.1f}% of the {a.satellite_mass_kg:,.0f} kg satellite")
    print("  Aluminum thickness for 150 rad/yr: " + ", ".join(
        f"{r['shell']} {shield_mm_for_dose(r['shell'], 150.0, a.proton_solar_max_weight):.1f} mm" for r in fs["rows"]))


def _make_source_figure(outdir, a, plt):
    """Dose per year versus shield thickness, split by what makes it, for two shells."""
    mm = np.geomspace(0.1, 40.0, 90)
    shells = [("565-585 km", "#e67e22"), ("946-978 km", "#8e44ad")]
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.2), sharey=True)
    for ax, (name, color) in zip(axes, shells):
        parts = [dose_rad_per_year(name, m, a.proton_solar_max_weight) for m in mm]
        series = (("electrons", "#2980b9", "Trapped electrons"),
                  ("protons", "#c0392b", "Trapped protons"),
                  ("bremsstrahlung", "#7f8c8d", "X-rays from stopped electrons"),
                  ("total", "black", "Total"))
        for key, c, label in series:
            y = np.array([p[key] for p in parts])
            ax.plot(mm, np.where(y > 0, y, np.nan), color=c, linewidth=2.6 if key == "total" else 1.8,
                    linestyle="-" if key == "total" else "--", label=label)
        per_year_limit = a.chip_tid_tolerance_rad / a.design_life_years
        ax.axhline(per_year_limit, color="black", linestyle=":", linewidth=1.3,
                   label=f"Tolerance spread over {a.design_life_years:g} years")
        ax.axvline(a.radiation_shield_mm_al, color="#7f8c8d", linestyle=":", linewidth=1.2)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(1, 1e6)
        alt, inc = shell_orbit(name)
        ax.set_title(f"{name} ({inc:.0f}° inclination)", fontsize=11, fontweight="bold")
        ax.set_xlabel("Aluminum shield thickness (mm)", fontsize=10.5, fontweight="bold")
        ax.grid(True, which="both", linestyle="--", alpha=0.3)
        mass = lambda x: x * 1e-3 * AL_DENSITY_G_CM3 * 1000.0 * a.shielded_area_m2
        unmass = lambda m: m / (1e-3 * AL_DENSITY_G_CM3 * 1000.0 * a.shielded_area_m2)
        top = ax.secondary_xaxis("top", functions=(mass, unmass))
        top.set_xlabel(f"Shield mass over {a.shielded_area_m2:g} m² (kg)", fontsize=9.5)
    axes[0].set_ylabel("Dose per year, rad(Si)", fontsize=10.5, fontweight="bold")
    axes[0].legend(fontsize=8.5, loc="lower left")
    fig.suptitle("What the dose is made of, and what shielding removes", fontsize=12.5, fontweight="bold", y=1.0)
    fig.tight_layout()
    path = Path(outdir) / "radiation_dose_by_source.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def make_figures(outdir="figures", a=None):
    """Save three figures: dose versus shield thickness for every shell, the dose split by
    source for two shells, and the upset rate by shell."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    a = a or Assumptions()
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    paths = []

    colors = ["#c0392b", "#e67e22", "#16a085", "#2980b9", "#8e44ad", "#34495e"]
    mm = np.linspace(0.5, 30.0, 40)
    fig, ax = plt.subplots(figsize=(9.0, 5.6))
    for name, color in zip(shell_names(), colors):
        dose = [dose_rad_per_year(name, m, a.proton_solar_max_weight)["total"] * a.design_life_years for m in mm]
        ax.plot(mm, dose, linewidth=2.2, color=color, label=name)
    ax.axhline(a.chip_tid_tolerance_rad, color="black", linestyle="--", linewidth=1.5,
               label=f"Assumed chip tolerance ({a.chip_tid_tolerance_rad:,.0f} rad(Si))")
    ax.axvline(a.radiation_shield_mm_al, color="#7f8c8d", linestyle=":", linewidth=1.4,
               label=f"Shield assumed ({a.radiation_shield_mm_al:g} mm)")
    ax.set_yscale("log")
    ax.set_xlabel("Aluminum shield thickness (mm)", fontsize=11, fontweight="bold")
    ax.set_ylabel(f"Dose over {a.design_life_years:g} years, rad(Si)", fontsize=11, fontweight="bold")
    ax.set_title("Trapped-radiation dose behind an aluminum shield, by shell", fontsize=12, fontweight="bold")
    ax.grid(True, which="both", linestyle="--", alpha=0.3)
    ax.legend(fontsize=8.5, title="shell (middle altitude)", loc="upper right")
    fig.tight_layout()
    path = outdir / "radiation_dose_vs_shielding.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)

    paths.append(_make_source_figure(outdir, a, plt))

    rows = shell_table(a)
    fig, ax = plt.subplots(figsize=(9.0, 5.2))
    xs = np.arange(len(rows))
    ax.bar(xs, [r["see_per_gpu_year"] for r in rows], color=colors, width=0.65)
    for x, r in zip(xs, rows):
        ax.text(x, r["see_per_gpu_year"], f"{r['see_per_gpu_year']:.1f}", ha="center", va="bottom", fontsize=9)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{r['shell']}\n{r['inclination_deg']:.0f}°" for r in rows], fontsize=8.5)
    ax.set_ylabel("Upsets per GPU per year (before error correction)", fontsize=10.5, fontweight="bold")
    ax.set_title(f"Single-event upset rate with {a.radiation_shield_mm_al:g} mm aluminum", fontsize=12, fontweight="bold")
    ax.grid(True, axis="y", linestyle="--", alpha=0.3)
    fig.tight_layout()
    path = outdir / "radiation_upsets.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    paths.append(path)
    return paths


def main(argv=None):
    parser = argparse.ArgumentParser(description="StarMind radiation damage")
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
