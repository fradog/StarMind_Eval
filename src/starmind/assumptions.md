# Model assumptions

> **This file is generated automatically** from `src/starmind/assumptions.py`. Do not edit it by hand: change the definitions in that file, then run `python -m starmind.assumptions --write-docs`.

Rows whose source says **TBD** still need a citation.

| Name | Default | Units | Allowed range | Description | Source |
|------|---------|-------|---------------|-------------|--------|
| `power_w` | 175000 | W | > 0 | Waste heat the radiator must reject | Project brief [TBD: cite StarMind source] |
| `altitude_km` | 700 | km | > 0 | Circular orbit altitude | Project brief [TBD: cite StarMind source] |
| `rad_area_m2` | 150 | m² | > 0 | Area of ONE face of the radiator (both faces radiate) | Project brief [TBD: cite StarMind source] |
| `rad_nadir_angle_deg` | 90 | deg | 0 to 180 | Angle between radiator face normal and straight down (90 = vertical blade, 0 or 180 = horizontal plate) | Design choice |
| `t_junction_limit_c` | 95 | °C | -100 to 300 | Maximum allowed GPU junction temperature | [TBD: cite chip datasheet] |
| `dt_junction_to_rad_k` | 30 | K | > 0 | Temperature drop from GPU junction to radiator surface (cold plate, coolant loop, pump) | Placeholder; needs derivation |
| `emissivity` | 0.9 | - | > 0 to 1 | Infrared emissivity of the radiator coating | Typical radiator coating value [TBD: cite coating datasheet] |
| `solar_absorptivity` | 0.15 | - | 0 to 1 | Solar absorptivity of the coating (beginning of life; end-of-life will be higher) | Beginning-of-life value; needs end-of-life value |
| `rad_mass_kg` | 975 | kg | > 0 | Radiator structure mass | Assumed in original code [TBD] |
| `coolant_mass_kg` | 45 | kg | > 0 | Coolant mass in the loop | Assumed in original code [TBD] |
| `server_mass_kg` | 520 | kg | > 0 | Server/GPU hardware mass that shares the thermal swing | Assumed in original code [TBD] |
| `rad_cp_j_kg_k` | 900 | J/(kg·K) | > 0 | Specific heat of the radiator structure | Typical of aluminum (~900 J/kg/K) |
| `coolant_cp_j_kg_k` | 4700 | J/(kg·K) | > 0 | Specific heat of the coolant | Assumed in original code; coolant fluid not yet specified |
| `server_cp_j_kg_k` | 600 | J/(kg·K) | > 0 | Lumped specific heat of the server hardware | Assumed in original code [TBD] |
| `solar_flux_w_m2` | 1361 | W/m² | > 0 | Solar constant at Earth's distance | Standard value (~1361 W/m²) |
| `earth_albedo` | 0.3 | - | 0 to 1 | Average fraction of sunlight Earth reflects | Standard textbook average (~0.30) |
| `earth_ir_w_m2` | 237 | W/m² | > 0 | Average infrared emission of Earth | Standard textbook average (~237 W/m²) |
| `steps` | 720 | - | ≥ 36 | Time steps per orbit | Numerical setting |
| `n_orbits` | 5 | - | ≥ 1 | Orbits simulated before the final orbit is reported (lets the temperature settle) | Numerical setting |

## How to change an assumption

- **In Python:** `run_orbital_thermal_sim(0, power_w=200e3)`
- **From a file:** copy `config/default_assumptions.json`, keep only the lines you want to change, then run `python -m starmind.thermal --config my_case.json`
- **From the command line:** `python -m starmind.thermal --set power_w=200000 --set emissivity=0.85`
