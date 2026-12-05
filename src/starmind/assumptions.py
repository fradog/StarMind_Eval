# -*- coding: utf-8 -*-
"""
All adjustable assumptions for the StarMind thermal model, in one place.

Why this file exists
--------------------
Instead of numbers buried inside the physics code, every assumption lives here
as a named, documented value with units, a valid range and a source note.
That gives you three ways to change them without touching the physics:

1. In Python:      ThermalAssumptions(power_w=200e3, rad_area_m2=180)
2. From a file:    ThermalAssumptions.from_json("config/my_case.json")
3. From the command line (see thermal.py):  --set power_w=200000

The same definitions also generate docs/assumptions.md, so the documentation
can never drift out of date with the code.

Regenerate the docs and the default config file with:
    python -m starmind.assumptions --write-docs
"""

import json
import sys
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Any, Dict, Optional, Union


def _param(default, units, description, source="TBD",
           positive=False, min_value=None, max_value=None):
    """Declare one assumption: its default value plus descriptive metadata.

    positive=True means the value must be strictly greater than zero.
    min_value / max_value are inclusive limits.
    """
    return field(default=default, metadata={
        "units": units,
        "description": description,
        "source": source,
        "positive": positive,
        "min_value": min_value,
        "max_value": max_value,
    })


@dataclass(frozen=True)
class ThermalAssumptions:
    """Every adjustable input to the orbital thermal model.

    'frozen=True' means a ThermalAssumptions object can't be changed after it
    is created. To try a variation, make a modified copy with
    .with_overrides(...). This prevents accidentally changing a setting in one
    place and having it silently affect another.
    """

    # --- Mission / orbit --------------------------------------------------
    power_w: float = _param(
        175e3, "W", "Waste heat the radiator must reject",
        "Project brief [TBD: cite StarMind source]", positive=True)
    altitude_km: float = _param(
        700.0, "km", "Circular orbit altitude",
        "Project brief [TBD: cite StarMind source]", positive=True)

    # --- Radiator geometry ------------------------------------------------
    rad_area_m2: float = _param(
        150.0, "m²", "Area of ONE face of the radiator (both faces radiate)",
        "Project brief [TBD: cite StarMind source]", positive=True)
    rad_nadir_angle_deg: float = _param(
        90.0, "deg", "Angle between radiator face normal and straight down "
        "(90 = vertical blade, 0 or 180 = horizontal plate)",
        "Design choice", min_value=0.0, max_value=180.0)

    # --- Thermal limits ---------------------------------------------------
    t_junction_limit_c: float = _param(
        95.0, "°C", "Maximum allowed GPU junction temperature",
        "[TBD: cite chip datasheet]", min_value=-100.0, max_value=300.0)
    dt_junction_to_rad_k: float = _param(
        30.0, "K", "Temperature drop from GPU junction to radiator surface "
        "(cold plate, coolant loop, pump)",
        "Placeholder; needs derivation", positive=True)

    # --- Radiator surface properties -------------------------------------
    emissivity: float = _param(
        0.90, "-", "Infrared emissivity of the radiator coating",
        "Typical radiator coating value [TBD: cite coating datasheet]",
        positive=True, max_value=1.0)
    solar_absorptivity: float = _param(
        0.15, "-", "Solar absorptivity of the coating (beginning of life; "
        "end-of-life will be higher)",
        "Beginning-of-life value; needs end-of-life value",
        min_value=0.0, max_value=1.0)

    # --- Thermal mass -----------------------------------------------------
    rad_mass_kg: float = _param(
        975.0, "kg", "Radiator structure mass",
        "Assumed in original code [TBD]", positive=True)
    coolant_mass_kg: float = _param(
        45.0, "kg", "Coolant mass in the loop",
        "Assumed in original code [TBD]", positive=True)
    server_mass_kg: float = _param(
        520.0, "kg", "Server/GPU hardware mass that shares the thermal swing",
        "Assumed in original code [TBD]", positive=True)
    rad_cp_j_kg_k: float = _param(
        900.0, "J/(kg·K)", "Specific heat of the radiator structure",
        "Typical of aluminum (~900 J/kg/K)", positive=True)
    coolant_cp_j_kg_k: float = _param(
        4700.0, "J/(kg·K)", "Specific heat of the coolant",
        "Assumed in original code; coolant fluid not yet specified",
        positive=True)
    server_cp_j_kg_k: float = _param(
        600.0, "J/(kg·K)", "Lumped specific heat of the server hardware",
        "Assumed in original code [TBD]", positive=True)

    # --- Environment ------------------------------------------------------
    solar_flux_w_m2: float = _param(
        1361.0, "W/m²", "Solar constant at Earth's distance",
        "Standard value (~1361 W/m²)", positive=True)
    earth_albedo: float = _param(
        0.30, "-", "Average fraction of sunlight Earth reflects",
        "Standard textbook average (~0.30)", min_value=0.0, max_value=1.0)
    earth_ir_w_m2: float = _param(
        237.0, "W/m²", "Average infrared emission of Earth",
        "Standard textbook average (~237 W/m²)", positive=True)

    # --- Numerical settings (not physical assumptions) --------------------
    steps: int = _param(
        720, "-", "Time steps per orbit", "Numerical setting",
        min_value=36)
    n_orbits: int = _param(
        5, "-", "Orbits simulated before the final orbit is reported "
        "(lets the temperature settle)", "Numerical setting", min_value=1)

    # ----------------------------------------------------------------------
    def __post_init__(self):
        """Runs automatically after creation; rejects nonsensical values."""
        for f in fields(self):
            value = getattr(self, f.name)
            meta = f.metadata
            if meta["positive"] and not value > 0:
                raise ValueError(f"{f.name} must be greater than 0 "
                                 f"(got {value}).")
            lo, hi = meta["min_value"], meta["max_value"]
            if lo is not None and value < lo:
                raise ValueError(f"{f.name} must be at least {lo} "
                                 f"(got {value}).")
            if hi is not None and value > hi:
                raise ValueError(f"{f.name} must be at most {hi} "
                                 f"(got {value}).")
        if self.radiator_design_temp_c < -100.0:
            raise ValueError(
                "t_junction_limit_c minus dt_junction_to_rad_k gives a "
                "radiator temperature below -100 °C, which is not sensible.")

    # ----------------------------------------------------------------------
    @property
    def radiator_design_temp_c(self) -> float:
        """Radiator surface temperature at the design point, in °C."""
        return self.t_junction_limit_c - self.dt_junction_to_rad_k

    # --- Making modified copies ------------------------------------------
    def with_overrides(self, **changes) -> "ThermalAssumptions":
        """Return a COPY with some values changed (this object is unchanged).

        Example: base.with_overrides(power_w=200e3, emissivity=0.85)
        Unknown names raise an error listing the valid ones, which catches typos.
        """
        valid = {f.name: f for f in fields(self)}
        clean = {}
        for name, value in changes.items():
            if name not in valid:
                raise KeyError(f"Unknown assumption '{name}'. "
                               f"Valid names: {', '.join(valid)}")
            kind = valid[name].type
            if kind is int:
                number = float(value)
                if number != int(number):
                    raise ValueError(f"{name} must be a whole number "
                                     f"(got {value}).")
                clean[name] = int(number)
            else:
                clean[name] = float(value)
        return replace(self, **clean)

    # --- Saving and loading ----------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        return {f.name: getattr(self, f.name) for f in fields(self)}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ThermalAssumptions":
        """Build from a dictionary. Missing names use defaults, so a config
        file only needs to list the values you want to change. Keys starting
        with an underscore (like "_comment") are ignored."""
        data = {k: v for k, v in data.items() if not k.startswith("_")}
        return cls().with_overrides(**data)

    @classmethod
    def from_json(cls, path: Union[str, Path]) -> "ThermalAssumptions":
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))

    def to_json(self, path: Union[str, Path]) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)
            fh.write("\n")


# ---------------------------------------------------------------------------
# Documentation generator
# ---------------------------------------------------------------------------
def _range_text(meta) -> str:
    lo, hi = meta["min_value"], meta["max_value"]
    if meta["positive"]:
        return f"> 0 to {hi:g}" if hi is not None else "> 0"
    if lo is not None and hi is not None:
        return f"{lo:g} to {hi:g}"
    if lo is not None:
        return f"≥ {lo:g}"
    return "any"


def assumptions_markdown() -> str:
    """Return docs/assumptions.md content, generated from the definitions."""
    lines = [
        "# Model assumptions",
        "",
        "> **This file is generated automatically** from "
        "`src/starmind/assumptions.py`. Do not edit it by hand: change the "
        "definitions in that file, then run "
        "`python -m starmind.assumptions --write-docs`.",
        "",
        "Rows whose source says **TBD** still need a citation.",
        "",
        "| Name | Default | Units | Allowed range | Description | Source |",
        "|------|---------|-------|---------------|-------------|--------|",
    ]
    for f in fields(ThermalAssumptions):
        meta = f.metadata
        lines.append(
            f"| `{f.name}` | {f.default:g} | {meta['units']} | "
            f"{_range_text(meta)} | {meta['description']} | {meta['source']} |")
    lines += [
        "",
        "## How to change an assumption",
        "",
        "- **In Python:** `run_orbital_thermal_sim(0, power_w=200e3)`",
        "- **From a file:** copy `config/default_assumptions.json`, keep only "
        "the lines you want to change, then run "
        "`python -m starmind.thermal --config my_case.json`",
        "- **From the command line:** "
        "`python -m starmind.thermal --set power_w=200000 --set emissivity=0.85`",
        "",
    ]
    return "\n".join(lines)


def write_docs(root: Union[str, Path] = ".") -> None:
    """Write docs/assumptions.md and config/default_assumptions.json."""
    root = Path(root)
    (root / "docs").mkdir(exist_ok=True)
    (root / "config").mkdir(exist_ok=True)
    (root / "docs" / "assumptions.md").write_text(
        assumptions_markdown(), encoding="utf-8")
    ThermalAssumptions().to_json(root / "config" / "default_assumptions.json")
    print("Wrote docs/assumptions.md and config/default_assumptions.json")


if __name__ == "__main__":
    if "--write-docs" in sys.argv:
        write_docs()
    else:
        print(assumptions_markdown())
