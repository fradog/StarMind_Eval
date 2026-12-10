# Junction-temperature analysis: can the AI1 radiator cool the GPUs?

> **Status: preliminary.** This is a first-pass model with a single-node radiator and several unverified inputs (listed below). It shows *what would have to be true* for the published design to work. It does **not** show that SpaceX's design fails.

> **Design revision.** SpaceX revised the AI1 design between June and October 2026. This analysis uses the **current** published figures: **250 kW peak / 175 kW average** compute, a **160 m²** radiator, a 210 kW array [R15][R16]. The earlier June 2026 design (150 kW peak / 120 kW average, 110 m² radiator [R1][R2]) is shown in one comparison table. The results have the same character in both: the average load fits, the sustained peak does not.

## The question

At peak load, can the published radiators keep the GPUs below their temperature limit, and if not, what would have to change?

## How the model answers it

The physics sets the **radiator temperature**. It depends on heat load, radiator area, emissivity, orientation and the orbit environment. It does *not* depend on the chip limit or the cooling-loop temperature drop. Those two then decide whether the chips survive:

```
junction temperature = radiator temperature + drop (cold plate, coolant loop)
margin               = junction limit - junction temperature
```

All results are the **worst case over beta angles of 0°, 30°, 60°, 85° and 90°**, with the radiator held edge-on to the Sun (as SpaceX describes [R3]) unless stated otherwise. Inputs are the defaults in [`assumptions.md`](assumptions.md): emissivity 0.90, junction limit 95 °C, drop 30 K, 575 km.

## Results

| Scenario | Radiator temp | Junction temp | Margin vs 95 °C | Largest tolerable drop | Radiator area that would just work |
|---|---|---|---|---|---|
| **Average 175 kW**, sun-tracking | 58.1 °C | 88.1 °C | **+6.9 K** | 36.9 K | 146 m² |
| **Peak 250 kW sustained**, sun-tracking | 86.0 °C | 116.0 °C | **-21.0 K** | 9.0 K | 209 m² |
| Peak 250 kW sustained, fixed (not tracking) | 94.4 °C | 124.4 °C | -29.4 K | 0.6 K | 242 m² |
| Peak, fixed, end-of-life coating (α = 0.30) | 103.7 °C | 133.7 °C | -38.7 K | -8.7 K | 301 m² |

For comparison, the superseded June 2026 design (150 kW peak, 110 m²) gave a peak-case radiator of 74.8 °C, a margin of -9.8 K and a required area of 125 m² (at the same 575 km).

### Main findings

1. **The 175 kW average load fits** within the limit, with about 7 K to spare, and would also work with an emissivity as low as 0.82.
2. **A sustained 250 kW peak does not fit.** The GPUs would run about 21 K over a 95 °C limit.
3. **The radiator can tolerate the peak for only a few minutes.** Starting from average load, the GPUs reach the limit after about **3 minutes** at 250 kW. This uses the placeholder thermal mass of 1.4 MJ/K (radiator, coolant and servers); the time scales in proportion, so four times the thermal mass gives about 11 minutes. SpaceX has not said how long peaks last [R17].

For a *sustained* peak to work, **any one** of these would be enough, taken on its own:

| Change | Needed | Model assumes |
|---|---|---|
| Smaller junction-to-radiator drop | 9.0 K or less | 30 K |
| Chips rated for a hotter junction | 116.0 °C or more | 95 °C |
| Larger radiator | 209 m² or more (+31%) | 160 m² |
| Lower sustained heat load | 192 kW or less (-23%) | 250 kW |
| Better emissivity | **Not possible**: even a perfect 1.00 tolerates only 17.7 K | 0.90 |

**The radiator surface cannot fix the sustained peak on its own.** The realistic reading is that the peak is brief, or that the cooling loop and chips are designed to run far hotter than the placeholder assumptions here.

![Largest tolerable drop versus emissivity](../figures/max_tolerable_drop.png)

*Where a line is above the dashed 30 K line, the design works. The average-load line crosses it near emissivity 0.82; the peak-load line never does.*

![Radiator temperature versus area](../figures/radiator_temp_vs_area.png)

*Radiator temperature falls steeply with area. At the published 160 m², the average load sits near 58 °C and the sustained peak near 86 °C.*

### How sensitive is this to the unverified 95 °C limit?

Margin for the sustained peak under different assumed junction limits:

| Assumed limit | 85 °C | 90 °C | 95 °C | 100 °C | 105 °C |
|---|---|---|---|---|---|
| Margin | -31.0 K | -26.0 K | -21.0 K | -16.0 K | -11.0 K |

The sustained-peak conclusion does not flip for any plausible limit; it would take about **116 °C**. I found no official figure for the Rubin GPUs (reference [R13] is only a proxy), so the junction limit still matters most for the *average* case, where it has a 7 K margin.

### A cross-check against published numbers

SpaceX's 250 kW through 160 m² is about **1,560 W/m²** of radiator [R18]. For a double-sided radiator with emissivity 0.9 that corresponds to a surface temperature near **79 °C** (my arithmetic, matching [R18]). An analyst working backward from the published radiator infers a radiator surface of about 65 to 75 °C and chip junctions of 80 to 90 °C [R22]. SpaceX has not disclosed its operating temperature.

So the published design appears to *intend* a hot radiator, somewhere around 65 to 80 °C at design load. That implies a cooling loop running much hotter than the 45 °C coolant inlet NVIDIA validates for its racks [R12]. The two are not directly comparable, because an inlet temperature is the coldest point in the loop while the radiator figure is closer to an average. But the gap is a question worth asking.

## What would change the conclusion

| Open question | Direction | Where it lives |
|---|---|---|
| What junction limit do the space-grade Rubin parts allow? | Higher limit helps | `t_junction_limit_c` |
| What is the real cold-plate and loop temperature drop? | Under about 9 K needed for sustained peak | `dt_junction_to_rad_k` |
| How long do peaks last, and how much thermal mass buffers them? | Short peaks and more mass help a lot | `peak_duration_min`, mass inputs |
| Does "peak" mean 250 kW of *heat*, or is some of it electrical overhead elsewhere? | Less heat helps | `power_w` |
| Is the 160 m² one face, or both faces combined? | If combined, each face is 80 m² and the radiator would run far hotter | `rad_area_m2` |
| Does the radiator stay edge-on to the Sun, with no pointing error? | A fixed radiator runs about 8 K hotter than a tracking one | `track_sun_yaw` |
| Does the coating darken over the satellite's life? | Matters mainly if sunlight reaches the surface | `solar_absorptivity` |

## Limitations (read before quoting any number)

- **Single-node radiator.** The model treats the radiator as one uniform temperature. A real pumped loop is hotter at the inlet and cooler at the outlet, and fins are never perfectly efficient. Both effects mean a real radiator needs *more* area than this model says, so these results lean optimistic.
- **Heat load equals electrical payload power.** Other heat sources are not included.
- **Perfect sun-tracking.** The tracking case assumes zero direct sunlight on the radiator.
- **Simple environment.** Earth albedo and infrared use fixed average values and a simple geometry.
- **Secondary sources.** The 160 m² radiator, 250 kW and 175 kW figures come from secondary summaries of SpaceX's page [R15][R16]; I could not open the current live page. See the note in [`assumptions.md`](assumptions.md).
- **Placeholder thermal mass.** The 3-minute peak limit depends directly on it.
- **Unverified inputs.** The 95 °C junction limit, the 30 K drop and the masses are the author's assumptions.

## How to reproduce

```bash
python -m starmind.sensitivity                 # print the tables above
python -m starmind.sensitivity --plot          # also regenerate the figures
python -m starmind.sensitivity --config config/june_2026_design.json   # the superseded design
```

The numbers in this document are checked by tests in `tests/test_sensitivity.py`. If you change the physics or the defaults on purpose, those tests fail until this document and the expected values are updated.

## References

See the reference list in [`assumptions.md`](assumptions.md): [R1] and [R2] (June 2026 design); [R3] Aviation Week; [R12] NVIDIA; [R13] Igor's Lab; [R15] and [R16] (current design); [R17] Converge Digest; [R18] and [R22] (analyses).
