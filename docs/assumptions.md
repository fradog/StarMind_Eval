# Model assumptions

> **This file is generated automatically** from `src/starmind/assumptions.py`. Do not edit it by hand: change the definitions in that file, then run `python -m starmind.assumptions --write-docs`.

Source labels: **Author's assumption** means the value is the project author's choice, with any relevant published figure noted beside it. **UNVERIFIED** means a citation is still needed. Bracketed codes like [R1] refer to the reference list at the bottom.

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `power_w` | 150000 | W | > 0 | Waste heat the radiator must reject (peak design case) | SpaceX published peak compute payload, 150 kW [R1]. Assumes all electrical power becomes heat; the 120 kW average is in config/average_load_120kw.json |
| `altitude_km` | 600 | km | > 0 | Circular orbit altitude | Reported operating altitude, about 600 km [R2] (secondary source); FCC-authorized shells span 500 to 1,002 km [R4] |
| `rad_area_m2` | 110 | m² | > 0 | Area of ONE face of the radiator (both faces radiate) | SpaceX published figure, 110 m² of deployable radiators that reject heat from both sides [R2][R3] (secondary sources) |
| `rad_nadir_angle_deg` | 90 | deg | 0 to 180 | Angle between radiator face normal and straight down (90 = vertical blade, 0 or 180 = horizontal plate) | Design choice. SpaceX describes radiators held edge-on to the Sun [R3] |
| `t_junction_limit_c` | 95 | °C | -100 to 300 | Maximum allowed GPU junction temperature | Author's assumption; UNVERIFIED. No official limit found for the Rubin GPUs. NVIDIA lists 88 to 90 °C maximum GPU temperature for recent GeForce cards [R13] |
| `dt_junction_to_rad_k` | 30 | K | > 0 | Temperature drop from GPU junction to radiator surface (cold plate, coolant loop, pump) | Author's placeholder; needs a loop design. For reference, NVIDIA validates 45 °C coolant inlet in its liquid-cooled racks [R12] |
| `emissivity` | 0.9 | - | > 0 to 1 | Infrared emissivity of the radiator coating | Typical white-paint radiator coating value; NASA's radiator coating requirement is 0.9 [R8] |
| `solar_absorptivity` | 0.15 | - | 0 to 1 | Solar absorptivity of the coating (beginning of life; end-of-life will be higher) | Author's beginning-of-life value. NASA radiator coating requirement is 0.2 at start and 0.3 at end of life [R8]; degradation is reviewed in [R9] |
| `rad_mass_kg` | 975 | kg | > 0 | Radiator structure mass | Author's assumption; no published figure. SpaceX quotes 70 kW per ton of vehicle [R1] |
| `coolant_mass_kg` | 45 | kg | > 0 | Coolant mass in the loop | Author's assumption; no published figure. SpaceX quotes 70 kW per ton of vehicle [R1] |
| `server_mass_kg` | 520 | kg | > 0 | Server/GPU hardware mass that shares the thermal swing | Author's assumption; no published figure. SpaceX quotes 70 kW per ton of vehicle [R1] |
| `rad_cp_j_kg_k` | 900 | J/(kg·K) | > 0 | Specific heat of the radiator structure | UNVERIFIED general handbook value for aluminum alloys; citation still needed |
| `coolant_cp_j_kg_k` | 4700 | J/(kg·K) | > 0 | Specific heat of the coolant | Liquid ammonia is 4.74 kJ/(kg·K) at 20 °C [R10]. SpaceX has not named its coolant; ammonia is used on ISS external loops [R11] and is a plausible guess [R14] |
| `server_cp_j_kg_k` | 600 | J/(kg·K) | > 0 | Lumped specific heat of the server hardware | Author's lumped estimate; not sourced |
| `solar_flux_w_m2` | 1361 | W/m² | > 0 | Solar constant at Earth's distance | Standard solar constant, 1361 W/m² [R7] |
| `earth_albedo` | 0.3 | - | 0 to 1 | Average fraction of sunlight Earth reflects | NASA nominal value 0.30, with a 0.25 to 0.35 range [R5][R6] |
| `earth_ir_w_m2` | 237 | W/m² | > 0 | Average infrared emission of Earth | NASA nominal value, 237 W/m² [R5] |
| `steps` | 720 | - | ≥ 36 | Time steps per orbit | Numerical setting |
| `n_orbits` | 5 | - | ≥ 1 | Orbits simulated before the final orbit is reported (lets the temperature settle) | Numerical setting |

## How to change an assumption

- **In Python:** `run_orbital_thermal_sim(0, power_w=200e3)`
- **From a file:** copy `config/default_assumptions.json`, keep only the lines you want to change, then run `python -m starmind.thermal --config my_case.json`
- **From the command line:** `python -m starmind.thermal --set power_w=200000 --set emissivity=0.85`
- **Ready-made scenarios:** `config/average_load_120kw.json` (SpaceX average load) and `config/original_draft.json` (the first-draft values: 175 kW, 700 km, 150 m²)

## References

- **[R1]** SpaceX, StarMind AI1 page (primary source): compute payload 150 kW peak / 120 kW average, 70 kW per ton, sun-synchronous orbit, 20 m height, 70 m wingspan. <https://new.spacex.com/spacexai/starmind>
- **[R2]** Notebookcheck, 11 Jul 2026 (secondary, cites SpaceX): 110 m² liquid radiators, operating altitude around 600 km. <https://www.notebookcheck.net/SpaceX-lists-AI1-satellite-cooling-specs-for-Starmind-data-center-in-space.1340218.0.html>
- **[R3]** Aviation Week (secondary): Musk's AI1 presentation. 110 m² radiators emit from both sides, held edge-on to the Sun; quoted 1,400 W/m² emission and 250 W/m² solar array. <https://aviationweek.com/space/satellites/orbiting-ai-data-centers-push-spacecraft-designs-new-extremes>
- **[R4]** IBTimes (secondary): FCC decision of 25 Nov 2026 authorizing up to one million satellites in six shells from 500 to 1,002 km. <https://www.ibtimes.sg/A000PCh>
- **[R5]** NASA TM X-64870 (Gary & Craven, 1974): near-Earth thermal environment criteria; albedo 0.30, Earth emitted 237 W/m². <https://ntrs.nasa.gov/api/citations/19740024206/downloads/19740024206.pdf>
- **[R6]** NASA GSFC guideline GD-AP-2301, Earth Orbit Environmental Heating: albedo 0.25 (cold), 0.30 (nominal), 0.35 (hot). <https://extapps.ksc.nasa.gov/Reliability/Documents/Preferred_Practices/2301.pdf>
- **[R7]** Solar constant of 1361 W/m² (Gueymard 2018) as used in this open-access paper, Advances in Space Research, 2024. <https://elib.dlr.de/211783/1/1-s2.0-S0273117724011463-main.pdf>
- **[R8]** NASA, radiator thermal control coating requirements for Space Station Freedom: solar absorptance 0.2 (start of life), 0.3 (end of life), thermal emittance 0.9. <https://ntrs.nasa.gov/api/citations/19930017830/downloads/19930017830.pdf>
- **[R9]** NASA/TM-2008-215173 (Jaworske & Kline): Review of end-of-life thermal control coating performance. <https://ntrs.nasa.gov/api/citations/20080018585/downloads/20080018585.pdf>
- **[R10]** Engineering ToolBox: thermal properties of liquid ammonia (specific heat 4.74 kJ/(kg·K) at 20 °C). Secondary source; a NIST citation would be preferable. <https://engineeringtoolbox.com/amp/ammonia-liquid-thermal-properties-d_1765.html>
- **[R11]** NASA, ISS Active Thermal Control System overview: external loops use liquid ammonia. <https://www.nasa.gov/wp-content/uploads/2021/02/473486main_iss_atcs_overview.pdf>
- **[R12]** NVIDIA blog: liquid-cooled AI racks validated with 45 °C coolant inlet. <https://blogs.nvidia.com/blog/liquid-cooling-ai-factories/>
- **[R13]** Igor's Lab (secondary): NVIDIA's listed maximum GPU temperatures for GeForce RTX 50 cards (88 to 90 °C). Not data for the space-grade Rubin hardware. <https://www.igorslab.de/en/blackwell-hotspots-and-the-endless-search-for-the-one-reliable-value/4/>
- **[R14]** TechSpot (speculation): the AI1 coolant is unlikely to be water; ammonia is more plausible. <https://www.techspot.com/news/112710-elon-musk-reveals-spacex-230-foot-wide-orbital.html>
