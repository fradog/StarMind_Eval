# Radiation damage: chips, memory, solar arrays and shielding

> **Status: preliminary.** This is a first-principles scale check, validated against one published number, not a replacement for the standard dose codes. The chip tolerance and upset rate for the Nvidia Rubin hardware are **not published**; the defaults come from public tests of other chips and are marked UNVERIFIED. Read the results as "what follows if Rubin behaves like the chips that have been tested".

## The questions

1. How much radiation does a satellite absorb over its five-year life in each of the six FCC shells, and is that more than a commercial AI chip is known to tolerate?
2. How often will energetic protons upset a GPU, and what does that mean for a constellation of a million satellites?
3. What does the radiation do to the solar arrays?
4. How much aluminum shielding does it take, and what does the shielding weigh?

## What is known and how well

| Piece | Status | Source |
|---|---|---|
| AI1 carries an Nvidia Vera Rubin NVL72-class rack: 72 Rubin GPUs and 36 Vera CPUs | Reported by several outlets; Nvidia says the space system uses radiation-tolerant parts | [R65] |
| The rack has "extra radiation shielding and fault tolerance", draws about 220 kW | One trade report; thickness and design unpublished | [R66] |
| Shielded dose for a TPU in a 650 km dawn-dusk orbit: about 150 rad per year behind 10 mm aluminum equivalent | Google's published figure, used here to check the model | [R60][R61] |
| TPU memory first misbehaved at 2,000 rad(Si); no hard failure up to 15,000 rad(Si) on one chip | Measured in a 67 MeV proton beam, for Google's Trillium chip, not for Rubin | [R60] |
| Upset cross-section of a commercial AI board: average 1.0e-9 cm² per device (range 2.5e-10 to 4.2e-9) at 200 MeV | Measured on a Jetson TX2, not Rubin | [R62] |
| Trapped-radiation environment | NASA AP-8 and AE-8 models, run for each shell | [R64] |
| Solar-cell damage equivalence and a silicon cell tolerance at 1e15 electrons per cm² | Published, but only enough to compare, not to predict a power loss | [R63][R69] |
| Rubin's own dose tolerance, memory cross-section, shield thickness and shield area | **Not published.** Placeholders | |

The Jetson Orin test [R68] and a Jetson Xavier NX estimate [R70] were read only as abstracts or summaries, and are used for context, not as inputs.

## How the model works

**Environment.** The NASA AP-8 (protons) and AE-8 (electrons) trapped-radiation models give the number of particles above each energy at any point in space. They are run once for each shell with SpacePy's IRBEM library, over one day of circular orbit so the satellite crosses every longitude, including the South Atlantic Anomaly, where the inner radiation belt reaches down to satellite altitudes [R64]. The result is stored in `src/starmind/data/trapped_flux.csv`, so the project does not need SpacePy to run. Sun-synchronous shells use the inclination that makes them sun-synchronous at their altitude, the same as the power analysis.

**Dose behind a shield.** Each proton loses energy crossing the aluminum (Bethe stopping power, continuous slowing down). The dose in silicon is the stopping power of the protons that get through, summed over the spectrum. Electrons use a published range-energy fit; X-rays made as electrons stop in the shield are added with a yield formula. The shielding is spherical: the same thickness on every side.

**Solar-cycle weighting.** The trapped proton belt at satellite altitudes is larger at solar minimum and smaller at solar maximum. The default takes half of each; a setting runs from 0 (solar minimum, conservative) to 1.

**Upsets.** The upset rate of one GPU is its cross-section times the flux of protons that arrive at the chips with at least a threshold energy after crossing the shield. A fraction of upsets is assumed not to be fixed by error correction and costs a few minutes of GPU time each.

**Solar arrays.** Particles reaching the cells through the cover glass are counted as an equivalent fluence of 1 MeV electrons, using the standard exchange rate of 3,000 electrons for each 10 MeV proton [R63].

**Shield mass.** Thickness times the shielded area times the density of aluminum.

## Check against Google's published dose

Google published a shielded five-year dose for its Project Suncatcher TPU in a dawn-dusk orbit at a mean altitude of 650 km [R60], which another paper describes as about 150 rad per year behind 10 mm of aluminum equivalent [R61]. The model was run for exactly that orbit and shield. It was **not** adjusted to match.

| | rad(Si) per year |
|---|---|
| Google (published) | 150 |
| Model, solar maximum protons | 223 |
| Model, default (half and half) | 276 |
| Model, solar minimum protons | 330 |

The model runs **1.5 to 2.2 times above** Google's figure. Possible reasons, none of which I can separate from the outside: AP-8 is an old model and I could not verify its accuracy at these altitudes; Google does not say which solar condition, which shielding geometry or which code it used; and a one-sided slab gives a lower dose than the spherical shell used here. The practical reading is that the model is within a factor of about two and on the high side, so conclusions that hold even after dividing the dose by 1.8 are robust. The text below says when that matters.

## Results

### Total dose by shell

Default settings: 10 mm of aluminum, a five-year life, half solar-cycle weighting, and a 2,000 rad(Si) chip tolerance.

| Shell (middle altitude) | Inclination | Dose per year, rad(Si) | Dose over 5 years | Tolerance ÷ dose | Same, if the model is 1.8 times too high |
|---|---|---|---|---|---|
| 550-568 km | 29° | 423 | 2,116 | 0.95 | 1.7 |
| 565-585 km | 97.7° | 196 | 980 | 2.0 | 3.8 |
| 686-718 km | 30° | 785 | 3,925 | 0.51 | 0.94 |
| 707-744 km | 98.3° | 371 | 1,857 | 1.1 | 2.0 |
| 946-978 km | 30° | 1,998 | 9,991 | 0.20 | 0.37 |
| 967-1,002 km | 99.4° | 935 | 4,673 | 0.43 | 0.79 |

Three things stand out.

- **Altitude dominates.** The two shells near 1,000 km take 5 to 10 times the dose of the 565-585 km shell, because the inner proton belt is much stronger there. The 946-978 km shell at 30° gets the most, consistent with an inclined orbit spending a larger share of its time in the South Atlantic Anomaly, where the belt reaches lowest.
- **Four of six shells exceed the assumed tolerance over five years** at 2,000 rad(Si). Even if the model is 1.8 times too high, three still do. The default shell (565-585 km) has a margin of about 2 and is consistent with Google's own conclusion for a similar orbit.
- **The answer depends on what "tolerance" means.** At 2,000 rad(Si) the HBM memory of Google's chip began to show irregularities. The same chip showed no hard failure up to the 15,000 rad(Si) tested [R60]. Using 15,000 rad(Si), every shell passes, the worst with a margin of 1.5. Whether a chip with memory errors but no hard failure is acceptable for AI work, with error correction, is a design decision.

### What shielding buys

| Aluminum | 550-568 km | 565-585 km | 686-718 km | 707-744 km | 946-978 km | 967-1,002 km | Mass over 5 m² |
|---|---|---|---|---|---|---|---|
| 0.5 mm | 99,223 | 132,934 | 217,505 | 211,435 | 633,194 | 468,071 | 6.7 kg |
| 1 mm | 18,037 | 37,177 | 39,471 | 56,114 | 112,718 | 111,781 | 13.5 kg |
| 2 mm | 6,240 | 12,510 | 12,925 | 18,700 | 35,503 | 36,516 | 27 kg |
| 5 mm | 2,883 | 2,069 | 5,448 | 3,523 | 14,024 | 8,094 | 67 kg |
| 10 mm | 2,116 | 980 | 3,925 | 1,857 | 9,991 | 4,673 | 135 kg |
| 20 mm | 1,738 | 781 | 3,193 | 1,492 | 8,127 | 3,756 | 270 kg |
| 30 mm | 1,114 | 487 | 2,039 | 950 | 5,245 | 2,422 | 405 kg |

*Dose over five years, rad(Si). Individual values carry a few percent of numerical noise from the tabulated energies.*

The first millimeters of aluminum remove most of the dose, but not enough. In the 565-585 km shell, adding 0.5 mm cuts the dose from about 416,000 rad(Si) per year to about 26,600, nearly all of it from electrons; the table above shows that figure as 132,934 because it is a five-year total. Most of the electrons in this orbit have low energy and are stopped by a thin layer. Beyond about 5 mm the electrons are gone and what remains is carried by protons energetic enough to cross the metal, so thicker shielding returns less and less: tripling the mass from 10 to 30 mm roughly halves the dose in the worst shell. The figure below splits the yearly dose by source for two shells. **The thin-shield, electron-dominated part is the least checked part of the model**: the comparison with Google's published dose is at 10 mm, where protons dominate, and AE-8 has no polar or auroral electrons, so treat the values below about 3 mm as good to a factor of a few at best.

![What the dose is made of, and what shielding removes](../figures/radiation_dose_by_source.png)

Bringing the worst shell down to Google's 150 rad per year would take about 159 mm of aluminum. Over the placeholder 5 m² that is more than 2 tonnes, about nine tenths of the satellite's published mass of 2,333 kg. The practical options for the upper shells are a chip that tolerates more dose, a lower orbit, or much less shielded area; heavier shielding does not close the gap.

### Single-event upsets

| Shell | Upsets per GPU per year (before error correction) | Upsets that need recovery per GPU per year |
|---|---|---|
| 550-568 km | 3.1 | 0.15 |
| 565-585 km | 1.4 | 0.07 |
| 686-718 km | 5.7 | 0.28 |
| 707-744 km | 2.7 | 0.13 |
| 946-978 km | 14.7 | 0.73 |
| 967-1,002 km | 6.8 | 0.34 |

With 72 GPUs on each of a million satellites, that is about 411 million upsets a year across the constellation, and about 0.7 per second that error correction cannot fix and that interrupt a GPU. Per GPU the time lost is negligible (at most about 0.0007%), because a recovery takes minutes and events are rare. Two things make this number much less certain than the dose:

- **The cross-section is borrowed.** The only measured value used is for a small embedded board [R62]. A Rubin GPU has far more memory, and memory is where most upsets happen, so its true cross-section could be orders of magnitude higher. Across the range measured on the borrowed board (2.5e-10 to 4.2e-9 cm²) the default shell sees 0.3 to 5.7 upsets per GPU per year, and the constellation 100 million to 1.7 billion per year. For comparison, a Jetson Xavier NX was expected to see less than 0.01 single-event effects per orbit, or under about 55 per year [R70]; the borrowed-board figure here is well below that bound, which says it may be low, not that it is wrong.
- **Shielding does little for upsets.** The protons that cause them are energetic enough to cross any practical shield. Going from 10 to 30 mm of aluminum cuts the default-shell rate from 1.4 to 0.9, while it cuts the dose in the same shell by a factor of two.

The fault-tolerance design (checking results, restarting jobs) is therefore a requirement, not an option. Nvidia is reported to have included it [R66]; how well it works at this scale is unpublished.

### Solar arrays

Particles reaching the cells displace atoms in the silicon and reduce output. The model counts the particles that get through a 150 µm cover glass and converts them to an equivalent fluence of 1 MeV electrons. It treats every proton as a 10 MeV proton, so the result is a **lower bound**: slower protons do more damage per particle.

| Shell | Equivalent fluence over 5 years (e/cm²) | Share of 1e15 |
|---|---|---|
| 550-568 km | 8.8e13 | 0.09 |
| 565-585 km | 8.1e13 | 0.08 |
| 686-718 km | 1.8e14 | 0.18 |
| 707-744 km | 1.4e14 | 0.14 |
| 946-978 km | 5.3e14 | 0.53 |
| 967-1,002 km | 3.3e14 | 0.33 |

The comparison point is a silicon heterojunction cell that lost less than 30% of its efficiency at 1e15 electrons per cm² [R69]. So the exposure in every shell is below a level that cost such a cell under 30%, and in the lower shells it is a small fraction of it. This is **not a prediction of power loss**. No power-versus-fluence curve for SpaceX's cells is public, and the cell type, the rear shielding and solar-flare protons are all outside the model. It is consistent with, but does not confirm, the 2.75% per year (13.75% over five years) used in the power analysis, and it says the upper shells are where radiation could matter for the arrays.

## What would change the conclusion

| Change | Effect |
|---|---|
| Chip tolerance 15,000 instead of 2,000 rad(Si) | All shells pass; the worst has a margin of 1.5 |
| Model 1.8 times too high (the Google check) | Three shells still exceed 2,000 rad(Si) |
| Protons all at solar minimum (weight 0) | Doses 14 to 23% higher |
| Protons all at solar maximum (weight 1) | Doses 14 to 23% lower |
| Shield thicker, 20 mm | Default shell 781 rad(Si) in five years; shield 270 kg |
| Rack surface area smaller than 5 m² | Shield mass falls in proportion |
| Cross-section 10 times higher | Upsets rise 10 times; dose unchanged |

## What this leaves out

- **Solar flares.** Solar proton events can deliver large doses, especially to polar orbits. They are not in AP-8, so this omission pushes the dose **down**.
- **Polar and auroral electrons.** AE-8 has no electrons above about L = 12, so the high-latitude part of sun-synchronous orbits is missing from the electron dose. Protons dominate at 10 mm, so the effect is small there, but it matters for thinner shielding.
- **Secondary particles and detailed geometry.** Nuclear reactions in the shield are included only as the loss of primary protons. Their secondary particles, and the real chip packaging and structure around the rack, are not.
- **Newer trapped-radiation models.** AP-8 and AE-8 are old models. Newer ones (AP-9 and AE-9) exist and would be worth running; I could not install them here.
- **Non-ionizing damage in chips.** Displacement damage in the processors is not modeled.
- **Latch-up and heavy ions.** Only proton-induced upsets are counted. Single-event latch-up and heavy-ion effects can destroy a chip and are not included.

## What would settle it

1. The actual **dose tolerance and memory upset cross-section of Rubin**, from Nvidia or a public proton and cobalt-60 test.
2. AI1's **shield thickness, geometry and mass**, and whether it is inside the published mass.
3. The **orbital split** among the six shells. The dose difference between them is the largest single driver here.
4. A **run with AP-9/AE-9 and a Monte Carlo transport code** (SHIELDOSE-2 or Geant4) for the same shells.
5. **In-orbit data** from the Google prototype or from SpaceX itself.

## Limitations

This is a scale check validated against one published value, and it overestimates that value by 1.5 to 2.2 times. Several inputs are placeholders (shield thickness, shield area, cover-glass thickness, upset threshold, the fraction of upsets not corrected, recovery time). The Rubin chip tolerance and cross-section are borrowed from other chips. The orbit-averaged fluxes come from a one-day sample of each orbit at one epoch, and the model ignores flares, polar electrons and secondaries. Dose-depth results carry a few percent of numerical noise.

## How to reproduce

```bash
python -m starmind.radiation                              # print the report
python -m starmind.radiation --plot                       # also save figures to figures/
python -m starmind.radiation --set radiation_shield_mm_al=20 --set chip_tid_tolerance_rad=15000
python -m starmind.summary                                # the headline numbers
pip install spacepy
python scripts/make_trapped_flux_table.py                 # regenerate the environment table (15 to 30 minutes)
```

![Dose behind an aluminum shield, by shell](../figures/radiation_dose_vs_shielding.png)

![Upsets per GPU per year by shell](../figures/radiation_upsets.png)

## Sources

[R60] [R61] [R62] [R63] [R64] [R65] [R66] [R67] [R68] [R69] [R70]. Full citations and links are in [`assumptions.md`](assumptions.md).
