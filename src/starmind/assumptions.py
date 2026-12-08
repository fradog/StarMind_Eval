# -*- coding: utf-8 -*-
"""
All adjustable assumptions for the StarMind models, in one place.

Why this file exists
--------------------
Instead of numbers buried inside the physics code, every assumption lives here
as a named, documented value with units, a valid range and a source note.
That gives you three ways to change them without touching the physics:

1. In Python:      Assumptions(power_w=200e3, rad_area_m2=180)
2. From a file:    Assumptions.from_json("config/my_case.json")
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
from typing import Any, Dict, Union

# Order in which groups appear in the generated documentation
GROUP_ORDER = [
    "Mission",
    "Radiator and thermal",
    "Environment",
    "Power system",
    "Debris and collisions",
    "Astronomy",
    "Numerical settings",
]

def _param(default, units, description, source="Not yet sourced",
           positive=False, min_value=None, max_value=None, group="Other"):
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
        "group": group,
    })


@dataclass(frozen=True)
class Assumptions:
    """Every adjustable input to the StarMind models (thermal and power).

    'frozen=True' means an Assumptions object can't be changed after it is
    created. To try a variation, make a modified copy with .with_overrides(...).
    This prevents accidentally changing a setting in one place and having it
    silently affect another.
    """

    # --- Mission ----------------------------------------------------------
    power_w: float = _param(
        250e3, "W", "Peak compute power; also the peak heat the radiator "
        "must reject",
        "SpaceX published peak compute payload, up to 250 kW [R15][R16]. "
        "All electrical power is assumed to become heat. Superseded June "
        "2026 design: 150 kW [R1]",
        positive=True, group="Mission")
    avg_load_w: float = _param(
        175e3, "W", "Average compute power",
        "SpaceX published average compute payload, 175 kW [R15][R16]. "
        "Superseded June 2026 design: 120 kW [R1]",
        positive=True, group="Mission")
    altitude_km: float = _param(
        575.0, "km", "Circular orbit altitude",
        "Reported operating altitude, about 600 km [R2] (secondary source); "
        "FCC-authorized shells span 500 to 1,002 km [R4]",
        positive=True, group="Mission")
    ltan_hours: float = _param(
        6.0, "hours", "Local time of the orbit's ascending node on the "
        "sun-synchronous orbit (6 = dawn-dusk)",
        "Author's assumption. SpaceX says sun-synchronous orbit for "
        "'continuous solar power' [R1] but has not published the local time; "
        "dawn-dusk keeps the Sun angle high [R19]",
        min_value=0.0, max_value=24.0, group="Mission")
    vehicle_kw_per_ton: float = _param(
        75.0, "kW/ton", "Published vehicle efficiency (compute power per "
        "tonne of whole satellite)",
        "SpaceX published figure, 75 kW per ton [R16]; the reference power "
        "(peak or average) is not stated. Superseded June design: 70 [R1]",
        positive=True, group="Mission")

    # --- Radiator and thermal --------------------------------------------
    rad_area_m2: float = _param(
        160.0, "m²", "Area of ONE face of the radiator (both faces radiate)",
        "SpaceX published 160 m² deployable liquid radiator [R15]. At 250 kW "
        "that is about 1,560 W/m² [R18]. Superseded June design: 110 m² "
        "[R2][R3]",
        positive=True, group="Radiator and thermal")
    rad_nadir_angle_deg: float = _param(
        90.0, "deg", "Angle between radiator face normal and straight down "
        "(90 = vertical blade, 0 or 180 = horizontal plate)",
        "Design choice. SpaceX describes radiators held edge-on to the Sun "
        "[R3]", min_value=0.0, max_value=180.0,
        group="Radiator and thermal")
    t_junction_limit_c: float = _param(
        95.0, "°C", "Maximum allowed GPU junction temperature",
        "Author's assumption; UNVERIFIED. No official limit found for the "
        "Rubin GPUs. NVIDIA lists 88 to 90 °C maximum GPU temperature for "
        "recent GeForce cards [R13]; one analyst infers 80 to 90 °C chip "
        "junction temperatures for AI1 [R22]",
        min_value=-100.0, max_value=300.0, group="Radiator and thermal")
    dt_junction_to_rad_k: float = _param(
        30.0, "K", "Temperature drop from GPU junction to radiator surface "
        "(cold plate, coolant loop, pump)",
        "Author's placeholder; needs a loop design. For reference, NVIDIA "
        "validates 45 °C coolant inlet in its liquid-cooled racks [R12]",
        positive=True, group="Radiator and thermal")
    emissivity: float = _param(
        0.90, "-", "Infrared emissivity of the radiator coating",
        "Typical white-paint radiator coating value; NASA's radiator "
        "coating requirement is 0.9 [R8]",
        positive=True, max_value=1.0, group="Radiator and thermal")
    solar_absorptivity: float = _param(
        0.15, "-", "Solar absorptivity of the coating (beginning of life; "
        "end-of-life will be higher)",
        "Author's beginning-of-life value. NASA radiator coating requirement "
        "is 0.2 at start and 0.3 at end of life [R8]; degradation is "
        "reviewed in [R9]",
        min_value=0.0, max_value=1.0, group="Radiator and thermal")
    rad_mass_kg: float = _param(
        975.0, "kg", "Radiator structure mass",
        "Author's assumption; no published figure. SpaceX quotes 75 kW per "
        "ton of vehicle [R16]",
        positive=True, group="Radiator and thermal")
    coolant_mass_kg: float = _param(
        45.0, "kg", "Coolant mass in the loop",
        "Author's assumption; no published figure. SpaceX quotes 75 kW per "
        "ton of vehicle [R16]",
        positive=True, group="Radiator and thermal")
    server_mass_kg: float = _param(
        520.0, "kg", "Server/GPU hardware mass that shares the thermal swing",
        "Author's assumption; no published figure. SpaceX quotes 75 kW per "
        "ton of vehicle [R16]",
        positive=True, group="Radiator and thermal")
    rad_cp_j_kg_k: float = _param(
        900.0, "J/(kg·K)", "Specific heat of the radiator structure",
        "UNVERIFIED general handbook value for aluminum alloys; "
        "citation still needed",
        positive=True, group="Radiator and thermal")
    coolant_cp_j_kg_k: float = _param(
        4700.0, "J/(kg·K)", "Specific heat of the coolant",
        "Liquid ammonia is 4.74 kJ/(kg·K) at 20 °C [R10]. SpaceX has not "
        "named its coolant; ammonia is used on ISS external loops [R11] "
        "and is a plausible guess [R14]",
        positive=True, group="Radiator and thermal")
    server_cp_j_kg_k: float = _param(
        600.0, "J/(kg·K)", "Lumped specific heat of the server hardware",
        "Author's lumped estimate; not sourced",
        positive=True, group="Radiator and thermal")

    # --- Environment ------------------------------------------------------
    solar_flux_w_m2: float = _param(
        1361.0, "W/m²", "Solar constant at Earth's distance",
        "Standard solar constant, 1361 W/m² [R7]",
        positive=True, group="Environment")
    earth_albedo: float = _param(
        0.30, "-", "Average fraction of sunlight Earth reflects",
        "NASA nominal value 0.30, with a 0.25 to 0.35 range [R5][R6]",
        min_value=0.0, max_value=1.0, group="Environment")
    earth_ir_w_m2: float = _param(
        237.0, "W/m²", "Average infrared emission of Earth",
        "NASA nominal value, 237 W/m² [R5]",
        positive=True, group="Environment")

    # --- Power system -----------------------------------------------------
    array_rated_w: float = _param(
        210e3, "W", "Solar array rated output in full sunlight (treated as "
        "beginning of life)",
        "SpaceX published 210 kW solar array [R15][R16]. Whether this is "
        "start-of-life, end-of-life or an orbit average is not stated",
        positive=True, group="Power system")
    array_specific_power_w_m2: float = _param(
        250.0, "W/m²", "Array output per square metre of array",
        "SpaceX design assumption, 250 W/m² [R15][R16]",
        positive=True, group="Power system")
    array_degradation_per_year: float = _param(
        0.0275, "per year", "Fractional loss of array output per year in orbit",
        "Author's assumption. A triple-junction-cell mission study uses "
        "2.75% per year [R20]; SpaceX's silicon cells may differ",
        min_value=0.0, max_value=0.2, group="Power system")
    design_life_years: float = _param(
        5.0, "years", "Satellite design life used to find end-of-life array "
        "output",
        "Author's assumption; SpaceX has not published a design life",
        positive=True, group="Power system")
    array_areal_density_kg_m2: float = _param(
        1.0, "kg/m²", "Mass of solar array per square metre (cells, "
        "substrate, deployment structure)",
        "Author's placeholder; UNVERIFIED. No published figure",
        positive=True, group="Power system")
    battery_dod_max: float = _param(
        0.30, "-", "Maximum battery depth of discharge per orbit",
        "Typical LEO range is 10 to 40% depth of discharge at about 5,500 "
        "cycles per year [R21]",
        positive=True, max_value=1.0, group="Power system")
    battery_round_trip_eff: float = _param(
        0.90, "-", "Battery round-trip efficiency (energy out / energy in)",
        "Author's assumption; UNVERIFIED",
        positive=True, max_value=1.0, group="Power system")
    battery_specific_energy_wh_kg: float = _param(
        150.0, "Wh/kg", "Battery energy per kilogram, pack level",
        "Author's assumption; UNVERIFIED. SpaceX has not disclosed battery "
        "capacity [R17]",
        positive=True, group="Power system")
    eclipse_load_fraction: float = _param(
        1.0, "-", "Fraction of the average compute power kept running while "
        "in Earth's shadow (1 = no throttling)",
        "Author's assumption; throttling is a design option SpaceX has not "
        "described",
        positive=True, max_value=1.0, group="Power system")
    peak_duration_min: float = _param(
        30.0, "min", "How long the satellite must sustain peak compute power "
        "in one stretch",
        "Author's assumption. SpaceX has not disclosed how long peak power "
        "can be sustained [R17]",
        positive=True, group="Power system")

    # --- Debris and collisions --------------------------------------------
    constellation_size: float = _param(
        1e6, "satellites", "Total satellites in the full constellation",
        "FCC-authorized maximum, 1,000,000 satellites in six shells, with "
        "the full count due by November 2040 [R26][R27]. Split equally "
        "across the six shells here (the split is not published)",
        positive=True, group="Debris and collisions")
    shell_thickness_km: float = _param(
        50.0, "km", "Thickness of each orbital shell",
        "FCC order: shells each spanning 50 km [R26]. The nominal altitude "
        "ranges listed in the order header are narrower (18 to 37 km) [R27]; "
        "narrower shells mean higher density and more risk",
        positive=True, group="Debris and collisions")
    satellite_mass_kg: float = _param(
        2333.0, "kg", "Mass of one satellite",
        "Derived: 175 kW average / 75 kW per ton = 2,333 kg [R16]; 3,333 kg "
        "if the 75 kW/ton refers to peak power; a docket filing reportedly "
        "cites an envelope up to 4,000 kg [R17]",
        positive=True, group="Debris and collisions")
    drag_coefficient: float = _param(
        2.2, "-", "Atmospheric drag coefficient",
        "Standard value for compact satellites and flat plates in free "
        "molecular flow; the default in common debris-assessment tools. "
        "Not re-verified in this project",
        positive=True, group="Debris and collisions")
    min_drag_area_m2: float = _param(
        30.0, "m²", "Cross-section of a dead satellite that stays sun-pointing "
        "(arrays and radiator edge-on to its direction of travel)",
        "Author's placeholder; UNVERIFIED. Bus and edge-on arrays only; no "
        "published dimensions",
        positive=True, group="Debris and collisions")
    failure_rate_per_year: float = _param(
        8e-4, "per sat-year", "Fraction of active satellites per year that "
        "lose the ability to maneuver (cannot dispose of themselves)",
        "Derived from Starlink: 4 disposal failures in the 6-month report "
        "period [R23] on a fleet of roughly 10,000 [R24] is about 8e-4 per "
        "satellite-year. Rough (factor of 2). Starmind's own rate is unknown "
        "and its harsher environment may raise it",
        min_value=0.0, max_value=1.0, group="Debris and collisions")
    relative_velocity_km_s: float = _param(
        10.0, "km/s", "Typical relative speed between objects in LEO",
        "Representative speed used with the NASA Standard Breakup Model "
        "[R28]",
        positive=True, group="Debris and collisions")
    background_density_10cm_per_km3: float = _param(
        5.4e-8, "per km³", "Average spatial density of objects larger than "
        "10 cm in LEO",
        "Derived: 68,450 objects [R25] spread over the volume of LEO between "
        "200 and 2,000 km (1.27e12 km³). ESA shows the real density varies "
        "by about an order of magnitude with altitude, peaking near 800 km "
        "[R25]",
        positive=True, group="Debris and collisions")
    background_density_1cm_per_km3: float = _param(
        1.2e-6, "per km³", "Average spatial density of objects larger than "
        "1 cm in LEO",
        "Derived: 1.5 million objects from 1 to 10 cm plus the larger ones "
        "[R25] over the same volume. Same altitude caveat as above",
        positive=True, group="Debris and collisions")
    avoidance_success: float = _param(
        0.9999, "-", "Fraction of conjunctions with trackable objects that "
        "an active satellite successfully avoids",
        "Proxy from Starlink: 22 events in six months where the targeted "
        "risk reduction was not achieved, against 207,152 maneuvers [R23]",
        positive=True, max_value=1.0, group="Debris and collisions")
    lethal_fraction_small_hits: float = _param(
        0.16, "-", "Fraction of hits by 1 to 10 cm objects that disable the "
        "satellite",
        "Author's placeholder; UNVERIFIED. Set equal to the radiator's "
        "share of the satellite cross-section (a coolant puncture disables "
        "it); array hits assumed survivable",
        min_value=0.0, max_value=1.0, group="Debris and collisions")
    license_years: float = _param(
        15.0, "years", "Operating period over which derelict satellites "
        "accumulate",
        "FCC license term, 15 years from the first certified satellite "
        "[R26]. Assumes the full constellation flies the whole period "
        "(an upper bound: deployment runs to 2040)",
        positive=True, group="Debris and collisions")

    # --- Astronomy --------------------------------------------------------
    per_area_magnitude: float = _param(
        12.38, "mag", "Normalized brightness of 1 m² of satellite surface at "
        "1,000 km range (larger = fainter; default matches Starlink Mini)",
        "Scaled from Starlink Mini measured magnitude 7.22 at 1,000 km over "
        "116 m² surface area (7.22 + 2.5 log10(116) = 12.38) [R31][R32]",
        positive=True, group="Astronomy")
    sso_ltan_spread_hours: float = _param(
        0.0, "hours", "Total spread in local time of ascending node across "
        "sun-synchronous orbital planes (centered on ltan_hours)",
        "Author's assumption for multi-plane dawn-dusk SSO spacing around "
        "the 06:00 terminator [R19]",
        min_value=0.0, max_value=24.0, group="Astronomy")
    observer_latitude_deg: float = _param(
        -30.24, "deg", "Geodetic latitude of the reference ground observatory "
        "(negative = South; default is Vera C. Rubin Observatory, Cerro Pachón)",
        "Vera C. Rubin Observatory latitude, 30.24° S [R34]",
        min_value=-90.0, max_value=90.0, group="Astronomy")
    observer_min_elevation_deg: float = _param(
        20.0, "deg", "Minimum elevation angle above the horizon for "
        "astronomical observations",
        "Typical survey telescope pointing floor (airmass ≤ 2 corresponds to "
        "30° elevation) [R34]",
        min_value=0.0, max_value=90.0, group="Astronomy")
    brightness_scatter_mag: float = _param(
        0.5, "mag", "Standard deviation of random frame-to-frame apparent "
        "magnitude variation (attitude and phase-angle scatter)",
        "Author's assumption based on observed LEO constellation photometric "
        "scatter around mean zenith trends [R31][R32]",
        min_value=0.0, max_value=5.0, group="Astronomy")

   
    # --- Numerical settings (not physical assumptions) --------------------
    steps: int = _param(
        720, "-", "Time steps per orbit", "Numerical setting",
        min_value=36, group="Numerical settings")
    n_orbits: int = _param(
        5, "-", "Orbits simulated before the final orbit is reported "
        "(lets the temperature settle)", "Numerical setting",
        min_value=1, group="Numerical settings")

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
    def with_overrides(self, **changes) -> "Assumptions":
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
    def from_dict(cls, data: Dict[str, Any]) -> "Assumptions":
        """Build from a dictionary. Missing names use defaults, so a config
        file only needs to list the values you want to change. Keys starting
        with an underscore (like "_comment") are ignored."""
        data = {k: v for k, v in data.items() if not k.startswith("_")}
        return cls().with_overrides(**data)

    @classmethod
    def from_json(cls, path: Union[str, Path]) -> "Assumptions":
        with open(path, "r", encoding="utf-8") as fh:
            return cls.from_dict(json.load(fh))

    def to_json(self, path: Union[str, Path]) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)
            fh.write("\n")


# Older name, kept so existing code and notes that say "ThermalAssumptions"
# keep working. New code should use Assumptions.
ThermalAssumptions = Assumptions


# ---------------------------------------------------------------------------
# References cited in the source column. Edit here; docs are regenerated.
# ---------------------------------------------------------------------------
REFERENCES = {
    "R1": ("SpaceX, StarMind AI1 page (primary source). The copy I could "
           "retrieve shows the SUPERSEDED June 2026 design: 150 kW peak / "
           "120 kW average, 70 kW per ton, 70 m wingspan, 20 m height. "
           "SpaceX has since revised the page (see R15, R16).",
           "https://new.spacex.com/spacexai/starmind"),
    "R2": ("Notebookcheck, 11 Jul 2026 (secondary, cites SpaceX): June "
           "design had 110 m² liquid radiators; satellites expected to "
           "operate around 600 km.",
           "https://www.notebookcheck.net/SpaceX-lists-AI1-satellite-cooling-specs-for-Starmind-data-center-in-space.1340218.0.html"),
    "R3": ("Aviation Week (secondary): Musk's June 2026 AI1 presentation. "
           "Radiators emit from both sides, held edge-on to the Sun; quoted "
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
    "R15": ("Wikipedia, Starmind (satellite) (secondary; cites SpaceX's page "
            "as retrieved 30 Oct 2026): AI1 has a 75 m wingspan, 30 m "
            "height, 210 kW solar array, 160 m² deployable liquid radiator, "
            "and compute rated up to 250 kW peak and 175 kW average; the "
            "design assumes 250 W/m² array output. Describes the 150/120 kW "
            "figures as an earlier draft.",
            "https://en.wikipedia.org/wiki/Starmind_(satellite)"),
    "R16": ("NextBigFuture, Nov 2026 (secondary): lists SpaceX's current "
            "published figures (250 kW peak, 175 kW average, 75 kW per ton, "
            "210 kW array at 250 W/m²) and notes that the specifications "
            "changed from 120/150 kW at 70 kW per ton.",
            "https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html"),
    "R17": ("Converge Digest, Dec 2026 (secondary; snippet only, site "
            "blocked automated access): the published peak draw is 40 kW "
            "above the stated array rating; battery capacity and how long "
            "peak can be sustained are undisclosed.",
            "https://convergedigest.com/fcc-spacex-starmind-orbital-ai-satellites/"),
    "R18": ("Medium, A. Kumar (secondary, analysis): 160 m² for 250 kW is "
            "about 1,562 W/m²; array of 210 kW at 250 W/m² is 840 m².",
            "https://medium.com/@asish_kumar/nvidia-and-spacex-want-72-gpus-in-orbit-by-2027-each-satellite-will-be-wider-than-a-747-1f326f59ec64"),
    "R19": ("arXiv 2610.32260, Heterogeneous Space Data Centers: in a "
            "dawn-dusk sun-synchronous orbit the beta angle stays near 80°, "
            "above the 65.2° needed to avoid Earth's shadow; LEO eclipses "
            "last up to 35 min per 98-min orbit at 650 km.",
            "https://arxiv.org/pdf/2610.32260"),
    "R20": ("arXiv 1701.05354, ADONIS mission proposal: triple-junction "
            "cells with 2.75% yearly degradation.",
            "https://arxiv.org/pdf/1701.05354"),
    "R21": ("Borthomieu, as summarized in an open-access battery study: LEO "
            "satellite batteries see about 5,500 cycles per year with a "
            "cycle depth of 10 to 40% of charge.",
            "https://core.ac.uk/download/344944012.pdf"),
    "R22": ("Deep|Space Compute (analyst Substack, secondary): working "
            "backward from the published 160 m² radiator, infers a radiator "
            "surface of about 65 to 75 °C and chip junction temperatures of "
            "80 to 90 °C. SpaceX has not disclosed operating temperature.",
            "https://fundaai.substack.com/p/deepspace-compute-spcx-could-reach"),
    "R23": ("SpaceX, Gen 1 and Gen 2 Starlink semi-annual status report to the "
            "FCC, 1 July 2026 (primary source), covering 1 Dec 2025 to 31 May "
            "2026: maneuver threshold 3e-7 collision probability; 65,137 Gen 1 "
            "and 142,015 Gen 2 maneuvers (36 and 46 per satellite per year); 22 "
            "avoidance outage events; 4 disposal failures; Gen 2 failed-satellite "
            "example with area-to-mass 0.075 decaying in 0.81 years from 462 km.",
            "https://api-prod.fcc.gov/icfs-attachment/exp/api/v1/bff0244acfb947505791bf252f851ce6"),
    "R24": ("Cité de l'espace, 16 Jul 2026 (secondary): Starlink performed "
            "over 355,000 avoidance maneuvers from June 2025 to May 2026; "
            "fleet grew to over 10,000 satellites by June 2026.",
            "https://en.cite-espace.com/space-news/starlink-more-than-355000-collision-avoidance-maneuvers-in-one-year/"),
    "R25": ("ESA, Annual Space Environment Report, issue 10.1, 8 Sep 2026 "
            "(primary): 68,450 objects over 10 cm, 1.5 million from 1 to 10 cm, "
            "230 million from 1 mm to 1 cm; 25,060 catalogued objects and "
            "about 8,750 tonnes in LEO; collisions among existing debris "
            "projected to add debris even with no further launches; ESA's "
            "5-year disposal standard with a 1e-3 collision-probability "
            "limit.",
            "https://www.sdo.esoc.esa.int/environment_report/Space_Environment_Report_latest.pdf"),
    "R26": ("Spaceflight Now, 26 Nov 2026 (secondary, quotes FCC Order DA "
            "26-1273, 25 Nov 2026): up to 1 million satellites in shells each "
            "spanning 50 km from 500 to 1,002 km; debris plan accepted only "
            "below 600 km; five-year reentry rule waiver deferred; 15-year "
            "license; deployment milestones to 2040.",
            "https://spaceflightnow.com/2026/11/26/fcc-green-lights-spacexs-plan-to-launch-1-million-starmind-data-center-satellites/"),
    "R27": ("NEOTEO and PPC Land (secondary, reporting the FCC order header): "
            "six nominal shells: 550-568 km (26-32°), 565-585 km (97.7°), "
            "686-718 km (30°), 707-744 km (97.2°), 946-978 km (30°) and "
            "967-1,002 km (99.4°).",
            "https://www.neoteo.com/en/what-the-fcc-authorized-for-spacexs-orbital-data-center-system"),
    "R28": ("NASA Standard Breakup Model (Johnson et al. 2001, Advances in "
            "Space Research 28), as implemented in arXiv 2111.12196: fragments "
            "larger than Lc number 0.1 M^0.75 Lc^-1.71; a collision is "
            "catastrophic above 40 J/g; M is the total mass if catastrophic. "
            "Representative impact speed 10 km/s.",
            "https://arxiv.org/pdf/2111.12196"),
    "R29": ("pymsis: Python interface to the NRLMSIS 2.x empirical "
            "atmosphere model, used to generate the density table in "
            "src/starmind/data (see scripts/make_density_table.py).",
            "https://pypi.org/project/pymsis/"),
    "R30": ("BlueWalker 3 / Starlink Mini brightness comparison table "
            "(citation details to be filled from Claude's reference list).",
            "https://example.com"),
    "R31": ("Starlink Mini and V1 photometric brightness measurements "
            "(citation details to be filled from Claude's reference list).",
            "https://example.com"),
    "R32": ("IAU Centre for the Protection of the Dark and Quiet Sky (CPS) "
            "recommended satellite brightness limits (mag 6 naked-eye, mag 7 "
            "professional research).",
            "https://iau.org"),
    "R33": ("Vera C. Rubin Observatory satellite streak impact simulation "
            "(up to 80% of pointings affected on some nights).",
            "https://lsst.org"),
    "R34": ("Vera C. Rubin Observatory / LSST camera specifications (3.5° FOV, "
            "15 s exposures, Cerro Pachón site).",
            "https://lsst.org"),
    "R35": ("IAU / SatHub brightness recommendations for professional "
            "astronomical surveys (magnitude 7 threshold).",
            "https://iau.org"),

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
        "Source labels: **Author's assumption** means the value is the project "
        "author's choice, with any relevant published figure noted beside it. "
        "**UNVERIFIED** means a citation is still needed. Bracketed codes like "
        "[R1] refer to the reference list at the bottom.",
        "",
        "> **About the SpaceX figures.** SpaceX revised the AI1 design between "
        "June and October 2026. The defaults follow the **current** published "
        "figures (250 kW peak / 175 kW average, 160 m² radiator, 210 kW "
        "array). The June 2026 figures are available as "
        "`config/june_2026_design.json`.",
    ]
    for group in GROUP_ORDER:
        rows = [f for f in fields(Assumptions) if f.metadata["group"] == group]
        if not rows:
            continue
        lines += [
            "",
            f"## {group}",
            "",
            "| Name | Default | Units | Allowed range | Description | Source |",
            "|------|---------|-------|---------------|-------------|--------|",
        ]
        for f in rows:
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
        "`config/average_load_175kw.json` (SpaceX average load), "
        "`config/june_2026_design.json` (the superseded June 2026 design) and "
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
    Assumptions().to_json(root / "config" / "default_assumptions.json")
    print("Wrote docs/assumptions.md and config/default_assumptions.json")


if __name__ == "__main__":
    if "--write-docs" in sys.argv:
        write_docs()
    else:
        print(assumptions_markdown())
