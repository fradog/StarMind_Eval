# Terrestrial footprint and the space-versus-ground comparison

> **Status: preliminary.** A first-pass, per-kilowatt comparison. The cost inputs are secondary-sourced or placeholders (no Starship price or AI1 build cost has been published), the climate effects of rocket soot and re-entry are not quantified, and the ground side assumes a single average grid. The value is in showing **which assumptions decide the answer**, not in a verdict.

## The questions

1. **Launch.** How many launches does a million-satellite constellation need, and how much CO₂ do they emit?
2. **Re-entry.** How much aluminum oxide do the burned-up satellites inject into the upper atmosphere?
3. **Carbon, space versus ground.** For the same compute, how do the space option's launch emissions compare with a ground data center's electricity emissions?
4. **Cost, space versus ground.** What does each cost per kilowatt of compute per year, and what would have to change for space to win?

## How the model works

Everything is expressed **per kilowatt (kW) of average compute**, so the two options sit on the same footing. AI1 weighs 2,333 kg for 175 kW of average compute (the published 75 kW per ton [R16]): **13.3 kg per kW**.

The computers themselves are assumed to cost the same, weigh the same and refresh on the same cycle in both places, so they drop out. What differs is the satellite and its launch, against the building, power plant and electricity on the ground. Launch emissions come from a 2026 life-cycle assessment of Starship [R36], re-entry from peer-reviewed alumina work [R39], and ground figures from the IEA and Google [R40][R41][R42].

## Results

### Scale

The constellation's average compute is **175 GW**, or **1,533 TWh a year**. That is 3.7 times all the data centers on Earth in 2024 and **1.6 times the IEA's projection for the whole world's data centers in 2030** [R40]. Whichever way it is built, this is a very large load.

### 1. Launches and launch CO₂

At 36 satellites per Starship (the middle of the reported 30 to 43 [R48]) and a 5-year satellite life:

| Phase | Satellites per year | Launches per year | Per day | Tonnes to orbit per year | Launch CO₂ (Mt per year) |
|---|---|---|---|---|---|
| Building it (even pace over 13 years) | 76,923 | 2,137 | 5.9 | 179,462 | 6.0 |
| **Keeping it up (replacement)** | **200,000** | **5,556** | **15.2** | **466,600** | **15.7** |

Two cautions on the building phase. First, the even pace is a simplification: press reports say about 2,300 to 3,300 Starship launches by 2035 [R48], which at 30 to 43 per launch is roughly 100,000 satellites. If that is right (my inference), the remaining 900,000 would arrive in the last five years, about **5,000 launches a year**, close to the steady-state replacement rate. Second, every number scales with satellite life: halve it and launches, mass and re-entry all double.

Each Starship launch emits about **2.83 kt of CO₂** over its life cycle, 97% of it from burning propellant [R36]. An FAA-reviewed environmental assessment is reported to give about 3,500 t CO₂-equivalent [R37], which would put the steady-state total at 19.4 Mt a year instead of 15.7. That is about **34 kg of CO₂ per kg of satellite launched**. Only CO₂ is counted: soot, stratospheric water vapor and re-entry effects are not [R38].

### 2. Re-entry

When satellites burn up, their aluminum forms aluminum oxide nanoparticles in the upper atmosphere. A study of the process finds that a 250 kg satellite that is 30% aluminum makes about 30 kg of aluminum oxide, and projects about **360 tonnes a year** for all planned constellations combined, 646% above natural levels [R39]. Applied to AI1 (assuming the same 30% aluminum and the same yield, neither published for AI1):

| Quantity | Value |
|---|---|
| Satellites re-entering per year | 200,000 |
| Mass re-entering per year | 466,600 tonnes |
| Aluminum oxide per satellite | 280 kg |
| **Aluminum oxide per year** | **about 56,000 tonnes** |
| Compared with all other planned constellations [R39] | **156 times** |
| Compared with the natural level (about 48 t a year, derived from [R39]) | **about 1,160 times** |

The aluminum fraction matters: at 15% the figure is about 28,000 tonnes a year, at 40% about 74,700. What these particles do is unsettled. Atmospheric chemistry work finds a risk to ozone recovery [R39], while an MIT thesis modeling 13,900 re-entries a year by 2040 finds a modest radiative effect with a 1 to 2 year persistence, though larger per re-entry than aviation per flight [R49]. For the chemistry, the sign of the temperature effect and a scale check on particle surface area, see [`analysis_reentry.md`](analysis_reentry.md). The AI1 case is about 14 times more re-entries per year, each about 9 times heavier than the 250 kg satellite in the first study. That is far outside what either study examined, so the effect is unknown, not assumed large or small.

### 3. Carbon: space versus ground

Per kW of compute per year:

| Option | kg CO₂ per kW-year |
|---|---|
| **Space: launch CO₂ only** | **90** |
| Space with a 5× allowance for soot and water vapor (placeholder) | 449 |
| Ground, world data-center average grid (0.43 kg/kWh) | 4,520 |
| Ground, grid at 0.20 | 2,102 |
| Ground, grid at 0.10 | 1,051 |
| Ground, grid at 0.05 | 526 |
| Ground, grid at 0.01 | 105 |

The ground figure is power usage effectiveness of 1.2 (Google reports 1.09, Microsoft 1.17, an industry survey 1.54 [R42]) × 8,760 hours × the grid intensity. The 0.43 kg/kWh average comes from data centers emitting about 180 Mt of CO₂ on 415 TWh in 2024 [R40][R41].

![Carbon per kW of compute per year](../figures/terrestrial_carbon.png)

*Space bars cover launch CO₂ only; manufacturing and re-entry are excluded. Hatched: with a 5× placeholder allowance for non-CO₂ launch effects.*

Findings:

- **On launch CO₂ alone, space is about 50 times lower than a ground data center on an average grid.** For the whole fleet, launch emits about 16 Mt a year against about **790 Mt** for the same compute on the ground at 0.43, or about 92 Mt on a 0.05 grid.
- **A ground data center matches space only on a very clean grid**: below about **8.5 g CO₂/kWh** (10.6 with the higher launch-emissions figure), or about **43 g/kWh** with the 5× allowance. That is the territory of the cleanest wind, nuclear and hydro supply, not a typical grid.
- **Manufacturing would have to be very carbon-heavy to change this.** At the average grid, the satellite could carry about **1,660 kg of CO₂ per kg of satellite** before space lost its advantage. I did not model manufacturing and have not found a sourced figure for AI1's, so this is a ceiling to hold any future estimate against, not a measurement.
- **The omissions cut both ways.** The comparison leaves out the embodied carbon of ground data-center buildings (which would favor space) and the soot, water vapor and re-entry effects of launch (which would favor the ground). Nobody can currently say how those net out.

Non-CO₂ launch effects remain the largest unquantified item. The placeholder multiplier is the knob for them:

| Launch climate multiplier | Space (kg CO₂ per kW-year) | Break-even grid (g CO₂/kWh) |
|---|---|---|
| 1× (CO₂ only) | 90 | 8.5 |
| 2× | 180 | 17 |
| 5× | 449 | 43 |
| 10× | 898 | 85 |

### 4. Cost: space versus ground

Per kW of compute per year, computers excluded:

| | Calculation | Cost per kW-year |
|---|---|---|
| **Space** | ($8,000 build + $650/kg × 13.3 kg/kW launch) ÷ 5 years | **$3,333** |
| **Ground** | $10,000 ÷ 15 years + 1.2 × 8,760 h × $0.07/kWh | **$1,403** |

**At the default assumptions space costs about 2.4 times as much as the ground.** The launch price is $650 per kg (one launch-cost model's 2027 Starship case [R45]; no price has been published), the satellite build is $8,000 per kW (from Google's Suncatcher analysis as summarized in [R47]), and the ground infrastructure is $10,000 per kW (the low end of a JPL range [R43]).

Whole-fleet, per year, replacing satellites on the 5-year cycle: space about **$583 billion** (launch alone about $303 billion), against about **$245 billion** on the ground.

![Cost per kW of compute per year](../figures/terrestrial_cost.png)

*Space cost against launch price for three satellite-build costs, with the ground cost at two electricity prices.*

**Launch price alone does not close the gap.** With *free* launch, space is still $1,600 per kW-year, about 14% dearer than the ground, because the satellite build costs more per year than the ground option does. Launch price matters a lot, though:

| Launch price ($/kg) | Space cost ($/kW-year) | Relative to ground |
|---|---|---|
| 3,000 (Falcon 9 today, roughly) | 9,600 | 6.8× |
| 1,500 | 5,600 | 4.0× |
| **650** | **3,333** | **2.4×** |
| 300 | 2,400 | 1.7× |
| 200 | 2,133 | 1.5× |
| 100 | 1,867 | 1.3× |
| 0 | 1,600 | 1.1× |

Space reaches parity only when several things move together. Space cost relative to ground (1.0 = parity), by launch price and satellite build cost:

| Launch ($/kg) \ Build ($/kW) | 8,000 | 4,000 | 2,000 |
|---|---|---|---|
| 650 | 2.38 | 1.80 | 1.52 |
| 300 | 1.71 | 1.14 | **0.86** |
| 200 | 1.52 | **0.95** | **0.67** |
| 100 | 1.33 | **0.76** | **0.48** |

Other single changes that reach parity, all else at default:

| Change | Parity at |
|---|---|
| **Satellite design life** (the ground infrastructure is assumed to last 15 years) | **about 12 years** (10 years: 1.19×; 7 years: 1.70×) |
| Ground infrastructure cost | about $40,000 per kW (the high end of the JPL range [R43]); at $20,000 space is 1.61× |
| Electricity price | about $0.26 per kWh; at $0.15 space is 1.49× |

The **life** result reveals a structural disadvantage. A ground data center replaces only its computers every few years and keeps the building and power plant for 15 years or more. A satellite has to be replaced whole, array and radiator included, every time its computers refresh.

**Satellite mass changes the answer substantially.** The 75 kW per ton figure is ambiguous (peak or average) and one report cites an envelope up to 4,000 kg [R17]. If heavier satellites mean fewer per launch:

| Satellite mass | Satellites per launch | Launches per year | Launch CO₂ (Mt/yr) | Space cost | Alumina (t/yr) |
|---|---|---|---|---|---|
| 2,333 kg | 36 | 5,556 | 15.7 | 2.4× | 56,000 |
| 3,333 kg | 25 | 7,937 | 22.5 | 2.9× | 80,000 |
| 4,000 kg | 21 | 9,525 | 27.0 | 3.3× | 96,000 |

**Cross-checks with other analyses.** A summary of published studies finds orbital compute 2.5 to 10 times more expensive than ground at launch prices of $600 to $7,000 per kg [R46]; this model's 2.4× at $650 sits at the low end of that range. The JPL study's simple test, that launch plus build per kg must stay under ground capital cost per kW divided by satellite kg per kW [R43], gives **$750 per kg** for AI1; this model's launch plus build is **$1,250 per kg**. Google's analysis finds parity at about $200 per kg [R44], but it compares launched *power* cost against ground *energy* cost, a different and more favorable basis than the full-infrastructure comparison here.

### What would have to be true

For space to be **cheaper**, one of these combinations (all else as assumed):

- Launch at about $300/kg or below **and** a satellite build at about $2,000 to $4,000/kW; or
- Satellites lasting about 12 years or more; or
- Ground infrastructure near $40,000/kW, or electricity near $0.26/kWh.

For space to be **greener** on CO₂, the ground option would need power cleaner than about 9 g/kWh (about 43 g/kWh if soot and water vapor effects are 5× the CO₂), which is true only for the cleanest sources.

For the **footprint to be acceptable**, the re-entry question has to be answered: about 56,000 tonnes a year of aluminum oxide is 156 times what all other planned constellations are projected to produce, and nobody has studied that regime.

| Open question | Effect | Where it lives |
|---|---|---|
| What will a Starship launch actually cost, and what will AI1 cost to build? | Decides the cost comparison | `launch_cost_per_kg`, `spacecraft_build_cost_per_kw` |
| How long will AI1 last? | Parity near 12 years; also sets launch and re-entry rates | `design_life_years` |
| What does AI1 weigh, and how many fit on a launch? | Heavier means more launches, CO₂ and cost | `satellite_mass_kg`, `satellites_per_launch` |
| How much do soot, water vapor and re-entry add to launch's climate effect? | Sets the carbon break-even grid | `launch_climate_multiplier` |
| What are AI1's aluminum content and alumina yield? | Scales the re-entry figure linearly | `aluminum_mass_fraction`, `alumina_yield_per_kg_aluminum` |
| What would the ground alternative really draw its power from? | The carbon comparison depends on it | `grid_carbon_kg_per_kwh`, `ground_pue` |

## Limitations (read before quoting any number)

- **Computers excluded.** I assume they cost, weigh and refresh the same in both places. In space they must also survive radiation and be launched, which would add to the space side.
- **Ground side omits** land, water, permitting and the delays and cost of connecting large loads to the grid. Avoiding those is a main motivation for orbital proponents, so the comparison understates the ground's non-cost burdens.
- **Space side omits** operations, ground stations, insurance, launch failures and licensing, the debris and astronomy effects covered in the other analyses, and any economics of reusing Starship (reuse is already folded into the 2027 launch price from [R45], which is itself a model, not a quote).
- **One life-cycle figure for launch CO₂.** 2.83 kt per launch [R36] is an estimate; actual flights, the source of the methane and refueling for any orbital stages could change it. A different assessment reports 3.5 kt [R37].
- **Non-CO₂ launch effects and re-entry effects are not converted to CO₂-equivalent.** The multiplier is a placeholder, and these effects could be larger or smaller than CO₂.
- **Re-entry numbers assume AI1 resembles the satellites studied.** AI1 is far larger, may be designed to burn up completely, and its aluminum content is unknown.
- **Steady-state replacement.** The ramp, early failures, upgrades and growth are not modeled.
- **Average world grid for the ground comparison.** A ground data center can buy clean power; a cleaner grid is shown in the table.
- **Secondary and placeholder inputs.** The cost figures come from secondary summaries, the ground life and electricity price are my assumptions, and the satellites per launch come from press coverage of the FCC order.

## How to reproduce

```bash
python -m starmind.terrestrial                  # print the report
python -m starmind.terrestrial --plot           # also regenerate the figures
python -m starmind.terrestrial --set launch_cost_per_kg=200 --set spacecraft_build_cost_per_kw=4000
python -m starmind.terrestrial --set launch_climate_multiplier=5
python -m starmind.terrestrial --set grid_carbon_kg_per_kwh=0.05
```

The numbers here are checked by tests in `tests/test_terrestrial.py`, including checks that each break-even value really equalizes the two options.

## References

See [`assumptions.md`](assumptions.md): [R15] and [R16] (design figures); [R17] (mass envelope); [R26] (FCC order); [R36] and [R37] (launch emissions); [R38] (what life-cycle assessments omit); [R39] and [R49] (re-entry); [R40] and [R41] (data-center energy and emissions); [R42] (PUE); [R43] to [R47] (cost studies); [R48] (satellites per launch).
