# -*- coding: utf-8 -*-
"""
Generate src/starmind/data/atmosphere_density.csv from the NRLMSIS 2.x atmosphere model.

You do NOT need to run this to use the project: the table it produces is saved
in the repository (src/starmind/data/atmosphere_density.csv). Run it only to regenerate or
change the table. It needs one extra package:

    pip install pymsis
    python scripts/make_density_table.py

What the table contains
-----------------------
Total mass density (kg/m^3) at altitudes from 150 to 1,100 km, for three levels
of solar activity (F10.7 solar radio flux of 70, 150 and 220 sfu: roughly solar
minimum, moderate and solar maximum). Each value is an average over:

- latitude (-75 to +75 degrees, weighted by cos(latitude) so it is area-fair),
- longitude (4 values) and time of day (4 values), and
- season (the two equinoxes and the two solstices).

A satellite orbiting for years samples all of these, so this average is a
reasonable stand-in for the orbit-average density. Geomagnetic activity is held
at a quiet-to-moderate Ap of 10.
"""

import csv
import datetime as dt
from pathlib import Path

import numpy as np
import pymsis

ALTITUDES_KM = np.concatenate([np.arange(150, 400, 25), np.arange(400, 1101, 25)])
SOLAR_LEVELS = {"low": 70.0, "moderate": 150.0, "high": 220.0}
AP = 10.0

LATS = np.arange(-75, 76, 15)
LONS = np.array([0, 90, 180, 270])
DATES = [dt.datetime(2026, m, d, h) for (m, d) in [(3, 20), (6, 21), (9, 22), (12, 21)]
         for h in (0, 6, 12, 18)]


def mean_density(alt_km, f107):
    dates = np.array(DATES, dtype="datetime64[ns]")
    out = pymsis.calculate(dates, LONS, LATS, [alt_km], f107s=[f107] * len(dates),
                           f107as=[f107] * len(dates), aps=[[AP] * 7] * len(dates), version=2)
    rho = out[..., pymsis.Variable.MASS_DENSITY]                 # (dates, lons, lats, alts)
    rho = rho.reshape(len(dates), len(LONS), len(LATS))
    weights = np.cos(np.radians(LATS))
    return float((rho * weights).sum() / (weights.sum() * rho.shape[0] * rho.shape[1]))


def main():
    path = Path(__file__).resolve().parent.parent / "src" / "starmind" / "data" / "atmosphere_density.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    comment = ("# NRLMSIS 2.x via pymsis %s; Ap=%g; averaged over latitude, longitude, time of day and "
               "season; see scripts/make_density_table.py" % (pymsis.__version__, AP))
    with open(path, "w", newline="", encoding="utf-8") as fh:
        fh.write(comment + "\n")
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["altitude_km"] + [f"density_{k}_kg_m3" for k in SOLAR_LEVELS])
        for alt in ALTITUDES_KM:
            writer.writerow([int(alt)] + [f"{mean_density(float(alt), f):.4e}" for f in SOLAR_LEVELS.values()])
    print("Wrote", path)


if __name__ == "__main__":
    main()
