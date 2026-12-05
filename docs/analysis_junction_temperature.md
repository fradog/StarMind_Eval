# Junction-temperature analysis: can 110 m² of radiator cool a 150 kW AI1?

> **Status: preliminary.** This is a first-pass model with a single-node radiator and several unverified inputs (listed below). It shows *what would have to be true* for the published design to work. It does **not** show that SpaceX's design fails.

## The question

SpaceX publishes about **110 m²** of deployable, double-sided radiators for the AI1 satellite, which has a **150 kW peak** compute payload (120 kW average) [R1][R2][R3]. At peak load, can those radiators keep the GPUs below their temperature limit, and if not, what would have to change?

## How the model answers it

The physics sets the **radiator temperature**. It depends on heat load, radiator area, emissivity, orientation and the orbit environment. It does *not* depend on the chip limit or the cooling-loop temperature drop. Those two then decide whether the chips survive:

```
junction temperature = radiator temperature + drop (cold plate, coolant loop)
margin               = junction limit - junction temperature
```

All results below are the **worst case over beta angles of 0°, 30°, 60° and 85°**, with the radiator held edge-on to the Sun (as SpaceX describes [R3]) unless stated otherwise. Inputs are the defaults in [`assumptions.md`](assumptions.md): emissivity 0.90, junction limit 95 °C, drop 30 K, 600 km.

## Results

| Scenario | Radiator temp | Junction temp | Margin vs 95 °C | Largest tolerable drop | Radiator area that would just work |
|---|---|---|---|---|---|
| **Peak 150 kW**, sun-tracking | 74.7 °C | 104.7 °C | **-9.7 K** | 20.3 K | 125 m² |
| **Average 120 kW**, sun-tracking | 57.5 °C | 87.5 °C | **+7.5 K** | 37.5 K | 100 m² |
| Peak 150 kW, fixed (not tracking) | 83.5 °C | 113.5 °C | -18.5 K | 11.5 K | 144 m² |
| Peak 150 kW, fixed, end-of-life coating (α = 0.30) | 93.1 °C | 123.1 °C | -28.1 K | 1.9 K | 176 m² |

### Main finding

With the model's assumptions, **the 120 kW average load fits within the limit, but the 150 kW peak load does not**: the GPUs would run about 10 K over a 95 °C limit.

For the peak case to work, **any one** of these would be enough, taken on its own:

| Change | Needed | Model assumes |
|---|---|---|
| Smaller junction-to-radiator drop | 20.3 K or less | 30 K |
| Chips rated for a hotter junction | 104.7 °C or more | 95 °C |
| Larger radiator | 125 m² or more (+14%) | 110 m² |
| Lower peak heat load | 132 kW or less | 150 kW |
| Better emissivity | **Not possible**: even a perfect 1.00 gives a 28.7 K tolerable drop, short of 30 K | 0.90 |

The last row matters: **the radiator surface cannot fix the problem on its own.** Reaching the limit requires a better cooling loop, hotter-rated chips, more area or a lower peak load. Combinations also work. For example, a 23 K drop plus a 0.95 emissivity would meet the limit.

![Largest tolerable drop versus emissivity](../figures/max_tolerable_drop.png)

*Where a line is above the dashed 30 K line, the design works. At peak load the line stays below it for every emissivity up to a perfect 1.0.*

![Radiator temperature versus area](../figures/radiator_temp_vs_area.png)

*Radiator temperature falls steeply with area. The published 110 m² sits where the peak-load curve is at about 75 °C.*

### How sensitive is this to the unverified 95 °C limit?

Margin for the baseline peak case, under different assumed junction limits:

| Assumed limit | 85 °C | 90 °C | 95 °C | 100 °C | 105 °C |
|---|---|---|---|---|---|
| Margin | -19.7 K | -14.7 K | -9.7 K | -4.7 K | +0.3 K |

The conclusion flips only if the chips are rated to about **105 °C**. I found no official figure for the Rubin GPUs (see [`assumptions.md`](assumptions.md), reference [R13]), so this is the single most valuable number to pin down.

### A cross-check against SpaceX's own number

Musk is reported to have quoted **1,400 W/m²** of radiator emission [R3]. For a double-sided radiator with emissivity 0.9, that corresponds to a surface temperature of roughly **70 °C** (my arithmetic). This is close to the 75 °C the model finds at peak load. So the published design appears to *intend* a hot radiator, in the 70 to 75 °C range. That in turn implies a cooling loop that runs much hotter than the 45 °C coolant inlet NVIDIA validates for its liquid-cooled racks [R12]. The two temperatures are not directly comparable, because an inlet temperature is the coldest point in the loop while the radiator figure is closer to an average. But the gap is a question worth asking.

## What would change the conclusion

| Open question | Direction | Where it lives |
|---|---|---|
| What junction limit do the space-grade Rubin parts allow? | Higher limit makes the design work | `t_junction_limit_c` |
| What is the real cold-plate and loop temperature drop? | Under about 20 K makes it work | `dt_junction_to_rad_k` |
| Is the coating's emissivity really 0.90? | Small effect: cannot fix peak load alone | `emissivity` |
| Does peak load really mean 150 kW of heat, or more with overhead (pumps, power conversion, laser links)? | More heat makes it worse | `power_w` |
| Is the 110 m² one face, or both faces combined? | If combined, each face is only 55 m²: the model then puts the radiator near 135 °C, far beyond any limit | `rad_area_m2` |
| Does the radiator stay edge-on to the Sun, with no pointing error? | A fixed radiator runs about 9 K hotter than a tracking one; a mispointed one falls in between | `track_sun_yaw` |
| Does the coating darken over the satellite's life? | End-of-life absorptivity adds heat, mainly if sunlight reaches the surface | `solar_absorptivity` |

## Limitations (read before quoting any number)

- **Single-node radiator.** The model treats the radiator as one uniform temperature. A real pumped loop is hotter at the inlet and cooler at the outlet, and fins are never perfectly efficient. Both effects mean a real radiator needs *more* area than this model says, so these results lean optimistic.
- **Heat load equals electrical payload power.** Other heat sources are not included.
- **Perfect sun-tracking.** The tracking case assumes zero direct sunlight on the radiator, an idealization.
- **Simple environment.** Earth albedo and infrared use fixed average values and a simple geometry, and no solar-cycle or seasonal variation.
- **Secondary sources.** The 110 m², 600 km altitude and 1,400 W/m² figures come from press coverage of SpaceX's presentation, not from a SpaceX document.
- **Unverified inputs.** The 95 °C junction limit, the 30 K drop and the masses (which mainly set the size of the temperature swing over an orbit) are the author's assumptions.

## How to reproduce

```bash
python -m starmind.sensitivity                 # print the tables above
python -m starmind.sensitivity --plot          # also regenerate the figures
python -m starmind.sensitivity --config config/my_case.json   # your own assumptions
```

The numbers in this document are checked by tests in `tests/test_sensitivity.py`. If you change the physics or the defaults on purpose, those tests will fail until this document and the expected values are updated.

## References

See the reference list in [`assumptions.md`](assumptions.md): [R1] SpaceX StarMind page; [R2] Notebookcheck; [R3] Aviation Week; [R12] NVIDIA liquid-cooling blog; [R13] Igor's Lab on NVIDIA GPU temperature limits.
