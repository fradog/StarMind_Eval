# Model assumptions

> **This file is generated automatically** from `src/starmind/assumptions.py`. Do not edit it by hand: change the definitions in that file, then run `python -m starmind.assumptions --write-docs`.

Source labels: **Author's assumption** means the value is the project author's choice, with any relevant published figure noted beside it. **UNVERIFIED** means a citation is still needed. Bracketed codes like [R1] refer to the reference list at the bottom.

> **About the SpaceX figures.** SpaceX revised the AI1 design between June and October 2026. The defaults follow the **current** published figures (250 kW peak / 175 kW average, 160 m² radiator, 210 kW array). The June 2026 figures are available as `config/june_2026_design.json`.

## Mission

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `power_w` | 250000 | W | > 0 | Peak compute power; also the peak heat the radiator must reject | SpaceX published peak compute payload, up to 250 kW [R15][R16]. All electrical power is assumed to become heat. Superseded June 2026 design: 150 kW [R1] |
| `avg_load_w` | 175000 | W | > 0 | Average compute power | SpaceX published average compute payload, 175 kW [R15][R16]. Superseded June 2026 design: 120 kW [R1] |
| `altitude_km` | 575 | km | > 0 | Circular orbit altitude of the first (lowest) sun-synchronous shell | Middle of the FCC-authorized 565-585 km sun-synchronous shell, inclination 97.7° [R27]. An earlier press report put operations at about 600 km [R2]. All six authorized shells span 550 to 1,002 km [R4][R27] |
| `ltan_hours` | 6 | hours | 0 to 24 | Local time of the orbit's ascending node on the sun-synchronous orbit (6 = dawn-dusk) | Author's assumption. SpaceX says sun-synchronous orbit for 'continuous solar power' [R1] but has not published the local time; dawn-dusk keeps the Sun angle high [R19] |
| `vehicle_kw_per_ton` | 75 | kW/ton | > 0 | Published vehicle efficiency (compute power per tonne of whole satellite) | SpaceX published figure, 75 kW per ton [R16]; the reference power (peak or average) is not stated. Superseded June design: 70 [R1] |

## Radiator and thermal

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `rad_area_m2` | 160 | m² | > 0 | Area of ONE face of the radiator (both faces radiate) | SpaceX published 160 m² deployable liquid radiator [R15]. At 250 kW that is about 1,560 W/m² [R18]. Superseded June design: 110 m² [R2][R3] |
| `rad_nadir_angle_deg` | 90 | deg | 0 to 180 | Angle between radiator face normal and straight down (90 = vertical blade, 0 or 180 = horizontal plate) | Design choice. SpaceX describes radiators held edge-on to the Sun [R3] |
| `t_junction_limit_c` | 95 | °C | -100 to 300 | Maximum allowed GPU junction temperature | Author's assumption; UNVERIFIED. No official limit found for the Rubin GPUs. NVIDIA lists 88 to 90 °C maximum GPU temperature for recent GeForce cards [R13]; one analyst infers 80 to 90 °C chip junction temperatures for AI1 [R22] |
| `dt_junction_to_rad_k` | 30 | K | > 0 | Temperature drop from GPU junction to radiator surface (cold plate, coolant loop, pump) | Author's placeholder; needs a loop design. For reference, NVIDIA validates 45 °C coolant inlet in its liquid-cooled racks [R12] |
| `emissivity` | 0.9 | - | > 0 to 1 | Infrared emissivity of the radiator coating | Typical white-paint radiator coating value; NASA's radiator coating requirement is 0.9 [R8] |
| `solar_absorptivity` | 0.15 | - | 0 to 1 | Solar absorptivity of the coating (beginning of life; end-of-life will be higher) | Author's beginning-of-life value. NASA radiator coating requirement is 0.2 at start and 0.3 at end of life [R8]; degradation is reviewed in [R9] |
| `rad_mass_kg` | 975 | kg | > 0 | Radiator structure mass | Author's assumption; no published figure. SpaceX quotes 75 kW per ton of vehicle [R16] |
| `coolant_mass_kg` | 45 | kg | > 0 | Coolant mass in the loop | Author's assumption; no published figure. SpaceX quotes 75 kW per ton of vehicle [R16] |
| `server_mass_kg` | 520 | kg | > 0 | Server/GPU hardware mass that shares the thermal swing | Author's assumption; no published figure. SpaceX quotes 75 kW per ton of vehicle [R16] |
| `rad_cp_j_kg_k` | 900 | J/(kg·K) | > 0 | Specific heat of the radiator structure | UNVERIFIED general handbook value for aluminum alloys; citation still needed |
| `coolant_cp_j_kg_k` | 4700 | J/(kg·K) | > 0 | Specific heat of the coolant | Liquid ammonia is 4.74 kJ/(kg·K) at 20 °C [R10]. SpaceX has not named its coolant; ammonia is used on ISS external loops [R11] and is a plausible guess [R14] |
| `server_cp_j_kg_k` | 600 | J/(kg·K) | > 0 | Lumped specific heat of the server hardware | Author's lumped estimate; not sourced |

## Environment

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `solar_flux_w_m2` | 1361 | W/m² | > 0 | Solar constant at Earth's distance | Standard solar constant, 1361 W/m² [R7] |
| `earth_albedo` | 0.3 | - | 0 to 1 | Average fraction of sunlight Earth reflects | NASA nominal value 0.30, with a 0.25 to 0.35 range [R5][R6] |
| `earth_ir_w_m2` | 237 | W/m² | > 0 | Average infrared emission of Earth | NASA nominal value, 237 W/m² [R5] |

## Power system

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `array_rated_w` | 210000 | W | > 0 | Solar array rated output in full sunlight (treated as beginning of life) | SpaceX published 210 kW solar array [R15][R16]. Whether this is start-of-life, end-of-life or an orbit average is not stated |
| `array_specific_power_w_m2` | 250 | W/m² | > 0 | Array output per square metre of array | SpaceX design assumption, 250 W/m² [R15][R16] |
| `array_degradation_per_year` | 0.0275 | per year | 0 to 0.2 | Fractional loss of array output per year in orbit | Author's assumption. A triple-junction-cell mission study uses 2.75% per year [R20]; SpaceX's silicon cells may differ |
| `design_life_years` | 5 | years | > 0 | Satellite design life used to find end-of-life array output | Author's assumption; SpaceX has not published a design life |
| `array_areal_density_kg_m2` | 1 | kg/m² | > 0 | Mass of solar array per square metre (cells, substrate, deployment structure) | Author's placeholder; UNVERIFIED. No published figure |
| `battery_dod_max` | 0.3 | - | > 0 to 1 | Maximum battery depth of discharge per orbit | Typical LEO range is 10 to 40% depth of discharge at about 5,500 cycles per year [R21] |
| `battery_round_trip_eff` | 0.9 | - | > 0 to 1 | Battery round-trip efficiency (energy out / energy in) | Author's assumption; UNVERIFIED |
| `battery_specific_energy_wh_kg` | 150 | Wh/kg | > 0 | Battery energy per kilogram, pack level | Author's assumption; UNVERIFIED. SpaceX has not disclosed battery capacity [R17] |
| `eclipse_load_fraction` | 1 | - | > 0 to 1 | Fraction of the average compute power kept running while in Earth's shadow (1 = no throttling) | Author's assumption; throttling is a design option SpaceX has not described |
| `peak_duration_min` | 30 | min | > 0 | How long the satellite must sustain peak compute power in one stretch | Author's assumption. SpaceX has not disclosed how long peak power can be sustained [R17] |

## Debris and collisions

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `constellation_size` | 1e+06 | satellites | > 0 | Total satellites in the full constellation | FCC-authorized maximum, 1,000,000 satellites in six shells, with the full count due by November 2040 [R26][R27]. Split equally across the six shells here (the split is not published) |
| `shell_thickness_km` | 50 | km | > 0 | Thickness of each orbital shell | FCC order: shells each spanning 50 km [R26]. The nominal altitude ranges listed in the order header are narrower (18 to 37 km) [R27]; narrower shells mean higher density and more risk |
| `satellite_mass_kg` | 2333 | kg | > 0 | Mass of one satellite | Derived: 175 kW average / 75 kW per ton = 2,333 kg [R16]; 3,333 kg if the 75 kW/ton refers to peak power; a docket filing reportedly cites an envelope up to 4,000 kg [R17] |
| `drag_coefficient` | 2.2 | - | > 0 | Atmospheric drag coefficient | Standard value for compact satellites and flat plates in free molecular flow; the default in common debris-assessment tools. Not re-verified in this project |
| `min_drag_area_m2` | 30 | m² | > 0 | Cross-section of a dead satellite that stays sun-pointing (arrays and radiator edge-on to its direction of travel) | Author's placeholder; UNVERIFIED. Bus and edge-on arrays only; no published dimensions |
| `failure_rate_per_year` | 0.0008 | per sat-year | 0 to 1 | Fraction of active satellites per year that lose the ability to maneuver (cannot dispose of themselves) | Derived from Starlink: 4 disposal failures in the 6-month report period [R23] on a fleet of roughly 10,000 [R24] is about 8e-4 per satellite-year. Rough (factor of 2). Starmind's own rate is unknown and its harsher environment may raise it |
| `relative_velocity_km_s` | 10 | km/s | > 0 | Typical relative speed between objects in LEO | Representative speed used with the NASA Standard Breakup Model [R28] |
| `background_density_10cm_per_km3` | 5.4e-08 | per km³ | > 0 | Average spatial density of objects larger than 10 cm in LEO | Derived: 68,450 objects [R25] spread over the volume of LEO between 200 and 2,000 km (1.27e12 km³). ESA shows the real density varies by about an order of magnitude with altitude, peaking near 800 km [R25] |
| `background_density_1cm_per_km3` | 1.2e-06 | per km³ | > 0 | Average spatial density of objects larger than 1 cm in LEO | Derived: 1.5 million objects from 1 to 10 cm plus the larger ones [R25] over the same volume. Same altitude caveat as above |
| `avoidance_success` | 0.9999 | - | > 0 to 1 | Fraction of conjunctions with trackable objects that an active satellite successfully avoids | Proxy from Starlink: 22 events in six months where the targeted risk reduction was not achieved, against 207,152 maneuvers [R23] |
| `lethal_fraction_small_hits` | 0.16 | - | 0 to 1 | Fraction of hits by 1 to 10 cm objects that disable the satellite | Author's placeholder; UNVERIFIED. Set equal to the radiator's share of the satellite cross-section (a coolant puncture disables it); array hits assumed survivable |
| `license_years` | 15 | years | > 0 | Operating period over which derelict satellites accumulate | FCC license term, 15 years from the first certified satellite [R26]. Assumes the full constellation flies the whole period (an upper bound: deployment runs to 2040) |

## Astronomy

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `per_area_magnitude` | 12.38 | mag | 0 to 30 | Brightness of one square metre of satellite surface seen from 1,000 km (a larger number is fainter). The default is the value measured for Starlink Mini, which uses brightness mitigation | Derived from observations: Starlink Mini has a mean magnitude of 7.22 at 1,000 km and a surface area of 116 m², giving 12.38 per m² [R31][R32]. Unmitigated Starlink V1 gives 9.44 [R31][R32]; the very bright BlueWalker 3 gives about 7.6 [R30]. AI1's own value is not published |
| `brightness_scatter_mag` | 0.8 | mag | 0 to 3 | Spread in brightness between sightings of the same kind of satellite (phase angle, orientation) | Starlink Mini standard deviation is 0.83 mag [R31] |
| `observer_latitude_deg` | -30.24 | deg | -90 to 90 | Latitude of the observer for sky counts | Cerro Pachón, Chile, the site of Rubin Observatory [R33] |
| `observer_min_elevation_deg` | 20 | deg | 0 to 89 | Lowest elevation above the horizon counted as visible | Rubin Observatory's lowest pointing elevation (roughly 20°) [R33] |
| `sso_ltan_spread_hours` | 0 | hours | 0 to 12 | Spread of orbit-plane local times around dawn-dusk within the sun-synchronous shells (0 = all planes at dawn-dusk, 12 = planes spread over every local time) | Author's assumption. SpaceX says sun-synchronous orbits are used for continuous sunlight [R1]; the plane layout is not published. The Rubin and ESO studies spread satellites over many planes [R33][R34] |

## Terrestrial and cost

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `satellites_per_launch` | 36 | satellites | > 0 | Satellites carried by one Starship launch | Reported range of 30 to 43 AI1 satellites per Starship [R48]; the midpoint is used. (A 2,333 kg satellite and 125 t payload would allow up to 53 by mass [R36].) |
| `launch_co2_t_per_launch` | 2830 | t CO₂ | > 0 | Carbon dioxide emitted per Starship launch, life cycle (97% is propellant combustion) | Life cycle assessment: 2.83 kt per launch for 4,600 t of propellant [R36]. An FAA/NASA environmental assessment is reported to give about 3,500 t CO₂-equivalent [R37] |
| `launch_climate_multiplier` | 1 | - | > 0 to 20 | Multiplier on launch CO₂ for non-CO₂ climate effects (black carbon, stratospheric water vapor); 1 = CO₂ only | Author's placeholder; UNVERIFIED. These effects cannot yet be characterized reliably [R38]; one study finds methane-fueled fleets 2 to 5 times more damaging than hydrogen ones [R38] |
| `deployment_years` | 13 | years | > 0 | Years over which the constellation is built (2027 to the FCC's November 2040 deadline) | FCC order deadline of November 2040 [R26]; first AI1 launches planned for 2027 [R15] |
| `aluminum_mass_fraction` | 0.3 | - | 0 to 1 | Fraction of satellite mass that is aluminum | A typical satellite is 15 to 40% aluminum; 30% is used in the re-entry study [R39]. AI1's value is not published |
| `alumina_yield_per_kg_aluminum` | 0.4 | kg/kg | 0 to 1.9 | Aluminum oxide nanoparticles produced per kg of aluminum burned up on re-entry | Derived: a 250 kg satellite with 30% aluminum (75 kg) makes about 30 kg of aluminum oxide [R39] |
| `ground_pue` | 1.2 | - | 1 to 3 | Power usage effectiveness of the ground data center (total power / computing power) | Google fleet average 1.09 (2025), Microsoft 1.17, industry survey average 1.54 [R42]. 1.2 is a modern hyperscale figure with margin |
| `grid_carbon_kg_per_kwh` | 0.43 | kg CO₂/kWh | 0 to 1.5 | Carbon intensity of the electricity powering the ground data center | Derived: data centers emitted about 180 Mt CO₂ using 415 TWh in 2024, about 0.43 kg per kWh [R40][R41] |
| `ground_capex_per_kw` | 10000 | $/kW | > 0 | Capital cost of ground data center infrastructure per kW of computing power (building, power, cooling; excluding computers) | Low end of the $10,000 to $40,000 per kW range used in a JPL study [R43] |
| `ground_life_years` | 15 | years | > 0 | Life over which the ground infrastructure is written off | Author's assumption; UNVERIFIED |
| `electricity_price_per_kwh` | 0.07 | $/kWh | 0 to 1 | Price of electricity for the ground data center | Author's assumption. Consistent with the $570 to $3,000 per kW-year of US data center power spend cited in [R44] |
| `launch_cost_per_kg` | 650 | $/kg | ≥ 0 | Price to launch one kilogram to orbit | One launch-cost model's 2027 Starship base case, about $650/kg, falling toward $300/kg in 2028 [R45]. No Starship customer price has been published. Falcon 9 today is about $2,700 to $3,400/kg [R43][R46] |
| `spacecraft_build_cost_per_kw` | 8000 | $/kW | ≥ 0 | Cost to build the satellite per kW of computing power, excluding the computers | About $8 million per MW for spacecraft systems in Google's Suncatcher analysis, as summarized in [R47] (secondary) |

## Numerical settings

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `steps` | 720 | - | ≥ 36 | Time steps per orbit | Numerical setting |
| `n_orbits` | 5 | - | ≥ 1 | Orbits simulated before the final orbit is reported (lets the temperature settle) | Numerical setting |

## How to change an assumption

- **In Python:** `run_orbital_thermal_sim(0, power_w=200e3)`
- **From a file:** copy `config/default_assumptions.json`, keep only the lines you want to change, then run `python -m starmind.thermal --config my_case.json`
- **From the command line:** `python -m starmind.thermal --set power_w=200000 --set emissivity=0.85`
- **Ready-made scenarios:** `config/average_load_175kw.json` (SpaceX average load), `config/june_2026_design.json` (the superseded June 2026 design) and `config/original_draft.json` (the first-draft values: 175 kW, 700 km, 150 m²)

## References

- **[R1]** SpaceX, StarMind AI1 page (primary source). The copy I could retrieve shows the SUPERSEDED June 2026 design: 150 kW peak / 120 kW average, 70 kW per ton, 70 m wingspan, 20 m height. SpaceX has since revised the page (see R15, R16). <https://new.spacex.com/spacexai/starmind>
- **[R2]** Notebookcheck, 11 Jul 2026 (secondary, cites SpaceX): June design had 110 m² liquid radiators; satellites expected to operate around 600 km. <https://www.notebookcheck.net/SpaceX-lists-AI1-satellite-cooling-specs-for-Starmind-data-center-in-space.1340218.0.html>
- **[R3]** Aviation Week (secondary): Musk's June 2026 AI1 presentation. Radiators emit from both sides, held edge-on to the Sun; quoted 1,400 W/m² emission and 250 W/m² solar array. <https://aviationweek.com/space/satellites/orbiting-ai-data-centers-push-spacecraft-designs-new-extremes>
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
- **[R15]** Wikipedia, Starmind (satellite) (secondary; cites SpaceX's page as retrieved 30 Oct 2026): AI1 has a 75 m wingspan, 30 m height, 210 kW solar array, 160 m² deployable liquid radiator, and compute rated up to 250 kW peak and 175 kW average; the design assumes 250 W/m² array output. Describes the 150/120 kW figures as an earlier draft. <https://en.wikipedia.org/wiki/Starmind_(satellite)>
- **[R16]** NextBigFuture, Nov 2026 (secondary): lists SpaceX's current published figures (250 kW peak, 175 kW average, 75 kW per ton, 210 kW array at 250 W/m²) and notes that the specifications changed from 120/150 kW at 70 kW per ton. <https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html>
- **[R17]** Converge Digest, Dec 2026 (secondary; snippet only, site blocked automated access): the published peak draw is 40 kW above the stated array rating; battery capacity and how long peak can be sustained are undisclosed. <https://convergedigest.com/fcc-spacex-starmind-orbital-ai-satellites/>
- **[R18]** Medium, A. Kumar (secondary, analysis): 160 m² for 250 kW is about 1,562 W/m²; array of 210 kW at 250 W/m² is 840 m². <https://medium.com/@asish_kumar/nvidia-and-spacex-want-72-gpus-in-orbit-by-2027-each-satellite-will-be-wider-than-a-747-1f326f59ec64>
- **[R19]** arXiv 2610.32260, Heterogeneous Space Data Centers: in a dawn-dusk sun-synchronous orbit the beta angle stays near 80°, above the 65.2° needed to avoid Earth's shadow; LEO eclipses last up to 35 min per 98-min orbit at 650 km. <https://arxiv.org/pdf/2610.32260>
- **[R20]** arXiv 1701.05354, ADONIS mission proposal: triple-junction cells with 2.75% yearly degradation. <https://arxiv.org/pdf/1701.05354>
- **[R21]** Borthomieu, as summarized in an open-access battery study: LEO satellite batteries see about 5,500 cycles per year with a cycle depth of 10 to 40% of charge. <https://core.ac.uk/download/344944012.pdf>
- **[R22]** Deep|Space Compute (analyst Substack, secondary): working backward from the published 160 m² radiator, infers a radiator surface of about 65 to 75 °C and chip junction temperatures of 80 to 90 °C. SpaceX has not disclosed operating temperature. <https://fundaai.substack.com/p/deepspace-compute-spcx-could-reach>
- **[R23]** SpaceX, Gen 1 and Gen 2 Starlink semi-annual status report to the FCC, 1 July 2026 (primary source), covering 1 Dec 2025 to 31 May 2026: maneuver threshold 3e-7 collision probability; 65,137 Gen 1 and 142,015 Gen 2 maneuvers (36 and 46 per satellite per year); 22 avoidance outage events; 4 disposal failures; Gen 2 failed-satellite example with area-to-mass 0.075 decaying in 0.81 years from 462 km. <https://api-prod.fcc.gov/icfs-attachment/exp/api/v1/bff0244acfb947505791bf252f851ce6>
- **[R24]** Cité de l'espace, 16 Jul 2026 (secondary): Starlink performed over 355,000 avoidance maneuvers from June 2025 to May 2026; fleet grew to over 10,000 satellites by June 2026. <https://en.cite-espace.com/space-news/starlink-more-than-355000-collision-avoidance-maneuvers-in-one-year/>
- **[R25]** ESA, Annual Space Environment Report, issue 10.1, 8 Sep 2026 (primary): 68,450 objects over 10 cm, 1.5 million from 1 to 10 cm, 230 million from 1 mm to 1 cm; 25,060 catalogued objects and about 8,750 tonnes in LEO; collisions among existing debris projected to add debris even with no further launches; ESA's 5-year disposal standard with a 1e-3 collision-probability limit. <https://www.sdo.esoc.esa.int/environment_report/Space_Environment_Report_latest.pdf>
- **[R26]** Spaceflight Now, 26 Nov 2026 (secondary, quotes FCC Order DA 26-1273, 25 Nov 2026): up to 1 million satellites in shells each spanning 50 km from 500 to 1,002 km; debris plan accepted only below 600 km; five-year reentry rule waiver deferred; 15-year license; deployment milestones to 2040. <https://spaceflightnow.com/2026/11/26/fcc-green-lights-spacexs-plan-to-launch-1-million-starmind-data-center-satellites/>
- **[R27]** NEOTEO and PPC Land (secondary, reporting the FCC order header): six nominal shells: 550-568 km (26-32°), 565-585 km (97.7°), 686-718 km (30°), 707-744 km (97.2°), 946-978 km (30°) and 967-1,002 km (99.4°). <https://www.neoteo.com/en/what-the-fcc-authorized-for-spacexs-orbital-data-center-system>
- **[R28]** NASA Standard Breakup Model (Johnson et al. 2001, Advances in Space Research 28), as implemented in arXiv 2111.12196: fragments larger than Lc number 0.1 M^0.75 Lc^-1.71; a collision is catastrophic above 40 J/g; M is the total mass if catastrophic. Representative impact speed 10 km/s. <https://arxiv.org/pdf/2111.12196>
- **[R29]** pymsis: Python interface to the NRLMSIS 2.x empirical atmosphere model, used to generate the density table in src/starmind/data (see scripts/make_density_table.py). <https://pypi.org/project/pymsis/>
- **[R30]** Mallama et al. 2023, Starlink Generation 2 Mini satellites: photometric characterization (arXiv 2306.06657): Mini surface area 116 m²; SpaceX points the arrays edge-on to Earth's limb so observers rarely see the sunlit array; the very bright BlueWalker 3 is about 143 times brighter per unit area than the Mini. <https://arxiv.org/pdf/2306.06657>
- **[R31]** Mallama 2025, Satellite constellations exceed the limits of acceptable brightness established by the IAU (arXiv 2507.00107), Table 1: mean magnitude at 1,000 km of 5.89 for Starlink V1.0 and 7.22 for Starlink Mini at 550 km (apparent mean 6.36, standard deviation 0.83). <https://arxiv.org/pdf/2507.00107>
- **[R32]** Mallama et al. 2023, Assessment of brightness mitigation practices for Starlink satellites (arXiv 2309.14152): surface areas of 26.3 m² (V1) and 116.0 m² (Mini); satellites brighter than magnitude 6 are visible to the unaided eye and brighter than 7 affect professional research. <https://www.arxiv.org/pdf/2309.14152>
- **[R33]** The Impact of Orbital Data Centers on the NSF-DOE Vera C. Rubin Observatory (arXiv 2610.31772): simulation of a roughly one-million-satellite constellation; up to 80% of LSST pointings contain a streak on some nights; panel glints reach magnitude 2 to 4 and diffuse reflection about 6; sun-synchronous satellites contaminate disproportionately; assumed 400 kW per satellite. <https://arxiv.org/abs/2610.31772>
- **[R34]** Large or bright satellite constellations (arXiv 2604.09427, ESO-led): simulated one million orbital data center satellites at assumed brightnesses of magnitude 7, 6 and 5 at 550 km; with magnitude 6, more than half the sky is affected 1.3 h after astronomical twilight, with more than eight trails per 300 s VLT image at zenith. <https://arxiv.org/html/2604.09427v2>
- **[R35]** SpaceDaily, 2026 (secondary): 2025 Rubin Observatory workshop reaffirmed that tracked low-Earth-orbit satellites should be no brighter than 7th AB magnitude; Tyson et al. 2020 found original Starlink satellites near magnitude 4.5. <https://spacedaily.com/sd-when-spacex-described-a-million-ai-data-center-satellites-each-first-generation-craft-stretched-wider-than-a-boeing-747-and-astronomers-saw-the-same-problem-rubin-observatory-was-built-to-hate-b/>
- **[R36]** Kukreja et al. 2026, Emissions Poised to Rocket: modeling the environmental impacts of low Earth orbit satellite constellations, Earth's Future (preprint arXiv 2504.15291): a Starship launch with 125 t payload emits about 2.83 kt CO2 (97% from propellant combustion) with 4,600 t of propellant; propellant combustion and launcher production are 60.9% and 31.6% of life cycle emissions. <https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2025EF006511>
- **[R37]** The Good Climate (secondary), citing the FAA-approved SpaceX Kennedy Space Center environmental assessment: about 3,500 tonnes CO2-equivalent per Starship launch. <https://thegoodclimate.substack.com/p/the-cloud-is-not-carbon-neutral-part-2cc>
- **[R38]** Research Square preprint, What launch life cycle assessment should count for Starship-scale fleets (2026): 4,658 t of propellant per launch; re-entry, stratospheric water vapor and the black-carbon climate term cannot yet be characterized, so totals that omit them should say so. <https://www.researchsquare.com/article/rs-11648857/v1>
- **[R39]** Ferreira et al. 2024, Potential ozone depletion from satellite demise during atmospheric reentry in the era of mega-constellations, Geophysical Research Letters: a 250 kg satellite with 30% aluminum makes about 30 kg of aluminum oxide nanoparticles; 17 t in 2022; about 360 t per year for planned constellations, 646% above natural levels; particles can take up to 30 years to drift down to the stratosphere. <https://news.agu.org/press-release/satellite-megaconstellations-burn-deplete-ozone/>
- **[R40]** IEA, Energy and AI (2025): data centers used about 415 TWh of electricity in 2024 (1.5% of the world's), projected to reach about 945 TWh by 2030. <https://www.iea.org/reports/energy-and-ai/energy-demand-from-ai>
- **[R41]** Review of AI data center electricity demand (ScienceDirect, 2026), citing the IEA: carbon emissions from data center electricity were 180 Mt in 2024, projected to reach 300 Mt by 2035. <https://www.sciencedirect.com/science/article/pii/S2950160126000458>
- **[R42]** Google data center efficiency (2025 fleet-wide PUE 1.09; Uptime Institute 2025 global survey average 1.54) and Sustainability Magazine (Microsoft 1.17). <https://datacenters.google/operating-sustainably>
- **[R43]** Turyshev (NASA JPL), Orbital Data Centers: Spacecraft Constraints and Economic Viability (arXiv 2604.27197), as summarized by NextBigFuture and others (secondary): break-even launch plus build cost equals ground cost per kW divided by spacecraft kg per kW; $250/kg at 40 kg/kW and $10,000/kW; about 13.3 kg/kW for AI1 gives about $750/kg. <https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html>
- **[R44]** Google Research, Towards a future space-based, highly scalable AI infrastructure system design (Project Suncatcher, arXiv 2511.19468): at $200/kg launched power could cost about $810 per kW-year, comparable to $570 to $3,000 per kW-year of US data center power spend. <https://arxiv.org/pdf/2511.19468>
- **[R45]** Mach33 Financial Group launch-cost modeling, as reported by NextBigFuture (secondary): about $650/kg in a 2027 Starship base case, about $300/kg in 2028, under $200/kg with 60 satellites per flight. <https://www.nextbigfuture.com/2026/11/where-jpls-turyshev-gets-orbital-ai-data-center-mass-and-costs-wrong.html>
- **[R46]** New Space Economy, Orbital Data Center Market Landscape 2026 (secondary summary of published studies): at launch prices of $600 to $7,000 per kg, orbital compute costs roughly 2.5 to 10 times more than ground; SemiAnalysis $8.64 versus $2.37 per GPU-hour; parity needs $50 to $500 per kg. <https://newspaceeconomy.ca/2026/11/04/orbital-data-center-market-landscape-2026/>
- **[R47]** Tim Harper (secondary), Space data centres at $200/kg: do the numbers work? Summarizes Google's analysis: launch at $200/kg costs $4 to $16 million per MW; spacecraft systems add about $8 million per MW before computers. <https://timharper.net/space-data-centres-200-per-kg/>
- **[R48]** Breezy Scroll (secondary, reporting the FCC order): 30 to 43 AI1 satellites per Starship launch; about 2,300 to 3,300 Starship launches needed by 2035. <https://www.breezyscroll.com/space/spacex-starmind-fcc-million-satellites>
- **[R49]** Jain 2023, On the atmospheric saliency of space debris reentries (MIT thesis): for a scenario of 13,900 satellite re-entries per year by 2040, alumina persists 1 to 2 years and gives a modest radiative forcing of about -0.2 mW/m2, though larger per re-entry than aviation per flight; more work is needed. <https://dspace.mit.edu/entities/publication/3c7e75be-ab83-4f22-8e80-ed932d14218e>
