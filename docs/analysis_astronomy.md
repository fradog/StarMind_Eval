# Astronomy impact: brightness and sky counts

> **Status: preliminary.** This is a scaling-and-geometry estimate, not an optical simulation. The brightness of AI1 is *scaled from measured Starlink satellites*, because no measurements of AI1 exist, so the absolute magnitudes could be off by a few magnitudes either way. The counts and the thresholds are the more robust results.

## The questions

1. How bright would one AI1 satellite look compared with the limits astronomers use? Satellites brighter than **magnitude 6** are visible to the unaided eye, and brighter than **magnitude 7** affect professional research [R32][R35]. (Smaller numbers are brighter.)
2. How many sunlit satellites would be above an observatory's horizon, and how many would exceed those limits?
3. How likely is a wide-field exposure to catch a streak?

## How the model works

**Brightness is scaled from real measurements.** Astronomers have measured how bright Starlink satellites of known surface area look. Dividing by the area gives a brightness per square metre of surface, and multiplying by AI1's surface area (the 840 m² array plus the 160 m² radiator, counted one face each, the same convention the Starlink areas use) estimates AI1:

| Calibration | Basis | Brightness of 1 m² at 1,000 km |
|---|---|---|
| Starlink Mini-like (the default) | Mean magnitude 7.22 at 1,000 km, area 116 m², with brightness mitigation [R31][R32] | 12.38 |
| Starlink V1-like | 5.89 at 1,000 km, area 26.3 m², no mitigation [R31][R32] | 9.44 |
| BlueWalker 3-like | About 143 times brighter per area than the Mini [R30] | 7.64 |

**Sky counts use a Monte Carlo model.** For each of the six FCC shells [R27] the model draws random satellite positions from realistic orbit planes (each shell's inclination; planes spread around the sky for the inclined shells and fixed at dawn-dusk for the sun-synchronous ones), and tests each one for being above the observer's horizon (20° elevation by default, Rubin Observatory's limit) and out of Earth's shadow. Brightness follows the inverse-square law with a 0.8 magnitude spread, the measured Starlink Mini scatter [R31]. Satellites are split equally across the six shells.

## Results

### 1. How bright is one AI1?

Directly overhead at 575 km:

| If AI1 reflects like... | Magnitude overhead | Times brighter than the professional limit (7) | Darkening needed to reach 7 | To reach 6 |
|---|---|---|---|---|
| **Starlink Mini** (best realistic case) | **3.7** | 21 | **21x** | 8x |
| Starlink V1 (no mitigation) | 0.7 | 319 | 319x | 127x |
| BlueWalker 3 (very bright large array) | -1.1 | 1,672 | 1,672x | 665x |

![How bright one AI1 would look](../figures/astronomy_brightness.png)

*Magnitude overhead, brighter is up. Stem length shows how far past the magnitude-7 professional limit each case sits. Grey: measured Starlink satellites for comparison.*

Three findings:

- **Even in the best realistic case, AI1 is a naked-eye object.** With the same brightness per square metre as Starlink Mini, which already uses brightness mitigation, one AI1 overhead would be magnitude **3.7**: about as bright as a medium star. It would be 21 times brighter than the professional limit. The measured Starlink Mini is 6.4 [R31].
- **The cause is size.** AI1's 1,000 m² is about 8.6 times the Mini's 116 m², which is 2.3 magnitudes by itself. Brightness grows with area, and the area cannot be shrunk by 21 times without removing the arrays.
- **The studies that bracket this assumed fainter satellites.** The ESO-led constellation study simulated magnitudes 7, 6 and 5 at 550 km [R34]. The Mini-like AI1 would be **3.6** at 550 km, brighter than even their brightest case. The Rubin team's own simulation found panel glints at magnitude 2 to 4 and diffuse reflection near 6 for a larger 400 kW design [R33]. The Mini-like value here (3.7) falls inside their glint range.

**Can the Mini's mitigation be copied?** Starlink Mini keeps its brightness down by holding the arrays edge-on to Earth's limb so that observers rarely see the sunlit face [R30]. That costs power. An AI1 depends on its arrays facing the Sun almost continuously in a dawn-dusk orbit. This is my inference, not something SpaceX has said, but it suggests the Mini's approach may be less available to AI1 than the Mini-like row implies.

Changing altitude helps only a little: at a fixed brightness per area, a satellite overhead at 975 km is about 1.1 magnitudes fainter than one at 575 km, far short of the 3.3 magnitudes (21 times) needed to reach the professional limit.

### 2. How many satellites would be overhead?

At Rubin Observatory's latitude (30° S), counting sunlit satellites above 20° elevation at one instant, using the Mini-like brightness:

| Sun below horizon | Sunlit | Naked-eye (brighter than 6) | Brighter than 7 |
|---|---|---|---|
| 6° (end of civil twilight) | 30,758 | 19,305 | 28,393 |
| 12° (nautical) | 9,733 | 7,332 | 9,322 |
| **18° (end of astronomical twilight)** | **8,268** | **6,428** | **7,973** |
| 24° | 5,552 | 4,202 | 5,310 |
| 30° | 2,783 | 1,888 | 2,613 |
| 40° | 303 | 93 | 252 |

Counting the whole sky above the horizon (0° elevation) at 18°, there would be about **60,600 sunlit satellites, 11,600 brighter than magnitude 6 and 31,100 brighter than 7**. At 6° the figures are 97,100, 34,800 and 69,200. That is consistent with press reports of tens of thousands of naked-eye satellites, though a bright twilight sky hides the fainter ones.

![Satellites overhead versus how dark the sky is](../figures/astronomy_sky_counts.png)

*Solid lines: all sun-synchronous planes at dawn-dusk. Dashed: planes spread over every local time. Lines end where the count reaches zero.*

What drives these numbers:

- **The sky empties late at night**, because the shells fall into Earth's shadow. By 40° of solar depression only a few hundred remain at Rubin.
- **Sun-synchronous dawn-dusk satellites are always sunlit but sit on the terminator.** They fill the sky at the start and end of the night. At 6° the top sun-synchronous shell alone contributes about 10,500 satellites. By 18° they have all left Rubin's sky above 20° elevation, because they are more than the visibility radius away.
- **Latitude matters.** At 18° the count is 8,268 in Chile but about **16,900 in Hawaii, 15,900 in Arizona and 13,200 in central Europe**. The inclined shells (about 30°) cannot reach far south, so roughly half of Rubin's view is empty of them, and high-latitude sites see the sun-synchronous planes at twilight.
- **The plane layout is a big unknown.** If the sun-synchronous planes were spread over every local time instead of dawn-dusk, the 6° count falls from 30,758 to 14,487 and the 18° count rises from 8,268 to 12,503.
- **The two approved shells below 600 km are a small fraction.** At 6° they put 5,500 of the 30,758 sunlit satellites in Rubin's sky; at 18° about 1,700 of 8,268. The deferred shells carry most of the optical effect.
- **Counts scale linearly with constellation size.** Half the satellites, half the counts.

### 3. Streaks per exposure

For a Rubin-like camera (3.5° field of view, 15 s exposure), expected streaks and the chance of at least one:

| Sun below horizon | Satellites crossing the field | P(at least 1) | Brighter than 7 |
|---|---|---|---|
| 12° | 18.7 | 100% | 18.1 |
| **18°** | **16.4** | **100%** | **16.0** |
| 30° | 4.6 | 99% | 4.3 |
| 40° | 0.4 | 32% | 0.3 |
| 50° | 0.0 | 0% | 0.0 |

Through twilight and the first hours of the night nearly every exposure would catch several streaks; by 40° the odds drop to about one in three, and in the dead of night there are none. The Rubin team's simulation reports that up to 80% of pointings would contain a streak on some nights [R33]. That is a survey-wide figure that includes the quiet late-night hours, so it is compatible with this table, but I have not reproduced their method.

How much darker would satellites have to be to cut the streaks? Streaks brighter than magnitude 7 at 18°:

| AI1 brightness (overhead) | Brighter-than-7 streaks per exposure |
|---|---|
| Starlink Mini-like, 3.7 | 16.0 |
| Dimmed so overhead is 7.0 | 1.6 |
| Dimmed so overhead is 8.0 | 0.2 |

Even a satellite that averages magnitude 7 overhead would leave more than one brighter-than-7 streak per exposure on average, because of the brightness scatter and the closer, brighter low-shell satellites. Getting to a fraction of a streak per exposure needs about a magnitude beyond the professional limit.

### What would have to be true

To reach the professional limit, AI1 would need to be **21 times darker per square metre than Starlink Mini** (about 15.7 per square metre at 1,000 km, against Mini's 12.4), which is itself already about 15 times darker than the unmitigated Starlink V1 per area. With the same brightness per area as the Mini, the area would have to shrink to about 47 m², which is not possible for an 840 m² array. The darkening must therefore come from reflectivity and viewing geometry:

| Open question | Effect | Where it lives |
|---|---|---|
| How reflective are the arrays and radiators, and can they be hidden from ground observers? | Sets the whole brightness scale; 21 times darker is needed for magnitude 7 | `per_area_magnitude` |
| Can AI1 keep its arrays pointed at the Sun and still hide them? | The Mini's approach costs power | (array pointing, not modeled) |
| Where are the orbit planes? | Changes twilight counts by about a factor of two | `sso_ltan_spread_hours`, `ltan_hours` |
| Which shells are built? | The deferred shells carry most of the effect | (shell table in `debris.py`) |
| How many satellites actually fly? | Counts scale linearly | `constellation_size` |
| Do real arrays produce mirror-like glints? | The Rubin team finds glints at magnitude 2 to 4 [R33]; not modeled here | |

## Limitations (read before quoting any number)

- **Scaled, not simulated.** The brightness of AI1 comes from other satellites' measurements, not from its optics. Glints from flat panels are not modeled and could make individual passes far brighter than the averages here.
- **Average brightness only.** The Starlink calibrations are means over typical sightings (mostly twilight); real brightness depends strongly on the Sun-satellite-observer angle, which I fold into a 0.8 magnitude spread.
- **Equinox, evening geometry.** No seasonal variation (solstice changes which shells are in shadow), no Earth rotation or Moon, and no sky-brightness limit: a twilight sky hides faint satellites, and atmospheric extinction dims those near the horizon.
- **Assumed layout.** The real orbit planes are unknown. Planes are spread uniformly for the inclined shells and fixed at dawn-dusk for the sun-synchronous ones, and satellites are split equally across six shells with the full 1,000,000 flying.
- **Streak estimate.** It assumes the sky density is uniform over the part of the sky above 20° elevation, which overstates the count near the zenith for some shells.
- **Optical only.** Radio-astronomy effects and light from other sources are not covered.
- **Secondary sources.** The shell table comes from press reports of the FCC order [R27], and the studies [R33][R34] are preprints I have summarized from their abstracts and the press coverage, not reproduced.

## How to reproduce

```bash
python -m starmind.astronomy                   # print the report
python -m starmind.astronomy --plot            # also regenerate the figures
python -m starmind.astronomy --set per_area_magnitude=15.7        # dimmed to magnitude 7 overhead
python -m starmind.astronomy --set sso_ltan_spread_hours=12       # planes spread over all local times
python -m starmind.astronomy --set observer_latitude_deg=32       # an Arizona observatory
```

The numbers here are checked by tests in `tests/test_astronomy.py`, which include comparisons against known geometry (such as the fraction of a uniform shell above the horizon).

## References

See [`assumptions.md`](assumptions.md): [R1] SpaceX page; [R27] shell table; [R30] and [R31] and [R32] Starlink photometry; [R33] Rubin Observatory simulation; [R34] ESO-led simulation; [R35] professional magnitude limit.
