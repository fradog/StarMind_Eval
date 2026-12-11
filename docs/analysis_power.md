# Power-system analysis: array, eclipse and battery for the AI1 satellite

> **Status: preliminary.** First-pass model with several unverified inputs, listed below. It shows *what would have to be true* for the published design to close, not whether SpaceX's design works.

> **Design revision.** This analysis uses SpaceX's **current** published figures: 250 kW peak / 175 kW average compute, a **210 kW solar array at 250 W/m²** (about 840 m²), a 160 m² radiator and 75 kW per ton [R15][R16]. SpaceX revised these from the June 2026 design (150/120 kW, 70 kW per ton). SpaceX has not published its battery capacity or how long peak power can be sustained [R17].

## The questions

1. Is the 210 kW array enough to run the 175 kW average load, including after years of degradation?
2. SpaceX says sun-synchronous orbit gives "continuous solar power". How continuous is it, and what happens in the eclipses that remain?
3. Peak compute (250 kW) exceeds the array. How much battery does that take, and does the radiator allow it anyway?

## How the model works

- **Orbit.** Circular, sun-synchronous, 575 km (inclination 97.7°), the middle of the FCC's 565-585 km sun-synchronous shell [R27]. The Sun angle (beta) over the year comes from the orbit's local time and a simple seasonal model of the Sun's declination. Dawn-dusk (6:00) is assumed, the best case for sunlight [R19]; SpaceX has not published the local time.
- **Eclipse.** Same geometry as the thermal model.
- **Power flow.** In sunlight the array powers the load and recharges the battery (round-trip efficiency 90%). In eclipse the battery powers the load.
- **Array degradation.** 2.75% per year over a 5-year life, a value from a triple-junction-cell study [R20]. SpaceX's silicon cells and design life may differ. The published 210 kW is treated as start-of-life output.
- **Battery.** Sized so the energy drawn in a normal cycle stays within a 30% depth of discharge, typical for LEO [R21].
- **Peaks** are assumed to be scheduled in sunlight. In eclipse the satellite runs at its average load (adjustable).

## Results

### The orbit is not eclipse-free

Even in a dawn-dusk orbit, the beta angle ranges from about **59° to 90°** over the year. Below roughly 66° at 575 km the satellite dips into Earth's shadow. For this orbit that happens on about **97 days a year**, with eclipses up to **21.1 minutes** per 96.0-minute orbit. That is a short eclipse compared with the 35 minutes of an equatorial orbit, but it is not zero. (This estimate ignores small effects such as the equation of time.) Beta is at or above 85° on only 54 days a year and at or above 89° on 12 days; the orbit is eclipse-free on 268 days. See `docs/summary.md` for how this relates to the thermal sweep.

### The array fits the average load only when there is no eclipse

| Case | Array output | Needed in sunlight | Margin |
|---|---|---|---|
| No eclipse, start of life | 210 kW | 175 kW | 1.20x |
| No eclipse, after 5 years | 183 kW | 175 kW | 1.04x |
| **Worst eclipse day, after 5 years** | 183 kW | **230 kW** | **0.80x** |
| Worst eclipse day, even if 210 kW were end-of-life | 210 kW | 230 kW | 0.91x |

On the worst day the array can support an average load of only about **139 kW**, 80% of the published 175 kW. Counting after 5 years, the array supports the full average load **only when beta is above about 66°**, which is every day *except* the roughly 97 eclipse days.

The 1.2 ratio of array (210 kW) to average load (175 kW) is what you would expect from a design built for a no-eclipse orbit with an allowance for degradation. That is an inference from the numbers, not something SpaceX has stated.

![Array output needed versus beta angle](../figures/power_array_vs_beta.png)

*The red curve is the array output needed in sunlight to run the average load and recharge the battery. Green lines are the published array output at start of life and after 5 years. The shaded band is the beta range over a year for a 6:00 orbit; the part to the left of about 66° is the eclipse season.*

### Ways to close the gap

Each of these, taken on its own, is enough to restore the margin on the worst day (all else as default):

| Option | Result |
|---|---|
| Larger array: 264 kW rating (+26%, about 1,060 m²) | Margin 1.00x |
| Throttle compute to 0% in eclipse | Margin 1.04x; battery drops to 112 kWh |
| Throttle compute to 50% in eclipse | Margin 0.90x (not enough alone) |
| Higher orbit, 1,000 km | Margin 0.90x; eclipses fall to 57 days and 12.9 min |
| Accept about 139 kW average during the eclipse season | Fits; costs 20% of compute on about 97 days a year |

Moving the orbit's local time away from 6:00 makes it worse, not better (7:00 or 5:00 gives 129 eclipse days and 24.1 minutes).

### Battery

For the default case the battery must deliver about **62 kWh** (the worst eclipse at average load). At a 30% depth limit that is an installed **205 kWh**, about **1,370 kg** at 150 Wh/kg (an unverified placeholder). That is the largest single mass in the power system. Halving eclipse compute cuts it to about 112 kWh (750 kg), and at that point the sunlit peak, not the eclipse, sets the size.

### Peak compute: the radiator limits it before the battery does

At 250 kW the array falls 67 kW short, so the battery covers the difference. The thermal analysis says the GPUs reach their limit after only about **3 minutes** at peak (with placeholder thermal mass). Covering 67 kW for 3 minutes takes only about **3 kWh**, a small fraction of the eclipse battery. A peak lasting up to about 55 minutes would not change the battery size. So the peak's duration is limited by cooling, not by stored energy.

![Battery needed versus peak duration](../figures/power_battery_vs_peak.png)

*The installed battery is flat at about 205 kWh until a peak lasts more than about 55 minutes; the radiator's tolerance for peak (purple line) is far shorter.*

### Mass check against the published 75 kW per ton

SpaceX's 75 kW per ton implies a whole satellite of about **2,330 kg** if the figure refers to the average load, or about **3,330 kg** if it refers to the peak. SpaceX does not say which.

With the placeholder inputs, the array and battery alone come to about **2,210 kg**: 95% of the lighter figure. That leaves almost nothing for the compute rack, the radiator and the structure. It closes comfortably only if several inputs are lighter than assumed:

| Variation (others at default) | Array + battery |
|---|---|
| Array 0.5 kg/m² | 1,790 kg |
| Array 1.5 kg/m² | 2,630 kg |
| Battery 250 Wh/kg | 1,660 kg |
| Battery 100 Wh/kg | 2,890 kg |
| Depth limit 40% instead of 30% | 1,870 kg |
| 50% throttling in eclipse | 1,590 kg |

Array areal density and battery specific energy are both unverified placeholders, so treat this as a statement of what would have to be true, not as evidence that the 75 kW per ton figure is wrong.

## Annual energy and the constellation's capacity factor

Everything above looks at one satellite in one orbit on its worst day. A different question is what the **arrays deliver over a year** in each of the six shells, whose satellites differ in altitude and inclination. `starmind.capacity` answers it.

**Definition.** Capacity factor = energy generated in a year ÷ (rated array power × 24 × 365.25 hours). "Rated" is taken as the published 210 kW, as start-of-life output in sunlight at normal incidence. For each shell the model finds the sunlit fraction of the orbit through the year, averages it, and converts it to annual energy per satellite. The shells' energies are added up and divided by the fleet's total rated power.

**How each kind of shell is treated.**
- The three **sun-synchronous** shells (97-99°) keep a fixed angle to the Sun, set by the local time of the ascending node (06:00, the dawn-dusk assumption). Beta follows the same seasonal model as the rest of this document.
- The three **inclined** shells (29-30°) do not. The Earth's bulge turns their orbit plane westward by 5.3 to 6.5° a day, so beta swings between 0° and about 53° every couple of months, and they pass through the full range of eclipse lengths. The year's average is taken over twelve starting orientations because a large constellation fills many planes.

### Results by shell (start of life, arrays always facing the Sun)

| Shell | Altitude | Inclination | Mean eclipse per orbit | Capacity factor | Energy per satellite | Supply ÷ load (start / 5-year average) | Rated power that covers the load at end of life |
|---|---|---|---|---|---|---|---|
| 550-568 km | 559 km | 29° | 33.9 min | 0.646 | 1,189 MWh/yr | 0.78 / 0.72 | 311 kW |
| 565-585 km (sun-sync) | 575 km | 97.7° | 4.5 min | 0.953 | 1,755 MWh/yr | 1.14 / 1.07 | 211 kW |
| 686-718 km | 702 km | 30° | 33.2 min | 0.664 | 1,222 MWh/yr | 0.80 / 0.74 | 303 kW |
| 707-744 km (sun-sync) | 726 km | 98.3° | 3.3 min | 0.967 | 1,780 MWh/yr | 1.16 / 1.08 | 208 kW |
| 946-978 km | 962 km | 30° | 32.3 min | 0.690 | 1,270 MWh/yr | 0.83 / 0.77 | 292 kW |
| 967-1,002 km (sun-sync) | 984 km | 99.4° | 1.7 min | 0.984 | 1,812 MWh/yr | 1.18 / 1.10 | 204 kW |

![Capacity factor by shell](../figures/capacity_factor.png)

**The by-shell results are the findings.** "Supply ÷ load" is the average array output (capacity factor × 210 kW) over the 175 kW average load. It has to be judged satellite by satellite: surplus power on a dawn-dusk satellite cannot be passed to an inclined one.

- The **sun-synchronous satellites** produce more than the average load on average: 1.14 to 1.18 times at the start of life, 1.07 to 1.10 times averaged over five years. Their margin is thin once battery round-trip losses are counted, and the worst eclipse days (previous sections) are a separate test.
- The **inclined satellites** produce only 0.78 to 0.83 times the average load at the start of life, and 0.72 to 0.77 over five years. To run 175 kW on average they would need about 290 to 310 kW of rated arrays at the end of life, about 40 to 50% more than 210 kW. Or they would have to run at roughly three quarters of the load.

### The fleet total is a scenario, not a result

The published order gives no split of satellites between shells. With equal shares the fleet generates about 1,505 TWh a year, against about 1,534 TWh for the load (the same 175 GW used in the terrestrial analysis), and the fleet capacity factor is 0.817 (0.763 averaged over five years). That number moves in a straight line with the share of satellites in the sun-synchronous shells:

| Share of satellites in the sun-synchronous shells | Fleet capacity factor (start of life) |
|---|---|
| 0% | 0.667 |
| 25% | 0.742 |
| 50% (equal shares, as assumed) | 0.817 |
| 75% | 0.893 |
| 100% | 0.968 |

The aggregate hides the split between the two groups, and a pooled energy balance (about 0.98 times the load at equal shares) is not meaningful for the reason above.

### How sensitive is it?

| Change | Effect |
|---|---|
| Arrays rotate about one axis only (lose cos beta) | Fleet factor falls to 0.43; the sun-synchronous shells fall to 0.25, because the Sun is nearly edge-on to their arrays |
| Node time moves from 06:00 to 06:30 | Sun-synchronous shells fall from 0.968 to 0.963 |
| Node time 07:00 / 08:00 / noon | 0.947 / 0.809 / 0.648 |

**Pointing matters a great deal in dawn-dusk orbits.** If AI1's arrays turn about a single axis, the Sun is almost perpendicular to their rotation axis at beta near 90°, and the arrays would collect only a quarter of their rated output. AI1's pointing is not published, so the main result assumes perfect tracking, as the rest of this document does, and is therefore an upper bound.

### What "rated" means here

The 210 kW figure comes from secondary reports [R16], and the sources I could read do not say whether it is a start-of-life or end-of-life rating, nor at what cell temperature. If it is an end-of-life rating, the start-of-life output is about 20% higher and every supply-to-load ratio above rises with it. If it is a cool-cell value, arrays that run hot in orbit deliver less. The capacity factors themselves do not change, because they are relative to whatever rating is used. Also, in a dawn-dusk orbit the array can make more power than the satellite uses, so the energy "generated" (what the arrays could produce) is more than what is delivered; this follows the usual convention for a capacity factor.

### A flag on the shell data

The order, as reported in secondary sources [R27], lists the 707-744 km shell as sun-synchronous at 97.2°. A sun-synchronous orbit at that altitude needs about 98.3°. At 97.2° the orbit plane would drift about three hours of local time per year relative to the Sun, instead of staying at dawn-dusk, and that shell's capacity factor would be 0.877 rather than 0.967 (fleet 0.802 rather than 0.817 at equal shares). The main result uses the sun-synchronous inclination, on the assumption that the shell is meant to be dawn-dusk, but this should be checked against the FCC order itself. The other two sun-synchronous shells are consistent with their altitudes.

### What this leaves out

All of these would lower the result: penumbra, array temperature (cells lose efficiency when hot), electrical and cell losses beyond the yearly degradation, battery round-trip losses, and any time spent pointing away from the Sun. An annual average is also only a necessary test of the energy balance, because energy passes through the battery in every eclipse. The sun model is a circular Earth orbit, as in the rest of the analysis, and the shadow is a plain cylinder with no penumbra. The three sun-synchronous shells use the repo's seasonal formula for beta, while the inclined shells use a vector calculation (the two agree to better than half a percent on the annual average). Each shell is represented by its mid-altitude, and 29° stands in for the 26-32° shell.

## What would change the conclusion

| Open question | Effect | Where it lives |
|---|---|---|
| Is 210 kW a start-of-life, end-of-life or orbit-average figure? | End-of-life reading raises the worst-day margin to 0.91x | `array_rated_w` |
| What is the actual orbit local time and altitude? | Sets the eclipse season (57 to 129 days across the range tried) | `ltan_hours`, `altitude_km` |
| Will the satellite throttle in eclipse? | Largest lever on both array margin and battery size | `eclipse_load_fraction` |
| What are the array area and mass? One report cites an envelope up to 4,000 kg and an array on the order of 1,500 m² [R17]; that is not consistent with 210 kW at 250 W/m² (840 m²) | If 1,500 m² is right, the array has ample power | `array_rated_w`, `array_areal_density_kg_m2` |
| What battery is on board? | Undisclosed [R17] | `battery_*` |
| How long are the peaks? | Cooling limits them to minutes unless thermal mass is larger | `peak_duration_min` |

The 4,000 kg and 1,500 m² figures come from a third-hand snippet of an FCC docket, which I could not open. Tracking down the primary filing is a good next step.

## Limitations (read before quoting any number)

- **Seasonal model.** Beta comes from a sine model of the Sun's declination; it ignores Earth's orbital eccentricity and the equation of time. Eclipse-day counts are good to a few days, not exact.
- **Circular orbit, constant altitude,** no atmospheric drag or station-keeping power.
- **Constant array output.** No temperature derating, pointing error, shadowing by the radiator or the spacecraft, or off-nominal sun angles on the arrays.
- **Battery model is energy-only.** No power limits, temperature effects or capacity fade over the life.
- **Loads other than compute** (laser links, pumps, avionics) are not included, which makes everything here optimistic.
- **Unverified inputs.** Degradation rate, design life, array and battery mass properties, round-trip efficiency and the 6:00 orbit time are the author's assumptions.

## How to reproduce

```bash
python -m starmind.power                       # print the report
python -m starmind.power --plot                # also regenerate the figures
python -m starmind.power --set eclipse_load_fraction=0.5 --set array_rated_w=264000
python -m starmind.power --config config/june_2026_design.json
```

The numbers in this document are checked by tests in `tests/test_power.py`.

## References

See [`assumptions.md`](assumptions.md): [R15] and [R16] (current design figures); [R17] Converge Digest (battery and peak duration undisclosed); [R19] dawn-dusk orbit beta angles; [R20] array degradation; [R21] LEO battery cycling.
