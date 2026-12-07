# D-001: Timing core

Status: proposed

Covers target-table rows 2 (browning time range) and 3 (timing accuracy) and
the RSET interface.

## Context

The browning time is a count of clock periods: time = N / f. Two things must
be set: how long (the browning level, chosen by a person at the knob) and how
fast the chip counts (a time base whose accuracy bounds row 3). The
pre-ratification README table fixed the bounds — 20 s to 240 s from one
external resistor or potentiometer, ± 5 % accuracy over temperature and
supply, ± 2 % stretch — but not the interface or the architecture.

## Options considered

1. **External R + external C oscillator** (the PT8A2514A approach: RX and CX
   pins, ≈ 8.192 kHz at R1 = 47 kΩ with C1 marked 332 — EIA code 3.3 nF —
   per its test circuit). Familiar, but spends a second pin on the capacitor
   and puts part of the accuracy budget in a cheap board capacitor.
2. **External R only, internal capacitor** — the resistor programs an
   internal, supply-referenced bias current that charges an internal PDK
   capacitor; an internal comparator closes the relaxation loop. One pin
   spent; the capacitor is a known, PDK-documented device.
3. **Factory-trimmed internal oscillator, with RSET selecting the count.**
   The knob changes the count independently of the clock period. This costs
   wafer-test time and permanent trim bits, while keeping one board resistor.
4. **External clock input.** No toaster board carries a clock source.

## Decision (kept, made explicit)

Choose option 3. The target and interface are kept. At a valid start the
chip latches the level selected by the resistance from RSET (pin 3) to GND.
The clock is independent of RSET for the entire run, including compensation.

Row 2 kept: 20 s–240 s target (12 levels), 40 s–180 s fallback (8 levels,
same interface), 10 s–300 s stretch (30 levels of 10 s). Row 3 kept: ± 5 %
target, ± 10 % fallback, ± 2 % stretch, over −10 °C to +85 °C and the target
supply range.

The 20 s spacing gives 12 nominal settings on a single knob. The proposed
240 s maximum still needs cold-start shade coverage for the reference
load in D-007. The published peer maxima are 600 s and 1,200 s.

For row 3, at fixed count the PT8A2514A oscillator band of 7808–8576 Hz
relative to 8192 Hz converts to −4.48 % to +4.92 % elapsed time using
`8192/f − 1`. The data apply at 5 V with 47 kΩ / 3.3 nF and 0–85 °C.
Our proposed ±5 % base-time guarantee applies across 4.5–5.5 V and
−10 °C to +85 °C.

### Resistance to level

For a profile with `n` levels, nominal setting `k` (0 through `n−1`) is
`47 kΩ × 10^(k/(n−1))`. Transitions are at the geometric means of adjacent
settings. On first decode use these midpoints, choosing the higher level on
equality. During acquisition, switch up at 1.005 times the midpoint and down
at 0.995 times it. Saturate at the end levels. A potentiometer within a
hysteresis band can select either adjacent level according to its history.

Use a switched on-chip reference resistor from VDD to RSET and digitize
the tap as a fraction of VDD. For tap fraction `v`, the resistance estimate
is `Rref × v/(1−v)`. At wafer test fit the readout to two known resistors
(47 and 470 kΩ) and store the calibration. This measures the absolute
reference on each die. Require ≤ 1 % residual resistance error at the 25 °C
probe condition, including offset and nonlinearity across the range.
Allow a further ±1 % for the board setting including tolerance and
temperature.

Rref is the same high-poly film as the clock resistor, so its drift is a
separate decode term, and it moves the estimate in a direction that depends
on temperature. The stored calibration fixes Rref at its 25 °C value. The
film TCR1 is −1200 / −1000 / −800 ppm/K (min/typ/max), so Rref falls when
hot and rises when cold. A lower Rref raises the tap, and the estimate
`Rref_cal × v/(1−v)` becomes `Rset / (Rref(T)/Rref_cal)`: the decoder reads
**high** when hot and **low** when cold. The ±1 % probe residual and ±1 %
board allowance are taken in the same direction as the drift:

| Corner | Rref(T) / Rref(25 °C) | Reading / nominal |
|---|---:|---:|
| 85 °C (60 K), −1200 ppm/K | 0.928 | 1.01² / 0.928 = **1.0992** (high extreme) |
| 85 °C, −800 ppm/K | 0.952 | 0.99² / 0.952 = 1.0295 |
| −10 °C (35 K), −800 ppm/K | 1.028 | 1.01² / 1.028 = 0.9924 |
| −10 °C, −1200 ppm/K | 1.042 | 0.99² / 1.042 = **0.9406** (low extreme) |

The hot reading stays above nominal and the cold reading below it, so the
two directions are checked against different edges. The upper edge is
0.995 × 10^(1/(2(n−1))), the lower edge of the up-switch band. The lower
edge is 1.005 × 10^(−1/(2(n−1))), the upper edge of the down-switch band.
Each is the geometric midpoint of adjacent settings moved by the 0.5 %
hysteresis in the direction that leaves less room.

| Profile (levels) | Upper edge | Hot margin (to 1.0992) | Lower edge | Cold margin (from 0.9406) |
|---|---:|---:|---:|---:|
| Target, 12 | 1.1048 | +0.55 pts | 0.9051 | +3.5 pts |
| Fallback, 8 | 1.1729 | +7.4 pts | 0.8526 | +8.8 pts |
| Stretch, 30 | 1.0353 | **−6.4 pts** | 0.9659 | **−2.5 pts** |

The 12-level target fits at both ends, with the hot upward transition the
tighter at 0.55 percentage points. The 8-level fallback has ample room. The
30-level stretch does not fit and needs Rref drift cancelled; that is a
stretch-only decision, not made here. An earlier draft of this record
measured the hot error against the lower boundary, which is the wrong
direction. The ngspice RSET sweep includes the film TCR1 limits at −10 °C
and 85 °C and checks the hot upward and cold downward transitions of every
profile. A wrong level is a row 2 failure. Once latched, resistor tolerance
contributes zero period error.

### Clock and time budget

Use an 8192 Hz nominal relaxation oscillator with a GF180 2 fF/µm² MIM
capacitor (`mim_2p0fF`). Its ramp time scales with `C × ΔV / I`. The
PDK scales this capacitor by 0.90 and 1.10 at its fast and slow corners.
At wafer probe, compare the complete oscillator with a tester time reference
at 5 V and 25 °C and trim the charging current. An 8-bit current adjustment
from 0.5 to 1.5 times nominal covers the capacitor scale alone. Verify that it
also brackets the combined process extremes of current, capacitance and
threshold. Store the clock and RSET codes in separate GF180 eFuse fields,
load at POR and inhibit hold until valid codes are available. Qualifying the
programming path, readback and trim range is part of the design. Factory
access uses wafer probe and the existing TEST function.

The 22-bit elapsed-tick counter compares against `selected seconds × 8192`
before compensation. One 20 s step is 163,840 ticks, 240 s is 1,966,080
and 300 s is 2,457,600. Round a compensated count down to a whole tick, using the D-002 linear law.
The row 3 test disables shortening and measures from the start of hold.

| Worst-case contribution to base time, relative to nominal | Target allowance |
|---|---:|
| Residual period error at probe, including MIM spread after trim, code step and tester uncertainty | 1.0 % |
| Period change with temperature at 5 V after trim (capacitor, bias, threshold and comparator delay), itemized below | 2.63 % |
| Additional period change with supply at **each** temperature, including interactions | 0.87 % |
| Count phase, rounding and output release combined | 0.5 % |
| **Total absolute allowance** | **5.0 %** |

All allowances use the same nominal-time denominator and add worst case.
The 0.5 % allowance gives 100 ms even at the shortest 20 s target.
The temperature item rose from 2.5 % to 2.63 % when its arithmetic was
corrected (below). The 0.13 % comes out of the supply allowance so the total
stays 5.0 %. The supply item is an unmeasured allocation, so this is a
tighter target for the sweep to confirm, not new evidence.
Calibration is per die at one temperature. The same codes must meet the
budget at every operating point on that die. These are design allocations
for the ±5 % target. The ±2 % stretch requires its own end-to-end result.

### Temperature allowance: mechanism and arithmetic

The foundry's high-poly resistor (1 kΩ/□ typ) has TCR1 of −1200 / −1000 /
−800 ppm/K (min/typ/max). The selected 2.0 fF/µm² MIM capacitor
(`mim_2p0fF`) has TC1 of +18.8 ppm/K typical and **no published maximum**
([resistor table](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/analog/spice/elec_specs/tables_clear/6_Passive_Elements1.csv),
[2.0 fF/µm² table](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/analog/spice/elec_specs/tables_clear/6_Passive_Elements6.csv)).
The +9.9 / +13.3 / +16.6 ppm/K figures belong to the 1.5 fF/µm² part and
are not used for the selected one.
A charging current of Vref/R from a flat reference makes the period
proportional to R. After a 25 °C trim it then shortens by 6.0 % at 85 °C
(−7.2 % to −4.8 % across the TCR limits), more than twice the 2.63 %
allowance. The sibling gf180-rcosc accepts this drift (DR-0003, DR-0004,
+8.8 % / −10.8 % post-trim over −40…+85 °C) and relies on runtime
discipline against an external time reference. This chip has no such
reference (option 4), so the drift must cancel in the bias.

Bias and reference: derive the charging current from a bandgap-core
reference with a deliberately sloped tap, `Vref(T) = Vref25 × (1 + α(T−25))`
with α set to the typical film TCR1, −1000 ppm/K, through the same resistor
film. `I = Vref(T)/R(T)` is then flat to first order. The ramp swing ΔV
comes from a separate flat tap of the same core, so it does not follow the
slope. The two taps are weights of one CTAT/PTAT mix, as in the sibling
gf180-bandgap block; this record does not claim that block's results.

| Temperature item (hot end, 60 K from the 25 °C trim; the −10 °C end spans 35 K) | Basis | Allowance |
|---|---|---:|
| Film and sloped bias, as a ratio: at 85 °C the film at the −800 ppm/K corner is 0.952 and the −1000 ppm/K sloped tap is 0.940, so R/Vref changes by 0.952 / 0.940 − 1 = +1.2766 % (−1.2766 % at the −1200 ppm/K corner) | exact ratio, not the linear 200 ppm/K × 60 K | 1.28 % |
| MIM TC1 | bounded 23.5 ppm/K × 60 K = 0.141 % (typical alone is 18.8 × 60 = 0.113 %) | 0.15 % |
| Sloped-tap error: slope tolerance and curvature (the foundry table gives no TCR2) | allocation, unmeasured | 0.60 % |
| Comparator and threshold delay drift | allocation, unmeasured | 0.60 % |
| **Total** | | **2.63 %** |

The first row is arithmetic from foundry data. The capacitor row is a
bound, not foundry data: the foundry leaves the 2.0 fF/µm² maximum blank,
so it scales the typical 18.8 ppm/K by the 1.5 fF/µm² part's max/typ
ratio (16.6 / 13.3 = 1.248) to get 23.5 ppm/K. That ratio is an assumption.
It is bounded by the probe-time period-versus-temperature measurement of
the real capacitor (a second probe temperature on a sample of dice) and by
the MIM corner sweep, and the 0.15 % allowance is revisited if either shows
more. The last two rows are allocations with no margin; they are verified,
not assumed. If the corner sweep shows more than 2.63 %, do not widen it
silently. Options
are a second trim temperature at probe or the ±10 % fallback, each
needing a decision-record update.

## Rejected alternatives

- Option 1 (external R + C): spends a pin the 8-pin budget needs (D-006) and
  moves accuracy into an uncontrolled board part. The PT8A2514A can afford
  RX and CX — its relay/key architecture does not carry our NTC and driver
  pins.
- Option 2 couples resistance to period as well as decode. Changing the knob
  would change both factors in the elapsed time and leave the absolute
  capacitor spread in the timing budget.
- Option 4: no clock source exists at the board level this chip targets.

## Consistency with other groups

- Standby (row 11, D-005): the oscillator and its RSET bias are gated off
  with the lever up.
- Compensation (row 4, D-002) multiplies the selected time downward only, so
  the accuracy budget of row 3 is never consumed by compensation.
- Max-time limit (row 9, D-004) uses a separate clock and counter. The
  longest valid target run takes up to 252 s. D-004 gives both watchdog limits.

## Sources

- PT8A2514A datasheet, Diodes Inc.,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-12-07): external R/C oscillator (≈ 8.192 kHz at R1 = 47 kΩ), published
  frequency band 7808–8576 Hz, adjustable timer 30 s–10 min, operating
  temperature 0–85 °C.
- The GF180 model defines the MIM corner multipliers and the foundry
  manual specifies the eFuse geometry (accessed 2026-12-07).
  [MIM corners](https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_pr/blob/9f992d5a9186d1f7820c58f039c484ad35b2edea/models/ngspice/sm141064.ngspice#L483-L515)
  · [eFuse design rules](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/physical_verification/design_manual/tables_clear/42_MCU_eFuse_110.csv)

## Verification

Sweep RSET in both directions in ngspice, checking each nominal setting
at both board tolerance limits and each transition. In cocotb check
the latched level, terminal count and endpoints for all three ranges.
For each process/mismatch sample calibrate once at probe conditions.
Freeze those codes across voltage and temperature. Cross the MOS, resistor
and MIM corners independently, with the film TCR1 set separately to −1200
and −800 ppm/K (override the model's temperature coefficient if its corners
do not span them) at −10 °C and +85 °C, then run Monte Carlo. Report code saturation,
decode errors, each period-error contribution and end-to-end time including
the D-003 release delay. A sweep that re-trims at each temperature cannot
verify this budget.
