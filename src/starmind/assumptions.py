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


def _param(default, units, description, source="Not yet sourced",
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
        150e3, "W", "Waste heat the radiator must reject (peak design case)",
        "SpaceX published peak compute payload, 150 kW [R1]. Assumes all "
        "electrical power becomes heat; the 120 kW average is in "
        "config/average_load_120kw.json",
        positive=True)
    altitude_km: float = _param(
        600.0, "km", "Circular orbit altitude",
        "Reported operating altitude, about 600 km [R2] (secondary source); "
        "FCC-authorized shells span 500 to 1,002 km [R4]",
        positive=True)

    # --- Radiator geometry ------------------------------------------------
    rad_area_m2: float = _param(
        110.0, "m²", "Area of ONE face of the radiator (both faces radiate)",
        "SpaceX published figure, 110 m² of deployable radiators that "
        "reject heat from both sides [R2][R3] (secondary sources)",
        positive=True)
    rad_nadir_angle_deg: float = _param(
        90.0, "deg", "Angle between radiator face normal and straight down "
        "(90 = vertical blade, 0 or 180 = horizontal plate)",
        "Design choice. SpaceX describes radiators held edge-on to the Sun "
        "[R3]", min_value=0.0, max_value=180.0)

    # --- Thermal limits ---------------------------------------------------
    t_junction_limit_c: float = _param(
        95.0, "°C", "Maximum allowed GPU junction temperature",
        "Author's assumption; UNVERIFIED. No official limit found for the "
        "Rubin GPUs. NVIDIA lists 88 to 90 °C maximum GPU temperature for "
        "recent GeForce cards [R13]",
        min_value=-100.0, max_value=300.0)
    dt_junction_to_rad_k: float = _param(
        30.0, "K", "Temperature drop from GPU junction to radiator surface "
        "(cold plate, coolant loop, pump)",
        "Author's placeholder; needs a loop design. For reference, NVIDIA "
        "validates 45 °C coolant inlet in its liquid-cooled racks [R12]",
        positive=True)

    # --- Radiator surface properties -------------------------------------
    emissivity: float = _param(
        0.90, "-", "Infrared emissivity of the radiator coating",
        "Typical white-paint radiator coating value; NASA's radiator "
        "coating requirement is 0.9 [R8]", positive=True, max_value=1.0)
    solar_absorptivity: float = _param(
        0.15, "-", "Solar absorptivity of the coating (beginning of life; "
        "end-of-life will be higher)",
        "Author's beginning-of-life value. NASA radiator coating requirement "
        "is 0.2 at start and 0.3 at end of life [R8]; degradation is "
        "reviewed in [R9]", min_value=0.0, max_value=1.0)

    # --- Thermal mass -----------------------------------------------------
    rad_mass_kg: float = _param(
        975.0, "kg", "Radiator structure mass",
        "Author's assumption; no published figure. SpaceX quotes 70 kW per "
        "ton of vehicle [R1]", positive=True)
    coolant_mass_kg: float = _param(
        45.0, "kg", "Coolant mass in the loop",
        "Author's assumption; no published figure. SpaceX quotes 70 kW per "
        "ton of vehicle [R1]", positive=True)
    server_mass_kg: float = _param(
        520.0, "kg", "Server/GPU hardware mass that shares the thermal swing",
        "Author's assumption; no published figure. SpaceX quotes 70 kW per "
        "ton of vehicle [R1]", positive=True)
    rad_cp_j_kg_k: float = _param(
        900.0, "J/(kg·K)", "Specific heat of the radiator structure",
        "UNVERIFIED general handbook value for aluminum alloys; "
        "citation still needed", positive=True)
    coolant_cp_j_kg_k: float = _param(
        4700.0, "J/(kg·K)", "Specific heat of the coolant",
        "Liquid ammonia is 4.74 kJ/(kg·K) at 20 °C [R10]. SpaceX has not "
        "named its coolant; ammonia is used on ISS external loops [R11] "
        "and is a plausible guess [R14]", positive=True)
    server_cp_j_kg_k: float = _param(
        600.0, "J/(kg·K)", "Lumped specific heat of the server hardware",
        "Author's lumped estimate; not sourced", positive=True)

    # --- Environment ------------------------------------------------------
    solar_flux_w_m2: float = _param(
        1361.0, "W/m²", "Solar constant at Earth's distance",
        "Standard solar constant, 1361 W/m² [R7]", positive=True)
    earth_albedo: float = _param(
        0.30, "-", "Average fraction of sunlight Earth reflects",
        "NASA nominal value 0.30, with a 0.25 to 0.35 range [R5][R6]",
        min_value=0.0, max_value=1.0)
    earth_ir_w_m2: float = _param(
        237.0, "W/m²", "Average infrared emission of Earth",
        "NASA nominal value, 237 W/m² [R5]", positive=True)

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
# References cited in the source column. Edit here; docs are regenerated.
# ---------------------------------------------------------------------------
REFERENCES = {
    "R1": ("SpaceX, StarMind AI1 page (primary source): compute payload 150 kW "
           "peak / 120 kW average, 70 kW per ton, sun-synchronous orbit, 20 m "
           "height, 70 m wingspan.",
           "https://new.spacex.com/spacexai/starmind"),
    "R2": ("Notebookcheck, 11 Jul 2026 (secondary, cites SpaceX): 110 m² "
           "liquid radiators, operating altitude around 600 km.",
           "https://www.notebookcheck.net/SpaceX-lists-AI1-satellite-cooling-specs-for-Starmind-data-center-in-space.1340218.0.html"),
    "R3": ("Aviation Week (secondary): Musk's AI1 presentation. 110 m² "
           "radiators emit from both sides, held edge-on to the Sun; quoted "
           "1,400 W/m² emission and 250 W/m² solar array.",
           "https://aviationweek.com/space/satellites/orbiting-ai-data-centers-push-spacecraft-designs-new-extremes"),
    "R4": ("IBTimes (secondary): FCC decision of 25 Nov 2026 authorizing up to "
           "one million satellites in six shells from 500 to 1,002 km.",
           "https://www.ibtimes.sg/A000PCh"),
    "R5": ("NASA TM X-64870 (Gary & Craven, 1974): near-Earth thermal "
           "environment criteria; albedo 0.30, Earth emitted 237 W/m².",
           "https://ntrs.nasa.gov/api/citations/19740024206/downloads/19740024206.pdf"),
    "R6": ("NASA GSFC guideline GD-AP-2301, Earth Orbit Environmental "
           "Heating: albedo 0.25 (cold), 0.30 (nominal), 0.35 (hot).",
           "https://extapps.ksc.nasa.gov/Reliability/Documents/Preferred_Practices/2301.pdf"),
    "R7": ("Solar constant of 1361 W/m² (Gueymard 2018) as used in this "
           "open-access paper, Advances in Space Research, 2024.",
           "https://elib.dlr.de/211783/1/1-s2.0-S0273117724011463-main.pdf"),
    "R8": ("NASA, radiator thermal control coating requirements for Space "
           "Station Freedom: solar absorptance 0.2 (start of life), 0.3 "
           "(end of life), thermal emittance 0.9.",
           "https://ntrs.nasa.gov/api/citations/19930017830/downloads/19930017830.pdf"),
    "R9": ("NASA/TM-2008-215173 (Jaworske & Kline): Review of end-of-life "
           "thermal control coating performance.",
           "https://ntrs.nasa.gov/api/citations/20080018585/downloads/20080018585.pdf"),
    "R10": ("Engineering ToolBox: thermal properties of liquid ammonia "
            "(specific heat 4.74 kJ/(kg·K) at 20 °C). Secondary source; a "
            "NIST citation would be preferable.",
            "https://engineeringtoolbox.com/amp/ammonia-liquid-thermal-properties-d_1765.html"),
    "R11": ("NASA, ISS Active Thermal Control System overview: external "
            "loops use liquid ammonia.",
            "https://www.nasa.gov/wp-content/uploads/2021/02/473486main_iss_atcs_overview.pdf"),
    "R12": ("NVIDIA blog: liquid-cooled AI racks validated with 45 °C "
            "coolant inlet.",
            "https://blogs.nvidia.com/blog/liquid-cooling-ai-factories/"),
    "R13": ("Igor's Lab (secondary): NVIDIA's listed maximum GPU "
            "temperatures for GeForce RTX 50 cards (88 to 90 °C). Not data "
            "for the space-grade Rubin hardware.",
            "https://www.igorslab.de/en/blackwell-hotspots-and-the-endless-search-for-the-one-reliable-value/4/"),
    "R14": ("TechSpot (speculation): the AI1 coolant is unlikely to be "
            "water; ammonia is more plausible.",
            "https://www.techspot.com/news/112710-elon-musk-reveals-spacex-230-foot-wide-orbital.html"),
}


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
        "Source labels: **Author's assumption** means the value is the project author's choice, with any relevant published figure noted beside it. **UNVERIFIED** means a citation is still needed. Bracketed codes like [R1] refer to the reference list at the bottom.",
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
        "- **Ready-made scenarios:** "
        "`config/average_load_120kw.json` (SpaceX average load) and "
        "`config/original_draft.json` (the first-draft values: 175 kW, "
        "700 km, 150 m²)",
        "",
        "## References",
        "",
    ]
    for key, (text, url) in REFERENCES.items():
        lines.append(f"- **[{key}]** {text} <{url}>")
    lines.append("")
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
