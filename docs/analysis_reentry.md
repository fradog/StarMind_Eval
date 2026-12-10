# Re-entry: aluminum oxide, temperature and ozone

> **Status: preliminary, and the science is unsettled.** The chemistry is explained here from published sources, with each claim marked as observed, measured in a laboratory, modeled or assumed. The only calculation is a deliberately simple scale check. Several of the papers could be read only as abstracts or press summaries; where that matters it is said. Nothing here is a prediction of what AI1 would do to the ozone layer or the climate.

## The questions

1. **How much aluminum oxide?** How many tonnes of alumina does the constellation put into the upper atmosphere each year, and how sure is that number?
2. **Warming or cooling?** What does alumina do to the temperature of the middle atmosphere and the surface?
3. **Ozone.** How could alumina affect ozone chemistry, and in which direction?
4. **How big is it?** Compared with the natural aerosol in the same part of the atmosphere, how much particle surface would the re-entering satellites add?

## What is known and how well

| Claim | Status | Source |
|---|---|---|
| Re-entry metals are already in stratospheric sulfate particles: about 10% (±7%) of particles larger than about 120 nm | **Observed** (aircraft, 2023) | [R53] |
| Re-entry may ablate about 210 t of aluminum a year, versus about 20 t from meteoroids | **Estimated from observations** | [R53] |
| Alumina absorbs sunlight through crystal defects, far more than older models assumed | **Measured in a laboratory** (on 200 to 500 nm particles, not re-entry nanoparticles) | [R51] |
| Alumina surfaces convert chlorine from its inert to its active form, at about a tenth the rate of ice | **Measured in a laboratory** (one reaction, bare alumina, 213 K) | [R54] |
| A 250 kg satellite that is 30% aluminum makes about 30 kg of oxide nanoparticles, 1 to 100 nm | **Modeled** (atomic-scale simulation); methods not read | [R39] |
| Temperature and wind responses to 10,000 t a year | **Modeled** (climate model without chemistry); abstract only | [R50] |
| Radiative forcing of about -0.2 mW/m² for 13,900 re-entries a year | **Modeled** (master's thesis) | [R49] |
| Particle size, how long particles stay aloft, how much reaches the stratosphere | **Assumed** here | `assumptions.md` |

## How much aluminum oxide

When a satellite burns up at roughly 60 to 80 km, its aluminum vaporizes, reacts with oxygen and condenses into nanoparticles. The re-entry ozone study models this with atomic-scale simulations and finds about 30 kg of oxide from a 250 kg satellite that is 30% aluminum: **0.4 kg of oxide per kg of aluminum**. The same study's 360 t a year comes from about 912 t of aluminum, which is the same 0.4 [R39].

That is about a fifth of the most oxide the aluminum could make. Aluminum (atomic mass 27) combines with oxygen to form Al₂O₃ (mass 102), so full conversion would give 1.89 kg per kg. The summaries I could read do not say why the study's value is lower, so the table below treats 0.4 as the central estimate and full conversion as an upper bound.

| Quantity | Value |
|---|---|
| Satellites re-entering per year | 200,000 |
| Alumina per year at the study's yield (0.4) | **about 56,000 t** |
| Alumina per year if all aluminum became oxide | about 264,000 t |
| Re-entry ozone study's projection for planned constellations [R39] | 360 t |
| NOAA/CIRES model scenario [R50] | 10,000 t |

The AI1 figure is 156 times the first and 5.6 times the second. Both studies were written before the 1,000,000-satellite FCC authorization, so neither examined anything this large. The 30% aluminum fraction is also not published for AI1.

## Warming or cooling

### Where the particles go

Alumina nanoparticles form in the mesosphere (50 to 85 km) [R39]. They sink slowly, and models place them near the poles, roughly poleward of 40° at 15 to 30 km [R53][R50]. Residence time estimates range from 1 to 2 years [R49] to decades [R39].

### Two kinds of light

A particle interacts with:
- **Sunlight (shortwave).** It can scatter light back to space, which cools the surface below it. It can also absorb light, which warms the layer it sits in.
- **Earth's heat (thermal infrared, longwave).** It can absorb that heat, and it also emits heat of its own to space. Whether the layer ends up warmer or cooler depends on how its temperature compares with the surroundings.

Which effect wins depends on particle size, altitude, the surface below, the season and the sun angle. The studies so far do not agree on the sign, partly because they ask different questions:

| Study | Finding | Caveat |
|---|---|---|
| Jain thesis [R49] | Radiative forcing of about **-0.2 mW/m²** (slight cooling) for 13,900 re-entries a year; particles last 1 to 2 years | Master's thesis; alumina mass and particle size not stated in the summary I read |
| NOAA/CIRES model [R50] | Temperature anomalies up to **1.5 K** in the high-latitude stratosphere, attributed to "anomalous longwave cooling near the stratopause"; polar vortex winds change by up to 10% | Abstract only; no chemistry in the model; no ozone results. Press coverage described this as warming, which the abstract does not say |
| Kapoor et al. [R51] | Alumina absorbs sunlight (imaginary refractive index 1.4×10⁻⁴ to 1.2×10⁻³), orders of magnitude above earlier assumptions; a *warming* forcing of a few hundred mW/m² at geoengineering-scale loads, offsetting up to 10% of the cooling those injections were meant to give | Lab particles of 200 to 500 nm, not re-entry nanoparticles; no temperature or ozone modeling |
| Zhang et al. [R52] | A purely scattering alumina layer can give *positive* forcing over bright surfaces (snow, ice, bright clouds) at high sun | Preprint, not peer reviewed; offline and instantaneous; "trends, not predictions" |

**What this means.** For a layer of particles this small and this high, the sign at the surface is not settled, and the temperature change within the layer is a separate question. I found no estimate of the forcing at the scale of 56,000 t a year, and scaling the thesis result would need its alumina mass, which I could not read.

### Is a warmer stratosphere good for the surface?

Not by itself. The surface responds to the change in the net energy flow at the tropopause (the boundary between the troposphere and stratosphere), counted after the stratosphere has adjusted to the change. Stratospheric temperature is part of that adjustment, not a lever on the surface.

- **CO₂ cools the stratosphere, and that is part of how it warms the surface.** In the stratosphere CO₂ acts as a radiator: more of it makes the layer lose heat to space more efficiently and cool. A colder stratosphere sends less infrared to space, which strengthens the warming below [R59]. A warmer stratosphere would emit more, so heat that arrives *as* extra warming of the layer does something different from heat that is simply absent.
- **What the particles do to light decides the sign at the surface:**

| What the particles do | Effect on the stratosphere | Effect on the surface |
|---|---|---|
| Scatter sunlight back to space | Little change | Cooling over dark surfaces; over bright ones such as snow at high sun it can become a warming [R52] |
| Absorb sunlight | Warms | Depends on how much sunlight is blocked and on the surface below |
| Absorb and re-emit Earth's heat | Warms | Warming (more heat sent back down) |

  The first row is the basis of proposals to cool the planet by injecting reflective particles. The WMO assessment says such injection could deepen the Antarctic ozone hole and delay its recovery [R55].
- **The sizes are very different.** The IPCC's best estimate for the warming from added CO₂ (2019 relative to 1750) is **2.16 W/m²**, and 2.72 W/m² for all human causes [R58]. The thesis estimate for re-entry alumina is about -0.2 mW/m² [R49], roughly **11,000 times smaller**. The lab absorption result [R51] is a few hundred mW/m² at geoengineering scale, and it is a *warming*, about a tenth of the CO₂ figure. Neither is a plausible counterweight to CO₂, and any particle load large enough to matter brings the ozone question with it.
- **A change in stratospheric temperature has side effects of its own.** It alters ozone chemistry rates and the polar vortex [R50], and (from background knowledge, not checked here) the amount of water vapor entering the stratosphere.

## Ozone

### The cycles

The textbook chemistry in this section is standard and not cited line by line; the claims about alumina are cited.

Ozone is made by sunlight splitting O₂ and destroyed by sunlight and by catalytic cycles. A chlorine atom can destroy ozone repeatedly:

```
Cl + O3 -> ClO + O2
ClO + O -> Cl + O2          (net: O3 + O -> 2 O2, chlorine returned)
```

In the polar spring a faster cycle runs through a chlorine dimer (ClO + ClO + M → Cl₂O₂, then sunlight releases two chlorine atoms again). This is the ozone-hole chemistry.

### Why surfaces matter

Most stratospheric chlorine is held in the inert forms HCl and ClONO₂. Turning it into active chlorine needs a reaction on a surface, for example:

```
ClONO2 + HCl -> Cl2 + HNO3      (on a particle surface)
Cl2 + sunlight -> 2 Cl
```

Normally the surface is a polar stratospheric cloud, which forms only below about 195 K, or a sulfuric acid droplet. This is why the ozone hole is polar and seasonal, and why sulfate aerosol from volcanoes can deepen it.

### What alumina adds

- **Laboratory result [R54].** The ClONO₂ + HCl reaction does occur on alumina, with a reaction probability of about 0.007 to 0.01. That is **about a tenth of the value on ice**, so the authors expect a small effect in the polar winter. They also note alumina is a solid and works without extreme cold, so it could matter more at mid-latitudes, where there is no ice and sulfate droplets activate chlorine poorly. Only this one reaction was studied, on bare alumina at 213 K.
- **Re-entry study [R39].** The authors argue alumina nanoparticles act as catalysts for chlorine activation, and that because the particles are not used up, they keep acting for decades as they sink. The summaries I read give no calculated ozone loss.
- **The particles that exist are not bare.** The metals measured in the stratosphere are *inside* sulfuric acid droplets [R53]. If re-entry alumina is quickly coated by or absorbed into sulfate, the bare-alumina laboratory value may not apply, and the effect would come instead from changed sulfate chemistry. This is my inference from the observations, not a finding of any study, and the authors say the chemical effects are unknown [R53].

### Why the sign of the ozone effect is open

1. **Chemistry says loss.** More activating surface means more active chlorine, as above.
2. **Dynamics might say the opposite.** The NOAA/CIRES model has alumina weakening the polar vortex. Press coverage says this could mean a weaker springtime ozone hole, but the abstract I read reports no ozone result and says the model leaves out the interaction between metallic aerosol and chemistry [R50]. No study I found combines both effects.
3. **Chlorine is falling.** Under the Montreal Protocol, ozone is projected to return to 1980 values about 2066 in the Antarctic and about 2045 in the Arctic, with chlorine from controlled substances declining [R55]. Extra surfaces have less chlorine to act on later.
4. **Other chemistry.** From my background knowledge, not checked in this project: surfaces also convert reactive nitrogen into nitric acid, which in some regimes protects ozone. The net effect of a new surface is therefore not simply "more loss".

## A scale check: how much surface

Ozone chemistry on particles depends on **surface area**, not mass. The module `starmind.reentry` converts the alumina tonnage into surface area and compares it with the natural aerosol in the same region.

**Method.** All particles are spheres of one diameter, so surface per kg is 6 ÷ (density × diameter): 30 m² per gram at 50 nm. Particles accumulate in a layer 15 to 30 km up, poleward of 40°, and stay for the residence time (2 years by default). The natural aerosol surface is 0.75 µm²/cm³ in that same volume, derived from the quiet-period size distribution [R56] (5 to 10 particles per cm³, median radius 0.07 µm, spread 1.6 to 1.8, giving 0.5 to 1.2); the satellite retrieval is uncertain by at least a factor of 2 [R57].

| Quantity | Value |
|---|---|
| Surface added per year (56,000 t, 50 nm) | 1.7 × 10¹² m² |
| Volume of the layer poleward of 40° (36% of the globe) | 2.8 × 10¹⁸ m³ |
| Natural aerosol surface there | 2.1 × 10¹² m² |
| Re-entry surface after 2 years | 3.4 × 10¹² m² |
| **Ratio to natural** | **1.65 times** |
| Diameter at which the ratio is 1 | 82 nm |

![Added aerosol surface relative to natural, by particle size](../figures/reentry_surface_area.png)

*Ratio of re-entry particle surface to natural aerosol surface, by particle diameter, for AI1 and two published scenarios, with identical assumptions.*

### How the result changes

| Particle diameter | 1 year | 2 years | 10 years |
|---|---|---|---|
| 5 nm | 8.2 | 16.5 | 82 |
| 10 nm | 4.1 | 8.2 | 41 |
| 20 nm | 2.1 | 4.1 | 21 |
| **50 nm** | 0.82 | **1.65** | 8.2 |
| 100 nm | 0.41 | 0.82 | 4.1 |
| 200 nm | 0.21 | 0.41 | 2.1 |

| Scenario, same assumptions | Ratio to natural |
|---|---|
| AI1 at the assumed yield | 1.65 |
| AI1 if all aluminum became oxide | 7.8 |
| 10,000 t a year (NOAA/CIRES model) [R50] | 0.29 |
| 360 t a year (re-entry ozone study) [R39] | 0.01 |

### How to read it

- **The scale is what changes the picture.** The same simple method gives about 1% of the natural surface for the 360 t scenario and about 165% for AI1. That is why neither study's conclusion transfers directly to a million satellites.
- **It is an upper bound on surface.** It ignores clumping, sinking and coating by sulfate, all of which reduce the area. The metals actually found in the stratosphere are in particles above 120 nm [R53], which would lower the ratio, and the ratio is 0.8 at 100 nm.
- **It says nothing about chemistry.** A ratio above 1 does not mean ozone loss. The efficiency of alumina at activating chlorine is about a tenth that of ice [R54], the chlorine available is declining [R55], and the sign of the dynamical effect is unresolved.
- **It uses one uniform layer.** Real concentrations vary with latitude, season and altitude.

## What would settle it

1. **The size of the particles formed on re-entry.** It decides both the surface-area ratio (a factor of 20 across 5 to 100 nm) and the optical effect.
2. **Why the oxide yield is 0.4 and not 1.9.** If more aluminum ends up as nanoparticles, every number here rises, up to 4.7 times.
3. **Whether the particles stay bare or become part of sulfate droplets,** and what chlorine chemistry occurs on the mixed particle.
4. **A model that includes both the chemistry and the radiative and dynamical response** at this scale. The NOAA/CIRES model leaves out chemistry; the chemistry studies leave out the dynamics.
5. **The aluminum fraction and construction of AI1.** It is assumed to be 30% aluminum, as in the study.

## Limitations

Several sources were read only as abstracts, press releases or summaries: the re-entry ozone study [R39] (methods not read), the NOAA/CIRES work [R50] (abstract only), and the MIT thesis [R49] (abstract only). One source is an unreviewed preprint [R52]. The laboratory chemistry [R54] is from 1997 and covers one reaction on bare alumina. The scale check is arithmetic on stated assumptions, not a model of the atmosphere. Particle density (3,950 kg/m³), the fraction reaching the layer (100%) and the residence time (2 years) are the author's placeholders; see `assumptions.md`.

## Sources

[R39] [R49] [R50] [R51] [R52] [R53] [R54] [R55] [R56] [R57] [R58] [R59]. Full citations and links are in [`assumptions.md`](assumptions.md).
