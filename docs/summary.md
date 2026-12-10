# Summary: what the five analyses say about StarMind AI1

> **Status: preliminary.** This ties together the thermal, power, debris, astronomy and terrestrial analyses. Every headline number below is computed by `python -m starmind.summary` from the same models and defaults, and a test (`tests/test_summary.py`) fails if this page and the models disagree. The inputs are SpaceX's current published figures as reported by secondary sources [R16], plus placeholders where nothing is published. Read the numbers as "what follows from these assumptions", not as predictions.

## The bottom line

The design is not obviously impossible, but each of the five analyses finds a place where the published figures leave little or no room, or where the scale of a million satellites changes the answer.

- **Heat.** At the 175 kW average load the radiator keeps the chips 6.9 K inside their limit. At the 250 kW peak it would not: the chips would run 21 K too hot if the peak were sustained. The design works only because the peak is short.
- **Power.** On the worst eclipse day the array, after five years of degradation, supplies only 0.80x of what the average load needs. The design looks sized for an orbit with no eclipse.
- **Debris.** If satellites die at the rate Starlink's reports imply, about 4,705 dead satellites (10,978 tonnes) would be sitting in orbit after 15 years, and they would collide with each other about 77 times a year, mostly in the top two shells.
- **Astronomy.** One satellite overhead would be about 21 times brighter than professional telescopes can tolerate, and a Rubin-like site would see about 8,300 sunlit satellites above 20 degrees at the end of twilight.
- **Terrestrial.** Launch CO2 is small next to what a ground data center emits from electricity (about 50 times less), but the constellation needs 5,556 launches a year to stay at full size, its re-entry alumina is far beyond anything else planned, and on cost the space option is about 2.4 times the ground one.

No single finding is fatal on its own. Together they say that **a five-year satellite life and a 1,000,000-satellite fleet drive almost everything**, and that the open questions are mostly about numbers SpaceX has not published.

## Headline numbers

### Thermal (`docs/analysis_junction_temperature.md`)

| Result | Value |
|---|---|
| Margin at the average load | +6.9 K |
| Margin if the peak were sustained | -21.0 K |
| Radiator area a sustained peak needs (160 m² published) | 209 m² |
| How long the peak can last | about 3 minutes |

A sustained 250 kW would need about 31% more radiator, or chips that tolerate 116 °C, or a load cut to about 192 kW. Better emissivity alone cannot fix it. The 3-minute figure uses a placeholder thermal mass; four times the mass gives about 11 minutes.

### Power (`docs/analysis_power.md`)

| Result | Value |
|---|---|
| Eclipse days per year | 97 days |
| Longest eclipse | 21.1 minutes |
| Array margin on the worst eclipse day after 5 years | 0.80x |
| Installed battery capacity | 205 kWh |
| Array plus battery share of the mass budget | 95% |

A dawn-dusk orbit is eclipse-free only when the sun is high enough above the orbit plane. For about a quarter of the year it is not. On the worst day the 210 kW array (183 kW after five years) can carry only about 139 kW of load. Fixes exist (a bigger array, throttling compute in eclipse, a higher orbit), but the array and battery already use 95% of the published mass budget.

### Debris (`docs/analysis_debris.md`)

| Result | Value |
|---|---|
| Dead-satellite mass after the license term | 10,978 tonnes |
| Dead satellites after the license term | 4,705 |
| Dead-dead collisions per year | 77 a year |
| Failure-rate improvement for one dead-dead collision a year | 6 times better |

The lowest shells meet the five-year disposal rule only if a dead satellite tumbles; edge-on it fails even at 565-585 km. The top two shells (946-978 km and 967-1,002 km) fail in every case, taking decades to centuries to decay, and the FCC's accepted debris plan covers only altitudes below 600 km [R26]. One collision between large satellites would create about 2,900 fragments larger than 10 cm. The failure rate is derived from SpaceX's own Starlink report [R23]; it is the single most uncertain input here.

### Astronomy (`docs/analysis_astronomy.md`)

| Result | Value |
|---|---|
| Brightness of one satellite overhead (magnitude) | 3.7 |
| Darkening needed to reach magnitude 7 | 21 times |
| Sunlit satellites above 20 degrees at 18 degrees depression | 8,300 |
| Streaks per 15 s exposure at 18 degrees | 16 |

Brightness is scaled by area from measured Starlink satellites [R31][R32], so it is the least certain part of this analysis: AI1's actual surface finish is unpublished. Site latitude matters; the same sky model gives about 16,900 at Hawaii, 15,900 at Arizona and 13,200 over central Europe.

### Terrestrial (`docs/analysis_terrestrial.md`)

| Result | Value |
|---|---|
| Compute versus the IEA 2030 world data-center projection | 1.6 times |
| Launches per year to keep the constellation up | 5,556 |
| Launch CO2 per year | 15.7 Mt |
| Aluminum oxide from re-entry per year | 56,000 tonnes |
| Ground carbon versus space (launch only) | 50 times |
| Grid intensity where ground matches space | 8.5 g |
| Space cost versus ground | 2.4 times |
| Satellite life where costs match | 12 years |

The 8.5 g figure is grams of CO2 per kWh. Only launch CO2 is counted on the space side; soot, stratospheric water vapor and re-entry effects are not quantified [R36][R39], so the 50-times advantage is an upper bound on the carbon case, not a settled result. On cost, even free launch would leave space about 1.1 times the ground option.

## Themes that cut across the analyses

1. **Peak versus average.** SpaceX quotes 250 kW peak and 175 kW average, and the thermal margin (3 minutes of peak) and power margin (0.80x) both hinge on which one the satellite really sustains. The radiator is sized for roughly the average; the array looks sized for no eclipse at all.
2. **Sun-synchronous orbits trade one problem for another.** Dawn-dusk orbits give near-continuous sunlight, but satellites there are lit during twilight, when astronomers observe, and the higher shells decay too slowly to meet the five-year rule.
3. **Scale changes the question.** One AI1 is a spacecraft engineering problem. A million of them is 175 GW of compute (1.6 times the world's projected 2030 data-center demand), 15 launches a day, and an atmospheric injection that dwarfs everything else planned.
4. **The upper shells carry most of the debris risk.** Slow decay, dead-dead collisions and the FCC's own caveat (its debris plan was accepted only below 600 km) all concentrate in the higher shells.
5. **Satellite life drives everything.** Halving the five-year life doubles launches and re-entry, and doubles the launch share of cost. The cost break-even is a life of about 12 years, more than twice the design life.

## How much to trust this

| Area | Confidence | Why |
|---|---|---|
| Orbital mechanics (eclipse, beta, decay physics) | High | Standard geometry; decay model reproduces SpaceX's reported Starlink figure (0.84 years versus 0.81 reported) |
| Thermal and power margins | Medium | Simple single-node model; secondary-sourced AI1 figures; placeholder junction drop and thermal mass |
| Debris counts | Low to medium | Hangs on the failure rate and on how dead satellites tumble |
| Astronomy brightness | Low to medium | Scaled from other satellites by area; AI1 finish unpublished |
| Carbon and cost | Low | Starship price, AI1 build cost and soot effects are unpublished or placeholders |

## What would most improve this work

1. The **primary source** for the current AI1 figures (SpaceX's own page or the FCC filing), to replace secondary reports.
2. AI1's actual **failure rate and disposal plan**, since the debris results scale directly with it.
3. A **measured brightness** of an AI1-class satellite, or its surface properties.
4. **Starship cost and satellite build cost**, to replace the cost placeholders.
5. A **real junction-to-radiator temperature drop** and thermal mass, to replace the placeholders in the thermal analysis.

## Limitations

These are first-pass models with no peer review. They use simplified geometry, a single-node thermal model, a gas-model collision rate, and a statistical sky model. Several inputs are secondary-sourced or placeholders, and each analysis document lists which ones. All defaults are adjustable (see `docs/assumptions.md`), and any number on this page can be regenerated with your own values using `--set` or a config file.

## Where to look in the repo

| Question | Document | Command |
|---|---|---|
| Does the radiator work? | `docs/analysis_junction_temperature.md` | `python -m starmind.sensitivity` |
| Is there enough power? | `docs/analysis_power.md` | `python -m starmind.power` |
| What happens to dead satellites? | `docs/analysis_debris.md` | `python -m starmind.debris` |
| What would astronomers see? | `docs/analysis_astronomy.md` | `python -m starmind.astronomy` |
| Space versus ground? | `docs/analysis_terrestrial.md` | `python -m starmind.terrestrial` |
| Reprint every headline number | this page | `python -m starmind.summary` |
