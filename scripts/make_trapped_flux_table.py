# -*- coding: utf-8 -*-
"""
Generate src/starmind/data/trapped_flux.csv: orbit-averaged trapped-radiation
fluxes for the six FCC shells, from the NASA AP-8 (protons) and AE-8
(electrons) models.

You do NOT need to run this to use the project: the table it produces is saved
in the repository. Run it only to regenerate or change the table. It needs one
extra package (it takes roughly 15 to 30 minutes):

    pip install spacepy
    python scripts/make_trapped_flux_table.py

What the table contains
-----------------------
For each shell (at its middle altitude, and at its inclination; sun-synchronous
shells use the inclination that makes the orbit sun-synchronous at that
altitude) and each particle energy: the INTEGRAL omnidirectional flux, in
particles per cm^2 per second, above that energy, averaged over one day of
circular orbit (15 orbits, sampled every 2 minutes). A day is enough because
the Earth rotates under the orbit, so the satellite sweeps all longitudes,
including the South Atlantic Anomaly.

Models and settings:
  * Magnetic coordinates L and B/B0 from the IGRF field (epoch mid-2027, no
    external field) via SpacePy's IRBEM library.
  * AP-8 protons at solar MINIMUM (species "proton", the worst case at low altitude)
    and at solar MAXIMUM (species "proton_max"); the model blends them by a weight.
  * AE-8 electrons at solar MAXIMUM (the conventional worst case for electrons).
  * Points where the model is not defined (open field lines at high latitude,
    L above about 12) are counted as ZERO flux. AE-8 and AP-8 contain no
    auroral or polar-cap particles, so this underestimates what a polar orbit
    sees there. See docs/analysis_radiation.md.
"""

import csv
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")

RE_KM = 6371.2
MU = 398600.4418
OMEGA_EARTH = 7.2921159e-5
STEP_S = 120.0
EPOCH = "2027-06-01T00:00:00"

PROTON_MEV = (1, 2, 4, 7, 10, 15, 20, 30, 50, 70, 100, 150, 200, 300, 400)
ELECTRON_MEV = (0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0)


def shells():
    from starmind import debris, power
    out = []
    for s in debris.SHELLS:
        inc = power.sso_inclination_deg(s.mid_km) if s.sun_synchronous else s.inclination_deg
        out.append((s.name, s.mid_km, float(inc)))
    # A seventh case used only to check the dose model against Google's published
    # Project Suncatcher figure (dawn-dusk sun-synchronous orbit, 650 km mean altitude).
    out.append(("reference 650 km SSO", 650.0, float(power.sso_inclination_deg(650.0))))
    return out


def earth_fixed_positions(alt_km, inc_deg, t_s):
    a = RE_KM + alt_km
    n = np.sqrt(MU / a ** 3)
    th = n * t_s
    i = np.radians(inc_deg)
    x = a * np.cos(th)
    y = a * np.sin(th) * np.cos(i)
    z = a * np.sin(th) * np.sin(i)
    w = OMEGA_EARTH * t_s
    c, s = np.cos(w), np.sin(w)
    return np.c_[x * c + y * s, -x * s + y * c, z] / RE_KM


def one_shell(args):
    import spacepy.coordinates as spc
    import spacepy.irbempy as ib
    import spacepy.time as spt

    name, alt, inc = args
    t = np.arange(0.0, 86400.0, STEP_S)
    pos = earth_fixed_positions(alt, inc, t)
    ticks = spt.Ticktock([EPOCH] * len(t), "ISO")
    c = spc.Coords(pos, "GEO", "car", use_irbem=True)
    c.ticks = ticks
    r = ib.get_Lm(c.ticks, c, [90], extMag="0")
    L = np.array(r["Lm"]).ravel()
    bb = np.array(r["Blocal"]).ravel() / np.array(r["Bmin"]).ravel()
    ok = (L > 0) & (L < 12) & (bb >= 1)
    rows = []
    for species, energies, model in (("proton", PROTON_MEV, "min"),
                                     ("proton_max", PROTON_MEV, "max"),
                                     ("electron", ELECTRON_MEV, "max")):
        code = "e" if species == "electron" else "p"
        for e in energies:
            vals = np.zeros(len(t))
            for k in np.flatnonzero(ok):
                f = ib.get_AEP8(float(e), [float(bb[k]), float(L[k])], model=model,
                                fluxtype="INT", particles=code)
                f = float(f)
                vals[k] = f if np.isfinite(f) and f > 0 else 0.0
            rows.append((name, alt, inc, species, e, float(vals.mean()),
                         float(vals.max())))
    return rows, float(ok.mean())


def main():
    cases = shells()
    # ProcessPoolExecutor (not multiprocessing.Pool): SpacePy starts its own pool inside.
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(one_shell, cases))
    out = Path(__file__).resolve().parents[1] / "src" / "starmind" / "data" / "trapped_flux.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        fh.write("# NASA AP-8 (protons, solar minimum) and AE-8 (electrons, solar maximum) via "
                 "SpacePy/IRBEM; orbit-averaged over one day of circular orbit; see "
                 "scripts/make_trapped_flux_table.py\n")
        w = csv.writer(fh)
        w.writerow(["shell", "altitude_km", "inclination_deg", "species", "energy_mev",
                    "integral_flux_mean_cm2_s", "integral_flux_peak_cm2_s"])
        for rows, _ in results:
            for r in rows:
                w.writerow([r[0], f"{r[1]:g}", f"{r[2]:.3f}", r[3], f"{r[4]:g}",
                            f"{r[5]:.6e}", f"{r[6]:.6e}"])
    for (name, alt, inc), (_, frac) in zip(cases, results):
        print(f"{name}: {alt:g} km, {inc:.2f} deg, model defined at {frac:.0%} of points")
    print("Wrote", out)


if __name__ == "__main__":
    main()
