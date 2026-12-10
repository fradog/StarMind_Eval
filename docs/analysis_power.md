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
