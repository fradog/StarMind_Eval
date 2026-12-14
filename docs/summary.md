# Summary: what the six analyses say about StarMind AI1

> **Status: preliminary.** This ties together the thermal, power, debris, astronomy, terrestrial and radiation analyses. Every headline number below is computed by `python -m starmind.summary` from the same models and defaults, and a test (`tests/test_summary.py`) fails if this page and the models disagree. The inputs are SpaceX's current published figures as reported by secondary sources [R16], plus placeholders where nothing is published. Read the numbers as "what follows from these assumptions", not as predictions.

## The bottom line

The design is not obviously impossible, but each of the six analyses finds a place where the published figures leave little or no room, or where the scale of a million satellites changes the answer.

- **Heat.** At the 175 kW average load the radiator keeps the chips 6.9 K inside their limit. At the 250 kW peak it would not: the chips would run 21 K too hot if the peak were sustained. The design works only because the peak is short.
- **Power.** On the worst eclipse day the array, after five years of degradation, supplies only 0.80x of what the average load needs. The design looks sized for an orbit with no eclipse.
- **Debris.** If satellites die at the rate Starlink's reports imply, about 4,705 dead satellites (10,978 tonnes) would be sitting in orbit after 15 years, and they would collide with each other about 77 times a year, mostly in the top two shells.
- **Astronomy.** One satellite overhead would be about 21 times brighter than professional telescopes can tolerate, and a Rubin-like site would see about 8,300 sunlit satellites above 20 degrees at the end of twilight.
- **Terrestrial.** Launch CO2 is small next to what a ground data center emits from electricity (about 50 times less), but the constellation needs 5,556 launches a year to stay at full size, its re-entry alumina is far beyond anything else planned, and on cost the space option is about 2.4 times the ground one.
- **Radiation.** Behind 10 mm of aluminum, the chips would absorb about 980 rad(Si) over five years in the 565-585 km shell but about 9,991 rad(Si) in the 946-978 km shell. Against the 2,000 rad(Si) at which Google's test chip memory began to misbehave, 4 of 6 shells exceed it. Nvidia has not published Rubin's tolerance, so this is a comparison with another chip, not a verdict.

No single finding is fatal on its own. Together they say that **a five-year satellite life and a 1,000,000-satellite fleet drive almost everything**, and that the open questions are mostly about numbers SpaceX has not published.

## The orbit setup in each analysis

The analyses do not all describe the orbit the same way, which can be confusing. `thermal.py` and `sensitivity.py` take a **beta angle** directly. The other modules start from an **altitude and inclination**, and the beta angle follows from them. This section shows how the pieces fit together.

**Beta angle** is the angle between the Sun direction and the orbit plane. Beta 0° means the Sun lies in the orbit plane (the longest eclipses). Beta near 90° means the Sun is nearly perpendicular to the plane, so the satellite stays in sunlight. Beta depends on the inclination, the time of year and, for sun-synchronous orbits, the local time of the ascending node (LTAN).

**The default orbit.** 575 km altitude, sun-synchronous, inclination 97.7°, LTAN 06:00 (a "dawn-dusk" orbit), period 96.0 minutes. This matches the FCC's 565-585 km sun-synchronous shell [R26]. Because the orbit rides along the day-night boundary, beta stays between 59° and 90° all year.

| Analysis | Altitude | Inclination | Beta angle | Notes |
|---|---|---|---|---|
| Thermal and junction temperature | 575 km | Not needed (beta is the input) | Sweeps 0°, 30°, 60°, 85° and 90°; reports the worst | Beta 0° is the worst case at 86.0 °C radiator temperature, but the dawn-dusk orbit never reaches it (see below) |
| Power | 575 km | 97.7° (sun-synchronous, computed) | 59° to 90° over the year | Eclipse on 97 days a year, up to 21.1 minutes |
| Debris | Middle of each of the six FCC shells (559 to 984.5 km) | Each shell's own (29°, 97.7°, 30°, 97.2°, 30°, 99.4°) | Not used | Satellites split equally, 166,667 per shell |
| Astronomy | Overhead brightness at 575 km; sky counts over the six shells | Each shell's own | Not used; sun-synchronous planes at LTAN 06:00 | Observer at latitude -30.24° |
| Terrestrial | Not used | Not used | Not used | Everything is per kilowatt, from satellite mass and launch counts |
| Radiation | Middle of each of the six FCC shells (559 to 984.5 km) | Each shell's own (29°, 97.7°, 30°, 98.3°, 30°, 99.4°); sun-synchronous shells use the inclination that makes them sun-synchronous | Not used | Trapped-radiation models, one day of orbit averaged per shell; dose depends mainly on altitude and inclination |

**How the thermal beta values map onto the real orbit.** The thermal sweep includes beta 0° and 30°, which the 575 km dawn-dusk orbit never has. Those angles apply to the **inclined shells** (29° and 30°, the first, third and fifth of the six FCC shells), where beta can reach roughly 52° to 53° (the inclination plus the Sun's 23.4° maximum tilt), and to any orbit whose LTAN is not near dawn or dusk. Restricting the thermal sweep to the angles the default orbit actually sees (60°, 85° and 90°) changes the margin at the peak from -21.0 K to -20.3 K, and the conclusion does not change. The radiator temperature depends only weakly on beta: 86.0 °C at 0°, 84.7 °C at 85° and 84.5 °C at 90°.

**Eclipse lengths at 575 km** (for reading the thermal and power analyses together): about 35.5 minutes per orbit at beta 0°, 33.4 at 30°, 19.8 at 60° and none at 85°. The 21.1-minute longest eclipse in the power analysis is the 59° beta end of the year.

### How much of the year is spent near 90°?

Beta reaches 90° only twice a year, at the two moments the Sun's declination passes the value that puts it exactly perpendicular to the orbit plane, so "time at 90°" is really "time close to 90°". For the default dawn-dusk orbit:

| Beta at or above | Days a year |
|---|---|
| 66.5° (no eclipse at 575 km) | 268 days (73%) |
| 85° | 54 days |
| 88° | 20 days |
| 89° | 12 days |

The remaining 97 days are eclipse days, with beta between 59° and 66.5°.

Two cautions. First, the beta curve comes from a simple sine model of the Sun's declination, which ignores the equation of time and Earth's orbital eccentricity, so the counts near 90° could shift by days. Second, high beta matters less than it looks: radiator temperature differs by only about 0.2 K between beta 85° and 90°, and what changes the design is crossing 66.5°, where eclipses begin. Time near 90° is a curiosity; time below 66.5° is what sizes the battery and array.

### Is the aim to maximize sun exposure?

For the three sun-synchronous shells, plausibly yes. The sources I have say a dawn-dusk orbit keeps the Sun angle high [R19], and those shells' inclinations (97.7°, 97.2° and 99.4°) are the ones that make sun-synchronous dawn-dusk possible. But I could not find a SpaceX statement of the actual node time or the reason for choosing these shells, and the 06:00 node time used here is an assumption. Three limits apply:

1. **Half the shells are not sun-synchronous.** The three inclined shells (26-32° and 30°) have no dawn-dusk option. Their orbits spend about 35 minutes of each 96-minute orbit in shadow when beta is near 0°, and beta swings between 0° and roughly 53° through the year.
2. **Sun exposure is not maximized even in the dawn-dusk shells.** Beta stays above 66.5° only 73% of the year at 575 km, so these satellites are in shadow on 97 days a year. The array margin on the worst eclipse day is 0.80x, so the sizing looks as if eclipses were not planned for.
3. **The result is robust to small node-time errors.** If the node time slips by 15 minutes, the maximum beta falls from about 90° to about 86° and the eclipse season grows from 97 to 99 days. At half an hour off, the maximum beta is about 83° and eclipse days rise to 105. The dawn-dusk benefit does not need an exact node time. Moving the node time by 2 hours or more changes the picture completely (eclipses every day).

## Headline numbers

### Thermal (`docs/analysis_junction_temperature.md`)

*Orbit: 575 km, beta swept over 0°, 30°, 60°, 85° and 90°.*

| Result | Value |
|---|---|
| Margin at the average load | +6.9 K |
| Margin if the peak were sustained | -21.0 K |
| Margin at the peak using only beta angles the dawn-dusk orbit reaches | -20.3 K |
| Radiator area a sustained peak needs (160 m² published) | 209 m² |
| How long the peak can last | about 3 minutes |

A sustained 250 kW would need about 31% more radiator, or chips that tolerate 116 °C, or a load cut to about 192 kW. Better emissivity alone cannot fix it. The 3-minute figure uses a placeholder thermal mass; four times the mass gives about 11 minutes.

### Power (`docs/analysis_power.md`)

*Orbit: 575 km, sun-synchronous at 97.7°, LTAN 06:00, beta 59° to 90°.*

| Result | Value |
|---|---|
| Sun-synchronous inclination at the default altitude | 97.7° |
| Orbital period | 96.0 minutes |
| Beta angle range over the year | 59° to 90° |
| Days a year with beta at or above 85 degrees | 54 days |
| Days a year with beta at or above 89 degrees | 12 days |
| Eclipse-free days per year | 268 days |
| Eclipse days per year | 97 days |
| Solar capacity factor of the whole constellation (start of life, equal shares) | 0.817 |
| Same, averaged over the design life | 0.763 |
| Solar energy generated per year | 1,505 TWh |
| Sun-synchronous shells: average array output versus load (start of life) | 1.16 times |
| Inclined shells: average array output versus load (start of life) | 0.80 times |
| Rated array power an inclined-shell satellite needs to cover the load at end of life | 302 kW |
| Longest eclipse | 21.1 minutes |
| Array margin on the worst eclipse day after 5 years | 0.80x |
| Installed battery capacity | 205 kWh |
| Array plus battery share of the mass budget | 95% |

A dawn-dusk orbit is eclipse-free only when the sun is high enough above the orbit plane. For about a quarter of the year it is not. On the worst day the 210 kW array (183 kW after five years) can carry only about 139 kW of load. Fixes exist (a bigger array, throttling compute in eclipse, a higher orbit), but the array and battery already use 95% of the published mass budget.

Across the whole constellation, the capacity factor depends on the shell. The three sun-synchronous shells average about 0.97, because they are almost never in shadow. The three inclined shells average about 0.67, because they spend roughly a third of each orbit in shadow. The fleet figure depends on the split between shells, which is not published (0.817 if equal; 0.67 to 0.97 across the range). What matters is the satellite-by-satellite balance: against a 175 kW average load, a dawn-dusk satellite's arrays produce about 1.16 times the load on average, but an inclined-shell satellite's produce only about 0.80 times, and would need about 302 kW of rated arrays at end of life to cover it. This assumes arrays that always face the Sun; if AI1's arrays turn about a single axis, the dawn-dusk shells would fall to about 0.25 (`docs/analysis_power.md`).

### Debris (`docs/analysis_debris.md`)

*Orbits: the six FCC shells at their mid-altitudes and inclinations; 166,667 satellites each.*

| Result | Value |
|---|---|
| Dead-satellite mass after the license term | 10,978 tonnes |
| Dead satellites after the license term | 4,705 |
| Dead-dead collisions per year | 77 a year |
| Failure-rate improvement for one dead-dead collision a year | 6 times better |

The lowest shells meet the five-year disposal rule only if a dead satellite tumbles; edge-on it fails even at 565-585 km. The top two shells (946-978 km and 967-1,002 km) fail in every case, taking decades to centuries to decay, and the FCC's accepted debris plan covers only altitudes below 600 km [R26]. One collision between large satellites would create about 2,900 fragments larger than 10 cm. The failure rate is derived from SpaceX's own Starlink report [R23]; it is the single most uncertain input here.

### Astronomy (`docs/analysis_astronomy.md`)

*Orbits: overhead brightness at 575 km; sky counts over all six shells, sun-synchronous planes at LTAN 06:00.*

| Result | Value |
|---|---|
| Brightness of one satellite overhead (magnitude) | 3.7 |
| Darkening needed to reach magnitude 7 | 21 times |
| Sunlit satellites above 20 degrees at 18 degrees depression | 8,300 |
| Streaks per 15 s exposure at 18 degrees | 16 |

Brightness is scaled by area from measured Starlink satellites [R31][R32], so it is the least certain part of this analysis: AI1's actual surface finish is unpublished. Site latitude matters; the same sky model gives about 16,900 at Hawaii, 15,900 at Arizona and 13,200 over central Europe.

### Terrestrial (`docs/analysis_terrestrial.md`)

*Orbit: not used. Everything is per kilowatt, from satellite mass and launch counts.*

| Result | Value |
|---|---|
| Compute versus the IEA 2030 world data-center projection | 1.6 times |
| Launches per year to keep the constellation up | 5,556 |
| Launch CO2 per year | 15.7 Mt |
| Aluminum oxide from re-entry per year | 56,000 tonnes |
| Re-entry particle surface versus natural aerosol (50 nm, 2 years) | 1.65 times |
| Particle diameter at which the two are equal | 82 nm |
| Ground carbon versus space (launch only) | 50 times |
| Grid intensity where ground matches space | 8.5 g |
| Space cost versus ground | 2.4 times |
| Satellite life where costs match | 12 years |

The re-entry surface figure compares the area of the alumina particles (50 nm, kept for 2 years) with the natural stratospheric aerosol in the polar layer at 15 to 30 km. It is an upper bound on the surface, not a prediction of ozone loss; the chemistry, particle size and even the sign of the temperature effect are unsettled (see `docs/analysis_reentry.md`). The 8.5 g figure is grams of CO2 per kWh. Only launch CO2 is counted on the space side; soot, stratospheric water vapor and re-entry effects are not quantified [R36][R39], so the 50-times advantage is an upper bound on the carbon case, not a settled result. On cost, even free launch would leave space about 1.1 times the ground option.

### Radiation (`docs/analysis_radiation.md`)

*Orbits: the six FCC shells at their mid-altitudes and inclinations. 10 mm of aluminum around the chips, a five-year life, protons half solar minimum and half solar maximum.*

| Result | Value |
|---|---|
| Dose over the design life in the 565-585 km shell | 980 rad(Si) |
| Dose over the design life in the worst shell (946-978 km) | 9,991 rad(Si) |
| Chip dose tolerance assumed | 2,000 rad(Si) |
| Shells where the dose exceeds that tolerance | 4 of 6 |
| Model dose versus Google's published figure | 1.8 times |
| Upsets per GPU per year in the 565-585 km shell, before error correction | 1.4 upsets |
| Upsets per year across the whole constellation | 411 million |
| Upsets per second across the constellation that error correction cannot fix | 0.7 |
| Mass of the aluminum shield around the compute rack | 135 kg |
| Shield mass as a share of the satellite | 5.8% |
| Aluminum needed in the worst shell to reach 150 rad per year | 159 mm |
| Worst-shell array exposure versus the fluence that cost silicon cells under 30% | 0.53 times |

The dose comes from NASA's trapped-radiation models run for each shell [R64], and the model runs 1.8 times above Google's published dose for a similar orbit [R60][R61], so the doses are on the high side; even divided by 1.8, three of six shells still exceed 2,000 rad(Si). The tolerance is the dose at which Google's TPU memory began to show irregularities; the same chip had no hard failure to 15,000 rad(Si) [R60], and with that figure every shell passes. Nvidia has not published Rubin's tolerance [R65]. Upset rates use a cross-section measured on a different, much smaller board [R62] and are the least certain numbers here. Shielding does little for upsets and gives diminishing returns for dose. The array figure is an exposure comparison, not a predicted power loss.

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
| Radiation dose | Low to medium | Environment from NASA models and checked against one published value (the model runs about 1.8 times high); Rubin's tolerance, shield design and shell split are unpublished |
| Radiation upsets and array damage | Very low | Cross-section borrowed from another chip; array result is an exposure comparison, not a power loss |
| Re-entry alumina and ozone | Very low | Particle size, oxide yield and the chemistry on real particles are unresolved; several sources were read only as abstracts |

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
| What does re-entry alumina do to temperature and ozone? | `docs/analysis_reentry.md` | `python -m starmind.reentry` |
| What does radiation do to the chips and arrays? | `docs/analysis_radiation.md` | `python -m starmind.radiation` |
| Reprint every headline number | this page | `python -m starmind.summary` |
