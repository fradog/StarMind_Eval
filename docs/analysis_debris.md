# Debris and collision-risk analysis

> **Status: preliminary, order-of-magnitude.** This is a first-pass model, not a tracking tool. Several inputs are rough or unverified (listed below), and the results scale directly with them. The aim is to show *what has to be true* for the constellation to be safe for other users of orbit, not to predict what will happen.

## What the FCC authorized

On 25 November 2026 the FCC authorized up to **1,000,000 satellites** in six shells, each spanning 50 km, with the full count due by 2040 and a 15-year license term [R26]. The shell table, as reported from the order header [R27]:

| Shell | Altitude | Inclination | Debris plan accepted by FCC? |
|---|---|---|---|
| 1 | 550-568 km | 26-32° | Yes |
| 2 | 565-585 km | 97.7° (sun-synchronous) | Yes |
| 3 | 686-718 km | 30° | Deferred |
| 4 | 707-744 km | 97.2° (sun-synchronous) | Deferred |
| 5 | 946-978 km | 30° | Deferred |
| 6 | 967-1,002 km | 99.4° (sun-synchronous) | Deferred |

The FCC accepted SpaceX's debris plan only below 600 km and deferred the rest, according to secondary reports [R26]. This analysis uses an equal split of 166,667 satellites per shell (the real split is not published) and the AI1 geometry from the power analysis: a 840 m² array and 160 m² radiator, a mass of 2,333 kg (175 kW ÷ 75 kW per ton) and a tumbling cross-section of about **500 m²**. Its area-to-mass ratio, 0.21 m²/kg when tumbling, is nearly three times Starlink Gen 2's 0.075 [R23], so it decays about three times faster in the same orbit and presents a far larger target.

## The questions

1. If a satellite fails and cannot deorbit itself, how long does it stay up, and does that meet the **five-year rule**?
2. With a realistic failure rate, how many **dead satellites** accumulate over the license term?
3. How often are satellites hit by **background debris**, and how often would dead satellites hit working ones or each other? What does **one collision** create?

## How the model works

- **Decay.** Drag shrinks a circular orbit at a rate set by air density and the satellite's area-to-mass ratio. Air density comes from the NRLMSIS atmosphere model [R29], averaged over latitude, season and time of day, for low, moderate and high solar activity. The model is checked against SpaceX's own Starlink figure below.
- **Collisions.** The *gas model*: encounter rate equals density × cross-section × relative speed (10 km/s).
- **Background debris.** ESA's population counts spread over the volume of LEO [R25]: 5.4×10⁻⁸ per km³ for objects over 10 cm (tracked, so avoidable) and 1.2×10⁻⁶ per km³ over 1 cm (mostly untracked).
- **Failure and avoidance rates.** From SpaceX's July 2026 Starlink report to the FCC [R23].
- **Fragments.** The NASA Standard Breakup Model [R28].

## Results

### Model check

SpaceX's report gives a decay time of **0.81 years** for a Starlink Gen 2 satellite with area-to-mass 0.075 from 462 km [R23]. This model gives **0.84 years** in low solar activity (0.16 moderate, 0.07 high). Solar activity is declining in 2026, so the low-activity case is the fair comparison. That agreement is encouraging, but it is a single data point.

### 1. How long does a failed satellite stay up?

![Decay time versus altitude](../figures/debris_decay_time.png)

*Line: moderate solar activity. Band: high activity (shortest) to low activity (longest). Purple bands: the six shells.*

Years to decay from the middle of each shell (low / moderate / high solar activity):

| Shell | Dead satellite tumbles | Dead satellite stays edge-on | Five-year rule |
|---|---|---|---|
| 550-568 km | 2.0 / 0.3 / 0.1 | 33 / 4.4 / 1.7 | Tumbling: meets. Edge-on: meets only at moderate or high activity |
| 565-585 km | 2.7 / 0.3 / 0.1 | 44 / 5.6 / 2.1 | Tumbling: meets. **Edge-on: fails** |
| 686-718 km | 17 / 2.0 / 0.6 | 286 / 33 / 10 | Tumbling: meets only at moderate or high. **Edge-on: fails** |
| 707-744 km | 22 / 2.7 / 0.8 | 374 / 45 / 14 | Tumbling: meets only at moderate or high. **Edge-on: fails** |
| 946-978 km | 146 / 32 / 9.7 | 2,428 / 526 / 162 | **Fails in every case** |
| 967-1,002 km | 166 / 38 / 12 | 2,767 / 629 / 197 | **Fails in every case** |

The highest starting altitude from which a **tumbling** satellite decays within five years is 613 km at low solar activity, 776 km at moderate and 892 km at high. That is consistent with the FCC accepting the plan below 600 km. For a satellite that **stays edge-on** the limits are 463, 567 and 641 km.

Three findings:

- **The lowest shells meet the five-year rule only if a dead satellite tumbles.** In a dawn-dusk orbit, a dead satellite that kept its arrays pointed at the Sun would present them edge-on to its direction of travel and stay up decades. Which behavior a failed AI1 shows is unknown.
- **The upper shells cannot rely on passive decay.** At 946 to 1,002 km a failed satellite stays up for decades to centuries even if it tumbles. Everything there depends on deorbiting actively, which a failed satellite by definition cannot do.
- **ESA's disposal test is out of reach at this size.** ESA's standard caps the chance of hitting an object over 1 cm during disposal at 1 in 1,000 [R25]. A tumbling failed satellite in the 565-585 km shell has about a **6%** chance of such a hit before it decays (more than 99% in the top shells); at the assumed density it reaches the 1-in-1,000 limit in under two days. The cause is cross-section. ESA's standard binds only ESA projects, and the density used is a LEO average (ESA shows it varies about tenfold with altitude), but even a tenth of the density leaves the satellite 6 times over the limit.

### 2. Dead satellites after 15 years

SpaceX's report lists 4 disposal failures (satellites that lost the ability to maneuver) for a six-month period that ends on 31 May, although two of the four are dated in early June, on a fleet of roughly 10,000 [R23][R24]. That is about **8×10⁻⁴ per satellite per year**, a rough figure good to a factor of two. SpaceX also deorbits healthy satellites early based on reliability forecasts [R23], which keeps that number down. Starmind's own failure rate is unknown, and its higher orbits and GPU payload may raise it.

At that rate, 166,667 satellites per shell fail at about 133 per shell per year. After 15 years (assuming the full constellation flies the whole period, an upper bound because deployment runs to 2040):

| Shell | Decay time, tumbling (moderate) | Dead satellites | Mass |
|---|---|---|---|
| 550-568 km | 0.3 years | 35 | 82 tonnes |
| 565-585 km | 0.3 years | 45 | 105 tonnes |
| 686-718 km | 2.0 years | 266 | 620 tonnes |
| 707-744 km | 2.7 years | 359 | 838 tonnes |
| 946-978 km | 32 years | 2,000 | 4,666 tonnes |
| 967-1,002 km | 38 years | 2,000 | 4,666 tonnes |
| **Total** | | **4,705** | **10,978 tonnes** |

For scale, **everything now in low Earth orbit weighs about 8,750 tonnes** and numbers about 25,000 catalogued objects [R25]. If dead satellites stay edge-on, the totals are 9,338 satellites and 21,785 tonnes.

![Dead-satellite mass after 15 years](../figures/debris_dead_mass.png)

The failure rate is the biggest lever:

| Failure rate (per satellite-year) | Dead mass after 15 years | Collisions between dead satellites (per year, all shells) |
|---|---|---|
| 1×10⁻⁴ | 1,372 t | 1.2 |
| 2×10⁻⁴ | 2,744 t | 4.8 |
| 4×10⁻⁴ | 5,489 t | 19 |
| **8×10⁻⁴ (Starlink-derived)** | **10,978 t** | **77** |
| 1.6×10⁻³ | 21,955 t | 306 |

Dead mass doubles when the failure rate doubles, but collisions between dead satellites quadruple, because there are twice as many targets and twice as many shooters.

### 3. Collisions

**Hits from background debris.** At the assumed density, a working satellite is hit by an object of 1 to 10 cm about **once every 5.5 years** (0.18 hits per year), and untracked objects cannot be dodged. With the placeholder that 16% of such hits are disabling, that is a loss rate near **2.9% per satellite per year**, or about 29,000 satellites a year across the constellation, against a replacement need of about 200,000 a year for a 5-year life. This is the least certain number here: it moves 1:1 with the debris density (0.003 to 0.087 per year across a 0.1× to 3× range) and with the lethal-fraction placeholder. What is robust is the scaling: exposure is proportional to cross-section.

**Tracked debris (over 10 cm)** can be dodged. At SpaceX's demonstrated Starlink avoidance performance, about **0.9 catastrophic collisions a year** with tracked debris would get through across the constellation. The result depends strongly on the avoidance success rate:

| Avoidance success | Catastrophic collisions with tracked debris per year (constellation) |
|---|---|
| 99% | 86 |
| 99.9% | 8.6 |
| **99.99% (Starlink proxy)** | **0.9** |
| 99.999% | 0.09 |

The 99.99% figure comes from 22 events in six months where targeted risk reduction was not achieved, against 207,152 maneuvers [R23]. Starlink performs 36 to 46 maneuvers per satellite per year at a threshold of 3×10⁻⁷ [R23]. Whether that performance holds with 166,667 satellites per shell is untested: each Starmind shell would be about **100 times denser** than the average density of everything now tracked in LEO.

**Dead satellites.** At the Starlink-derived failure rate, dead satellites hit working ones about **1.5 times a year** and each other about **77 times a year**, almost all in the two top shells (37 each):

| Shell | Dead hits working (per year) | Dead hits dead (per year) |
|---|---|---|
| 550-568 km | 0.01 | 0.01 |
| 565-585 km | 0.02 | 0.02 |
| 686-718 km | 0.09 | 0.71 |
| 707-744 km | 0.12 | 1.29 |
| 946-978 km | 0.62 | 37 |
| 967-1,002 km | 0.62 | 37 |

**One collision.** At 10 km/s, an object of about **1.9 kg (an aluminum sphere roughly 11 cm across)** is enough to destroy a 2,333 kg satellite. Two satellites colliding would produce about **2,900 fragments larger than 10 cm** and about 148,000 larger than 1 cm [R28]. At 77 collisions a year, that is about 220,000 new objects over 10 cm every year, more than three times the roughly 68,000 ESA estimates exist today [R25]. Fragments at 950 to 1,000 km would stay up for decades.

These dead-satellite collision rates are sensitive to assumptions: at a relative speed of 5 km/s the total is 38 a year, with shells 100 km thick it is 38, with shells 20 km thick it is 191, and if dead satellites stay edge-on it is about 10 a year (smaller targets, but they last far longer).

### What would have to be true

For dead-satellite collisions in the top shell to stay below a target, the failure rate would have to be:

| Target (collisions between dead satellites per year, in that shell) | Failure rate needed | Compared with the Starlink-derived 8×10⁻⁴ |
|---|---|---|
| 1 | 1.3×10⁻⁴ | 6 times better |
| 0.1 | 4.2×10⁻⁵ | 19 times better |
| 0.01 | 1.3×10⁻⁵ | 61 times better |

In other words, with a million larger satellites in shells that cannot clear themselves, either failures have to be rarer than any large constellation has demonstrated, or failed satellites have to be removed (active debris removal, redundant deorbit systems), or the upper shells are not built.

| Open question | Effect | Where it lives |
|---|---|---|
| What is Starmind's real failure rate, and how well can failed satellites deorbit? | Largest lever by far | `failure_rate_per_year` |
| How does a failed satellite tumble or point? | Sets whether even the low shells pass the five-year rule | `min_drag_area_m2` |
| What are the real shell altitudes, thickness and satellite split? | Collision risk scales with density | `shell_thickness_km`, `constellation_size` |
| Will the upper shells be approved and built? | They carry most of the risk | (shell table in `debris.py`) |
| Does avoidance success hold at 100 times Starlink's shell density? | Each factor of 10 changes tracked-debris collisions tenfold | `avoidance_success` |
| What is the local debris density at each shell? | Scales hit rates 1:1 | `background_density_*` |
| Can the satellite be made smaller or lighter per kW? | Exposure and decay both scale with area | array/radiator inputs |

## Limitations (read before quoting any number)

- **Gas model.** It assumes objects are spread uniformly and move randomly. Real shells have structure (every satellite in a shell shares an inclination, so many pairs meet at lower speeds than 10 km/s, while crossing shells meet at higher), and the model cannot capture that.
- **Background density is a LEO average.** ESA shows the real density varies by roughly a factor of ten with altitude, peaking near 800 km [R25]. I could not extract the profile from the report's figures, so loss rates are good to about an order of magnitude.
- **Dead satellites stay in their shell.** In reality they spiral down through lower shells, endangering the satellites there. Not modeled.
- **Constant solar activity.** Real lifetimes follow the 11-year cycle. Low activity gives the longest lifetime and matches SpaceX's Starlink figure today.
- **No cascade simulation.** Only the fragments from one collision are counted, not how they in turn collide. ESA's long-term models do that and already project growth [R25].
- **Full constellation for 15 years.** An upper bound, since deployment runs to 2040.
- **Equal split across shells** and identical satellites everywhere.
- **Avoidance proxy.** Starlink's record covers roughly 10,000 satellites in much less dense shells.
- **Placeholders.** The lethal fraction for small hits (0.16), the edge-on cross-section (30 m²), the failure rate's scaling to Starmind, the drag coefficient and the satellite mass are the author's assumptions.
- **Secondary sources.** The shell table and 50 km thickness come from press reports of the FCC order, which I could not open directly [R26][R27].

## How to reproduce

```bash
python -m starmind.debris                      # print the report
python -m starmind.debris --plot               # also regenerate the figures
python -m starmind.debris --set failure_rate_per_year=0.0001
python -m starmind.debris --set shell_thickness_km=20 --set relative_velocity_km_s=5
```

The air-density table is saved in `src/starmind/data/`. To regenerate it, `pip install pymsis` and run `python scripts/make_density_table.py`. The numbers here are checked by tests in `tests/test_debris.py`.

## References

See [`assumptions.md`](assumptions.md): [R16] and [R17] (satellite mass); [R23] SpaceX Starlink FCC report; [R24] fleet size; [R25] ESA Space Environment Report; [R26] and [R27] the FCC order as reported; [R28] NASA Standard Breakup Model; [R29] NRLMSIS atmosphere model.
