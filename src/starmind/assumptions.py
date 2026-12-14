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
GROUP_ORDER = ["Mission", "Radiator and thermal", "Environment",
               "Power system", "Debris and collisions", "Astronomy",
               "Terrestrial and cost", "Re-entry and atmosphere",
               "Radiation", "Numerical settings"]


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
        575.0, "km", "Circular orbit altitude of the first (lowest) "
        "sun-synchronous shell",
        "Middle of the FCC-authorized 565-585 km sun-synchronous shell, "
        "inclination 97.7° [R27]. An earlier press report put operations at "
        "about 600 km [R2]. All six authorized shells span 550 to 1,002 km "
        "[R4][R27]",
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

    # --- Astronomy ----------------------------------------------------------
    per_area_magnitude: float = _param(
        12.38, "mag", "Brightness of one square metre of satellite surface "
        "seen from 1,000 km (a larger number is fainter). The default is the "
        "value measured for Starlink Mini, which uses brightness mitigation",
        "Derived from observations: Starlink Mini has a mean magnitude of "
        "7.22 at 1,000 km and a surface area of 116 m², giving 12.38 per m² "
        "[R31][R32]. Unmitigated Starlink V1 gives 9.44 [R31][R32]; the "
        "very bright BlueWalker 3 gives about 7.6 [R30]. AI1's own value is "
        "not published",
        min_value=0.0, max_value=30.0, group="Astronomy")
    brightness_scatter_mag: float = _param(
        0.8, "mag", "Spread in brightness between sightings of the same kind "
        "of satellite (phase angle, orientation)",
        "Starlink Mini standard deviation is 0.83 mag [R31]",
        min_value=0.0, max_value=3.0, group="Astronomy")
    observer_latitude_deg: float = _param(
        -30.24, "deg", "Latitude of the observer for sky counts",
        "Cerro Pachón, Chile, the site of Rubin Observatory [R33]",
        min_value=-90.0, max_value=90.0, group="Astronomy")
    observer_min_elevation_deg: float = _param(
        20.0, "deg", "Lowest elevation above the horizon counted as visible",
        "Rubin Observatory's lowest pointing elevation (roughly 20°) [R33]",
        min_value=0.0, max_value=89.0, group="Astronomy")
    sso_ltan_spread_hours: float = _param(
        0.0, "hours", "Spread of orbit-plane local times around dawn-dusk "
        "within the sun-synchronous shells (0 = all planes at dawn-dusk, 12 = "
        "planes spread over every local time)",
        "Author's assumption. SpaceX says sun-synchronous orbits are used for "
        "continuous sunlight [R1]; the plane layout is not published. The "
        "Rubin and ESO studies spread satellites over many planes [R33][R34]",
        min_value=0.0, max_value=12.0, group="Astronomy")

    # --- Terrestrial footprint and cost -------------------------------------
    satellites_per_launch: float = _param(
        36.0, "satellites", "Satellites carried by one Starship launch",
        "Reported range of 30 to 43 AI1 satellites per Starship [R48]; the "
        "midpoint is used. (A 2,333 kg satellite and 125 t payload would "
        "allow up to 53 by mass [R36].)",
        positive=True, group="Terrestrial and cost")
    launch_co2_t_per_launch: float = _param(
        2830.0, "t CO₂", "Carbon dioxide emitted per Starship launch, life "
        "cycle (97% is propellant combustion)",
        "Life cycle assessment: 2.83 kt per launch for 4,600 t of propellant "
        "[R36]. An FAA/NASA environmental assessment is reported to give "
        "about 3,500 t CO₂-equivalent [R37]",
        positive=True, group="Terrestrial and cost")
    launch_climate_multiplier: float = _param(
        1.0, "-", "Multiplier on launch CO₂ for non-CO₂ climate effects "
        "(black carbon, stratospheric water vapor); 1 = CO₂ only",
        "Author's placeholder; UNVERIFIED. These effects cannot yet be "
        "characterized reliably [R38]; one study finds methane-fueled "
        "fleets 2 to 5 times more damaging than hydrogen ones [R38]",
        positive=True, max_value=20.0, group="Terrestrial and cost")
    deployment_years: float = _param(
        13.0, "years", "Years over which the constellation is built "
        "(2027 to the FCC's November 2040 deadline)",
        "FCC order deadline of November 2040 [R26]; first AI1 launches "
        "planned for 2027 [R15]",
        positive=True, group="Terrestrial and cost")
    aluminum_mass_fraction: float = _param(
        0.30, "-", "Fraction of satellite mass that is aluminum",
        "A typical satellite is 15 to 40% aluminum; 30% is used in the "
        "re-entry study [R39]. AI1's value is not published",
        min_value=0.0, max_value=1.0, group="Terrestrial and cost")
    alumina_yield_per_kg_aluminum: float = _param(
        0.40, "kg/kg", "Aluminum oxide nanoparticles produced per kg of "
        "aluminum burned up on re-entry",
        "Derived: a 250 kg satellite with 30% aluminum (75 kg) makes about "
        "30 kg of aluminum oxide, and 912 t of aluminum a year gives 360 t "
        "of oxide, both 0.4 [R39]. Full conversion would give 1.89; why the "
        "study's value is lower is not stated in the summaries I could read",
        min_value=0.0, max_value=1.9, group="Terrestrial and cost")
    ground_pue: float = _param(
        1.2, "-", "Power usage effectiveness of the ground data center "
        "(total power / computing power)",
        "Google fleet average 1.09 (2025), Microsoft 1.17, industry survey "
        "average 1.54 [R42]. 1.2 is a modern hyperscale figure with margin",
        min_value=1.0, max_value=3.0, group="Terrestrial and cost")
    grid_carbon_kg_per_kwh: float = _param(
        0.43, "kg CO₂/kWh", "Carbon intensity of the electricity powering the "
        "ground data center",
        "Derived: data centers emitted about 180 Mt CO₂ using 415 TWh in "
        "2024, about 0.43 kg per kWh [R40][R41]",
        min_value=0.0, max_value=1.5, group="Terrestrial and cost")
    ground_capex_per_kw: float = _param(
        10000.0, "$/kW", "Capital cost of ground data center infrastructure "
        "per kW of computing power (building, power, cooling; excluding "
        "computers)",
        "Low end of the $10,000 to $40,000 per kW range used in a JPL study "
        "[R43]",
        positive=True, group="Terrestrial and cost")
    ground_life_years: float = _param(
        15.0, "years", "Life over which the ground infrastructure is "
        "written off",
        "Author's assumption; UNVERIFIED",
        positive=True, group="Terrestrial and cost")
    electricity_price_per_kwh: float = _param(
        0.07, "$/kWh", "Price of electricity for the ground data center",
        "Author's assumption. Consistent with the $570 to $3,000 per kW-year "
        "of US data center power spend cited in [R44]",
        min_value=0.0, max_value=1.0, group="Terrestrial and cost")
    launch_cost_per_kg: float = _param(
        650.0, "$/kg", "Price to launch one kilogram to orbit",
        "One launch-cost model's 2027 Starship base case, about $650/kg, "
        "falling toward $300/kg in 2028 [R45]. No Starship customer price "
        "has been published. Falcon 9 today is about $2,700 to $3,400/kg "
        "[R43][R46]",
        min_value=0.0, group="Terrestrial and cost")
    spacecraft_build_cost_per_kw: float = _param(
        8000.0, "$/kW", "Cost to build the satellite per kW of computing "
        "power, excluding the computers",
        "About $8 million per MW for spacecraft systems in Google's "
        "Suncatcher analysis, as summarized in [R47] (secondary)",
        min_value=0.0, group="Terrestrial and cost")

    # --- Re-entry and atmosphere ------------------------------------------
    alumina_particle_diameter_nm: float = _param(
        50.0, "nm", "Typical diameter of the aluminum oxide particles formed "
        "on re-entry",
        "Author's placeholder inside the 1 to 100 nm range of the re-entry "
        "study [R39]. Re-entry metals measured in the stratosphere sit in "
        "particles larger than about 120 nm, probably after clumping or "
        "joining sulfate droplets [R53]. Size is the largest single "
        "unknown in the surface-area estimate",
        positive=True, min_value=1.0, max_value=2000.0,
        group="Re-entry and atmosphere")
    alumina_density_kg_m3: float = _param(
        3950.0, "kg/m³", "Density of the aluminum oxide particles",
        "Author's assumption; UNVERIFIED. Bulk alpha-alumina is about 3,950 "
        "kg/m³ (a standard materials value not checked here); amorphous and "
        "gamma forms are lighter, which would raise the surface area per kg",
        positive=True, min_value=1500.0, max_value=4000.0,
        group="Re-entry and atmosphere")
    alumina_fraction_reaching_layer: float = _param(
        1.0, "-", "Fraction of the aluminum oxide that ends up in the "
        "stratospheric aerosol layer",
        "Author's placeholder; UNVERIFIED. 1.0 is an upper bound. The "
        "particles form at 50 to 85 km and may take up to 30 years to drift "
        "down [R39], although a model finds accumulation near the poles "
        "within months to two years [R50]",
        min_value=0.0, max_value=1.0, group="Re-entry and atmosphere")
    alumina_residence_years: float = _param(
        2.0, "years", "How long particles stay in the aerosol layer before "
        "falling out or being removed",
        "Author's placeholder; UNVERIFIED. An MIT thesis finds 1 to 2 years "
        "[R49]; the re-entry ozone study implies far longer persistence "
        "[R39]. Particle clumping and sinking are not modeled",
        positive=True, min_value=0.1, max_value=50.0,
        group="Re-entry and atmosphere")
    aerosol_layer_bottom_km: float = _param(
        15.0, "km", "Bottom of the layer where re-entry aerosol accumulates",
        "Re-entry aerosol is modeled to accumulate at about 15 to 30 km "
        "poleward of 40° [R53]",
        positive=True, max_value=50.0, group="Re-entry and atmosphere")
    aerosol_layer_top_km: float = _param(
        30.0, "km", "Top of the layer where re-entry aerosol accumulates",
        "Same as the bottom of the layer [R53]",
        positive=True, max_value=60.0, group="Re-entry and atmosphere")
    aerosol_zone_min_latitude_deg: float = _param(
        40.0, "deg", "Latitude poleward of which (both hemispheres) the "
        "aerosol is assumed to accumulate",
        "Aircraft measurements and modeling put re-entry aerosol poleward of "
        "about 40° [R53]; a modeling study has it building up near both "
        "poles [R50]",
        min_value=0.0, max_value=89.0, group="Re-entry and atmosphere")
    background_aerosol_sad_um2_cm3: float = _param(
        0.75, "µm²/cm³", "Surface area of the natural stratospheric aerosol "
        "(mostly sulfuric acid droplets) per volume of air, in quiet "
        "conditions",
        "Derived by the author from the quiet-period size distribution in "
        "[R56] (5 to 10 particles per cm³, median radius 0.07 µm, spread "
        "1.6 to 1.8), which gives about 0.5 to 1.2 µm²/cm³. The satellite "
        "retrieval of this quantity is uncertain by at least a factor of 2 "
        "[R57]",
        positive=True, min_value=0.01, max_value=100.0,
        group="Re-entry and atmosphere")

    # --- Radiation ----------------------------------------------------------
    radiation_shield_mm_al: float = _param(
        10.0, "mm", "Aluminum-equivalent shielding around the chips",
        "Google's Project Suncatcher TPU test used 10 mm aluminum equivalent "
        "[R61]. AI1's shielding is not published; a trade report says the "
        "Nvidia rack has 'extra radiation shielding' [R66]. UNVERIFIED for AI1",
        positive=True, max_value=100.0, group="Radiation")
    proton_solar_max_weight: float = _param(
        0.5, "-", "Share of the trapped-proton environment taken from solar-maximum "
        "conditions (0 = all solar minimum, the conservative end)",
        "Author's choice; UNVERIFIED. The trapped proton belt at satellite "
        "altitudes is largest at solar minimum and smaller at solar maximum "
        "(AP-8 models [R64]); a 5-year life spans about half a solar cycle",
        min_value=0.0, max_value=1.0, group="Radiation")
    chip_tid_tolerance_rad: float = _param(
        2000.0, "rad(Si)", "Total dose at which the chips start to misbehave",
        "Google's Trillium TPU: memory irregularities began at 2 krad(Si), "
        "no hard failures up to 15 krad(Si) on one chip [R60]. Nvidia has "
        "not published Rubin figures; Nvidia says the space system uses "
        "radiation-tolerant parts [R65]. UNVERIFIED for Rubin",
        positive=True, group="Radiation")
    gpus_per_satellite: int = _param(
        72, "-", "GPUs in one satellite's compute rack",
        "Nvidia Vera Rubin NVL72 has 72 Rubin GPUs and 36 Vera CPUs, adapted "
        "for orbit [R65]",
        min_value=1, group="Radiation")
    gpu_see_cross_section_cm2: float = _param(
        1.0e-9, "cm²", "Upset cross-section of one GPU for energetic protons",
        "Placeholder from another chip: NASA's 200 MeV proton test of the "
        "Nvidia Jetson TX2 gave an average of 1.0e-9 cm² per device, range "
        "2.5e-10 to 4.2e-9 [R62]. Rubin and its HBM memory are not tested "
        "publicly. UNVERIFIED",
        positive=True, group="Radiation")
    see_threshold_mev: float = _param(
        20.0, "MeV", "Lowest proton energy (at the chip) counted as causing upsets",
        "Author's placeholder; UNVERIFIED. Protons cause upsets mainly "
        "through nuclear reactions at tens of MeV and above; modern small "
        "memory cells can also upset at lower energies",
        positive=True, max_value=400.0, group="Radiation")
    see_uncorrected_fraction: float = _param(
        0.05, "-", "Fraction of upsets that error correction cannot fix",
        "Author's placeholder; UNVERIFIED. NASA saw functional interrupts "
        "that needed a power cycle in every run of the Jetson TX2 test but "
        "did not report counts [R62]",
        min_value=0.0, max_value=1.0, group="Radiation")
    see_recovery_minutes: float = _param(
        5.0, "minutes", "GPU time lost for each upset that is not corrected",
        "Author's placeholder; UNVERIFIED. Covers noticing the fault, "
        "resetting and restarting the job",
        positive=True, group="Radiation")
    shielded_area_m2: float = _param(
        5.0, "m²", "Surface area of the shield around the compute rack",
        "Author's placeholder; UNVERIFIED. An NVL72 rack is about 0.6 x 1.2 "
        "x 2.2 m (about 9 m² of surface); a report says the orbital version "
        "takes about a third of the space [R67]",
        positive=True, group="Radiation")
    array_coverglass_um: float = _param(
        150.0, "µm", "Thickness of the cover glass over the solar cells",
        "Author's placeholder; UNVERIFIED. Typical space cover glass is "
        "about 100 to 150 µm; SpaceX has not published its array design",
        positive=True, max_value=2000.0, group="Radiation")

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
        if self.aerosol_layer_top_km <= self.aerosol_layer_bottom_km:
            raise ValueError("aerosol_layer_top_km must be above "
                             "aerosol_layer_bottom_km.")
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
    "R30": ("Mallama et al. 2023, Starlink Generation 2 Mini satellites: "
            "photometric characterization (arXiv 2306.06657): Mini surface area "
            "116 m²; SpaceX points the arrays edge-on to Earth's limb so "
            "observers rarely see the sunlit array; the very bright "
            "BlueWalker 3 is about 143 times brighter per unit area than the "
            "Mini.",
            "https://arxiv.org/pdf/2306.06657"),
    "R31": ("Mallama 2025, Satellite constellations exceed the limits of "
            "acceptable brightness established by the IAU (arXiv 2507.00107), "
            "Table 1: mean magnitude at 1,000 km of 5.89 for Starlink V1.0 and "
            "7.22 for Starlink Mini at 550 km (apparent mean 6.36, standard "
            "deviation 0.83).",
            "https://arxiv.org/pdf/2507.00107"),
    "R32": ("Mallama et al. 2023, Assessment of brightness mitigation "
            "practices for Starlink satellites (arXiv 2309.14152): surface "
            "areas of 26.3 m² (V1) and 116.0 m² (Mini); satellites brighter "
            "than magnitude 6 are visible to the unaided eye and brighter than "
            "7 affect professional research.",
            "https://www.arxiv.org/pdf/2309.14152"),
    "R33": ("The Impact of Orbital Data Centers on the NSF-DOE Vera C. Rubin "
            "Observatory (arXiv 2610.31772): simulation of a roughly "
            "one-million-satellite constellation; up to 80% of LSST pointings "
            "contain a streak on some nights; panel glints reach magnitude 2 "
            "to 4 and diffuse reflection about 6; sun-synchronous satellites "
            "contaminate disproportionately; assumed 400 kW per satellite.",
            "https://arxiv.org/abs/2610.31772"),
    "R34": ("Large or bright satellite constellations (arXiv 2604.09427, ESO-led): "
            "simulated one million orbital data center satellites at assumed "
            "brightnesses of magnitude 7, 6 and 5 at 550 km; with magnitude 6, "
            "more than half the sky is affected 1.3 h after astronomical "
            "twilight, with more than eight trails per 300 s VLT image at "
            "zenith.",
            "https://arxiv.org/html/2604.09427v2"),
    "R35": ("SpaceDaily, 2026 (secondary): 2025 Rubin Observatory workshop "
            "reaffirmed that tracked low-Earth-orbit satellites should be no "
            "brighter than 7th AB magnitude; Tyson et al. 2020 found original "
            "Starlink satellites near magnitude 4.5.",
            "https://spacedaily.com/sd-when-spacex-described-a-million-ai-data-center-satellites-each-first-generation-craft-stretched-wider-than-a-boeing-747-and-astronomers-saw-the-same-problem-rubin-observatory-was-built-to-hate-b/"),
    "R36": ("Kukreja et al. 2026, Emissions Poised to Rocket: modeling the "
            "environmental impacts of low Earth orbit satellite "
            "constellations, Earth's Future (preprint arXiv 2504.15291): a "
            "Starship launch with 125 t payload emits about 2.83 kt CO2 (97% "
            "from propellant combustion) with 4,600 t of propellant; "
            "propellant combustion and launcher production are 60.9% and "
            "31.6% of life cycle emissions.",
            "https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2025EF006511"),
    "R37": ("The Good Climate (secondary), citing the FAA-approved SpaceX "
            "Kennedy Space Center environmental assessment: about 3,500 "
            "tonnes CO2-equivalent per Starship launch.",
            "https://thegoodclimate.substack.com/p/the-cloud-is-not-carbon-neutral-part-2cc"),
    "R38": ("Research Square preprint, What launch life cycle assessment "
            "should count for Starship-scale fleets (2026): 4,658 t of "
            "propellant per launch; re-entry, stratospheric water vapor and "
            "the black-carbon climate term cannot yet be characterized, so "
            "totals that omit them should say so.",
            "https://www.researchsquare.com/article/rs-11648857/v1"),
    "R39": ("Ferreira et al. 2024, Potential ozone depletion from satellite "
            "demise during atmospheric reentry in the era of "
            "mega-constellations, Geophysical Research Letters (atomic-scale "
            "molecular dynamics study of aluminum oxidation). As summarized "
            "in the abstract and the AGU press release (I could not read the "
            "methods): a 250 kg satellite with 30% aluminum makes about 30 kg "
            "of aluminum oxide nanoparticles, 1 to 100 nm across, mostly "
            "formed at 50 to 85 km; 17 t in 2022 (29.5% above natural "
            "aluminum); about 360 t per year for planned constellations from "
            "about 912 t of aluminum, 646% above natural levels; particles "
            "can take up to 30 years to reach the stratosphere. Oxides are "
            "described as known catalysts of chlorine activation. No error "
            "ranges are given.",
            "https://news.agu.org/press-release/satellite-megaconstellations-burn-deplete-ozone/"),
    "R40": ("IEA, Energy and AI (2025): data centers used about 415 TWh of "
            "electricity in 2024 (1.5% of the world's), projected to reach "
            "about 945 TWh by 2030.",
            "https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai"),
    "R41": ("Review of AI data center electricity demand (ScienceDirect, "
            "2026), citing the IEA: carbon emissions from data center "
            "electricity were 180 Mt in 2024, projected to reach 300 Mt by "
            "2035.",
            "https://www.sciencedirect.com/science/article/pii/S2950160126000458"),
    "R42": ("Google data center efficiency (2025 fleet-wide PUE 1.09; Uptime "
            "Institute 2025 global survey average 1.54) and Sustainability "
            "Magazine (Microsoft 1.17).",
            "https://datacenters.google/operating-sustainably"),
    "R43": ("Turyshev (NASA JPL), Orbital Data Centers: Spacecraft "
            "Constraints and Economic Viability (arXiv 2604.27197), as "
            "summarized by NextBigFuture and others (secondary): "
            "break-even launch plus build cost equals ground cost per kW "
            "divided by spacecraft kg per kW; $250/kg at 40 kg/kW and "
            "$10,000/kW; about 13.3 kg/kW for AI1 gives about $750/kg.",
            "https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html"),
    "R44": ("Google Research, Towards a future space-based, highly scalable "
            "AI infrastructure system design (Project Suncatcher, arXiv "
            "2511.19468): at $200/kg launched power could cost about $810 "
            "per kW-year, comparable to $570 to $3,000 per kW-year of US "
            "data center power spend.",
            "https://arxiv.org/pdf/2511.19468"),
    "R45": ("Mach33 Financial Group launch-cost modeling, as reported by "
            "NextBigFuture (secondary): about $650/kg in a 2027 Starship "
            "base case, about $300/kg in 2028, under $200/kg with 60 "
            "satellites per flight.",
            "https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html"),
    "R46": ("New Space Economy, Orbital Data Center Market Landscape 2026 "
            "(secondary summary of published studies): at launch prices of "
            "$600 to $7,000 per kg, orbital compute costs roughly 2.5 to 10 "
            "times more than ground; SemiAnalysis $8.64 versus $2.37 per "
            "GPU-hour; parity needs $50 to $500 per kg.",
            "https://newspaceeconomy.ca/2026/11/04/orbital-data-center-market-landscape-2026/"),
    "R47": ("Tim Harper (secondary), Space data centres at $200/kg: do the "
            "numbers work? Summarizes Google's analysis: launch at $200/kg "
            "costs $4 to $16 million per MW; spacecraft systems add about "
            "$8 million per MW before computers.",
            "https://timharper.net/space-data-centres-200-per-kg/"),
    "R48": ("Breezy Scroll (secondary, reporting the FCC order): 30 to 43 "
            "AI1 satellites per Starship launch; about 2,300 to 3,300 "
            "Starship launches needed by 2035.",
            "https://www.breezyscroll.com/space/spacex-starmind-fcc-million-satellites"),
    "R49": ("Jain 2023, On the atmospheric saliency of space debris "
            "reentries (MIT thesis): for a scenario of 13,900 satellite "
            "re-entries per year by 2040, alumina persists 1 to 2 years and "
            "gives a modest radiative forcing of about -0.2 mW/m2, though "
            "larger per re-entry than aviation per flight; more work is "
            "needed.",
            "https://dspace.mit.edu/entities/publication/3c7e75be-ab83-4f22-8e80-ed932d14218e"),
    "R50": ("Maloney, Portmann, Ross and Rosenlof, EGU General Assembly "
            "2025 abstract EGU25-3866 (NOAA and CIRES): a climate model with "
            "10 Gg (10,000 t) per year of aluminum oxide at 60 to 70 km. It "
            "accumulates near both poles over months to two years. "
            "Temperature anomalies up to 1.5 K in the high-latitude "
            "stratosphere are attributed to anomalous longwave cooling near "
            "the stratopause, and the polar vortex changes by up to 10%. The "
            "abstract reports no ozone results and says interactions between "
            "the metallic aerosol and stratospheric chemistry are not "
            "included.",
            "https://meetingorganizer.copernicus.org/EGU25/EGU25-3866.html"),
    "R51": ("Kapoor, Upadhyay, Mishra, Chakrabarty and coauthors 2025, "
            "arXiv:2509.24246: lab measurements of alumina aerosol (median "
            "diameter 200 to 500 nm) find it absorbs sunlight through "
            "crystal defects (imaginary refractive index 1.4e-4 to 1.2e-3 at "
            "375 to 1047 nm), far above earlier assumptions. This absorption "
            "is a warming: a few hundred mW/m2 of shortwave forcing at "
            "geoengineering-scale loads, offsetting up to 10% of the "
            "cooling those injections were meant to give. "
            "No temperature, wind or ozone modeling; the particles are not "
            "re-entry nanoparticles.",
            "https://arxiv.org/html/2509.24246v1"),
    "R52": ("Zhang, Kapoor, Upadhyay and Chakrabarty, EGUsphere preprint "
            "egusphere-2026-3947 (not peer reviewed): a purely scattering "
            "alumina layer at 18 to 23 km can give positive shortwave "
            "forcing over bright surfaces at high sun; the daily mean is "
            "positive only above a surface albedo of about 0.8. Offline, "
            "instantaneous; the authors call the values trends, not "
            "predictions.",
            "https://egusphere.copernicus.org/preprints/2026/egusphere-2026-3947/egusphere-2026-3947.pdf"),
    "R53": ("Murphy et al. 2023, Metals from spacecraft reentry in "
            "stratospheric aerosol particles, PNAS: aircraft measurements "
            "find about 10% (±7%) of sulfuric acid particles larger than "
            "about 120 nm contain re-entry metals, including aluminum; "
            "re-entry may ablate about 210 t per year of aluminum versus "
            "about 20 t from meteoroids; accumulation modeled at 15 to 30 km "
            "poleward of 40°. Effects on chemistry are unknown.",
            "https://pmc.ncbi.nlm.nih.gov/articles/PMC10614211/"),
    "R54": ("Molina et al. 1997, laboratory study of ClONO2 + HCl on "
            "alumina (copy read: a report version): reaction probability "
            "about 0.007 to 0.01, roughly one tenth of that on ice, not "
            "sensitive to added water vapor; the authors expect alumina to "
            "matter more at mid-latitudes, where ice does not form, and say "
            "rocket alumina's ozone depletion potential could be "
            "significantly larger than from chlorine emissions alone. Only "
            "this one reaction was studied.",
            "https://www.globalsecurity.org/space/library/report/enviro/Molina.pdf"),
    "R55": ("WMO and UNEP, Scientific Assessment of Ozone Depletion 2022, "
            "Executive Summary (NOAA CSL copy): ozone expected to return to "
            "1980 values about 2066 in the Antarctic, about 2045 in the "
            "Arctic, and for one mid-range scenario about 2035 (northern) "
            "and 2045 (southern) mid-latitudes; chlorine from controlled "
            "substances is declining; rocket launches are listed as a "
            "concern with no quantified effect.",
            "https://csl.noaa.gov/assessments/ozone/2022/executivesummary/"),
    "R56": ("SPARC Assessment of Stratospheric Aerosol Properties (2006): "
            "quiet-period stratospheric aerosol size distribution, lognormal "
            "with 5 to 10 particles per cm3, median radius 0.07 µm and "
            "spread 1.6 to 1.8.",
            "https://www.atmosp.physics.utoronto.ca/SPARC/ASAP%20V3c1.pdf"),
    "R57": ("NASA, SAGE II measurements of stratospheric aerosol "
            "properties at non-volcanic levels: during background periods "
            "the satellite surface-area product has an uncertainty of at "
            "least a factor of 2.",
            "https://espo.nasa.gov/atom/node/51528"),
    "R58": ("IPCC AR6 Working Group I, Annex III (tables of effective "
            "radiative forcing, 2019 relative to 1750): carbon dioxide "
            "2.16 W/m2; total anthropogenic 2.72 W/m2 (Chapter 7).",
            "https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_AnnexIII.pdf"),
    "R59": ("Cohen, Pincus and Polvani, Nature Geoscience 2026, as reported "
            "by Columbia's Lamont-Doherty Earth Observatory: in the "
            "stratosphere CO2 acts as a radiator, so more CO2 cools it; a "
            "colder stratosphere emits less infrared to space, which "
            "strengthens warming below.",
            "https://lamont.columbia.edu/news/new-study-explains-how-carbon-dioxide-cools-upper-atmosphere-and-warms-earth-below"),
    "R60": ("Google Research blog, 'Exploring a space-based, scalable AI "
            "infrastructure system design' (Project Suncatcher): Trillium "
            "TPU tested in a 67 MeV proton beam; HBM memory first showed "
            "irregularities at 2 krad(Si), about three times the expected "
            "shielded five-year mission dose of 750 rad(Si); no hard "
            "failures up to 15 krad(Si) on one chip. Mean altitude 650 km, "
            "dawn-dusk sun-synchronous orbit.",
            "https://research.google/blog/exploring-a-space-based-scalable-ai-infrastructure-system-design/"),
    "R61": ("'The Cost and Network Limits of Space-Based AI Compute' "
            "(arXiv 2607.14172), section III-D: describes Google's test as "
            "using 10 mm aluminum-equivalent shielding with a dose of about "
            "150 rad per year, 750 rad over five years.",
            "https://arxiv.org/pdf/2607.14172"),
    "R62": ("NASA Goddard NEPP, E. J. Wyrwas, 'Proton Testing of nVidia "
            "Jetson TX2' (2019): 200 MeV protons, per-run SEU cross-sections "
            "from 2.5e-10 to 4.2e-9 cm² (average 1.0e-9 cm²); functional "
            "interrupts in all runs, each needing a power cycle.",
            "https://ntrs.nasa.gov/api/citations/20190031856/downloads/20190031856.pdf"),
    "R63": ("SPENVIS background page 'Radiation damage to solar cells' "
            "(based on the JPL Solar Cell Radiation Handbook): displacement "
            "damage equivalence, and the approximation that one 10 MeV "
            "proton equals about 3000 1 MeV electrons for 25% degradation "
            "of silicon cells.",
            "https://spenvis.oma.be/help/background/soldam/soldam.html"),
    "R64": ("SpacePy / IRBEM-Lib: the AE8/AP8 trapped electron and proton "
            "models (NASA/NSSDC, Vette 1991) and IGRF magnetic coordinates, "
            "used by scripts/make_trapped_flux_table.py.",
            "https://spacepy.github.io/"),
    "R65": ("Yahoo Finance, 'What is SpaceX's Starmind...' (December 2026): "
            "Nvidia's orbital server for the first Starmind satellites "
            "packs 72 Rubin GPUs and 36 Vera CPUs, with radiation-tolerant "
            "parts.",
            "https://finance.yahoo.com/technology/article/what-is-spacexs-starmind-elon-musks-plan-to-put-data-centers-in-space-152308174.html"),
    "R66": ("The AI Insider, 2 December 2026: Nvidia's 'Kyber Galaxy' "
            "packs 72 Vera Rubin GPUs and 36 Vera CPUs into a compact form "
            "factor with extra radiation shielding and fault tolerance, "
            "drawing about 220 kW. Secondary report.",
            "https://theaiinsider.tech/2026/12/02/spacexs-starmind-ai-plans-take-shape-with-nvidia-kyber-galaxy-computer-and-4-3gw-of-bloom-fuel-cells/"),
    "R67": ("optimusk.blog, 'What Is Starmind?': says Nvidia's space-rated "
            "rack takes about a third of the space of its ground twin. "
            "Blog, secondary and unconfirmed.",
            "https://optimusk.blog/blog/what-is-starmind-elon-musk-ai-satellite-plan/"),
    "R68": ("Slater et al., 'Single Event Effects and Total Ionizing Dose "
            "Radiation Testing of NVIDIA Jetson Orin AGX System on Module', "
            "2023 IEEE Radiation Effects Data Workshop. Abstract only: "
            "proton SEE and cobalt-60 TID testing of a commercial AI module.",
            "https://ieeexplore.ieee.org/document/10265818"),
    "R69": ("Kalinovskii et al., 'Studies of Degradation Silicon "
            "Heterojunction Solar Cells by 1 MeV Electrons Irradiation', "
            "Applied Solar Energy 59 (2023): efficiency loss under 30% at a "
            "fluence of 1e15 1 MeV electrons per cm².",
            "https://doi.org/doi:10.3103/S0003701X23600984"),
    "R70": ("Mitigating Challenges of the Space Environment for Onboard "
            "Artificial Intelligence: Design Overview of the Imaging Payload "
            "on SpIRIT (arXiv 2404.08399): a Jetson Xavier NX was expected to "
            "see less than 1e-2 single-event effects per orbit in low Earth "
            "orbit (from an earlier experiment), used here as a cross-check "
            "on upset rates.",
            "https://arxiv.org/pdf/2404.08399"),
    "R29": ("pymsis: Python interface to the NRLMSIS 2.x empirical "
            "atmosphere model, used to generate the density table in "
            "src/starmind/data (see scripts/make_density_table.py).",
            "https://pypi.org/project/pymsis/"),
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
    for key, (text, url) in sorted(REFERENCES.items(), key=lambda kv: int(kv[0][1:])):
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
