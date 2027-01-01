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
Row 3 is chip-only elapsed-time accuracy at the correctly latched setting,
with compensation disabled, across 4.5–5.5 V and −10 °C to +85 °C.
Row 2 separately budgets the external resistance, readout and decode.
For example, latching 220 s at the nominal 240 s setting fails row 2 even
if the chip times 220 s exactly. At the correct 240 s setting, the row 3
target accepts 228–252 s before compensation.

### Resistance to level

For a profile with `n` levels, nominal setting `k` (0 through `n−1`) is
`47 kΩ × 10^(k/(n−1))`. Transitions are at the geometric means of adjacent
settings. On first decode use these midpoints, choosing the higher level on
equality. During acquisition, switch up at 1.005 times the midpoint and down
at 0.995 times it. Saturate at the end levels. A potentiometer within a
hysteresis band can select either adjacent level according to its history.

Switch a nominal 150 kΩ reference from VDD to RSET and sample the tap with
the 10-bit ratiometric converter shared with the NTC input (D-002). For tap
fraction `v = RSET/(Rref + RSET)`, the decoder estimates resistance as
`Rref_cal × v_read/(1−v_read)`. At 5 V and 25 °C the wafer tester measures
the tap voltage with two known resistors (47 and 470 kΩ) and fits
`Rref_cal` from `RSET × (1−v)/v`. With the reference switched off, sweep
a tester-forced tap voltage to measure the converter offset independently.
Store both trims and apply the offset correction to the RSET code divided
by 1024. Allow ±1 % for the board resistance over temperature, including
potentiometer wiper error and drift. Over the 95 K span of −10…+85 °C that
allowance is about 105 ppm/K in total, wiper drift included, and it is spent
inside the 1.61-point hot-edge decode margin at 12 levels below. This record
cites **no potentiometer part** that meets it: ±100 ppm/K cermet trimmer
temperature coefficients are common in vendor listings, but that alone is
0.95 % over the span with nothing left for wiper drift or setting stability,
so none is claimed to comply. A set of fixed resistors with a 25 ppm/K-class temperature
coefficient would leave margin, but no series is cited here either; a
potentiometer is allowed only if its datasheet states a total tolerance of ±1 % over the span
including wiper. **Open item:** no qualifying part is cited, so the
potentiometer option is unsupported until one is cited with its combined
error at the intended settings, or a decision sets a supported interface or
tolerance. For reference only, at ±2 % board tolerance the 12-level equations
give hot/cold decode margins of +0.536 / +2.322 percentage points (hot bound
1.01 × 1.02 / 0.937036); this neither qualifies a part nor changes the ±1 %
requirement. The board-allowance sweep in Verification also runs ±1.5 % and
±2 %, and if the board cannot hold ±1 %, the allowance widens and the level
count is re-derived by a decision-record update.

Require the unloaded tap to stay within 0.18–0.82 VDD over the full board
range, process and temperature. With the ±1 % board tolerance, the 474.7 kΩ
high endpoint requires Rref ≥ 474.7 × 0.18/0.82 kΩ, and the 46.53 kΩ low
endpoint requires Rref ≤ 46.53 × 0.82/0.18 kΩ. This gives an operating
window of about 104.20–211.97 kΩ for the complete reference resistor.
At nominal settings and Rref the tap endpoints are 0.239 and 0.758.
Keep the probe calibration frozen over the operating range.

- Rounding to the nearest code contributes at most 1/2048 of VDD. Allow a
  further 0.0005 of VDD for residual offset, gain, nonlinearity, input
  loading and settling. For `e = v_read − v`, the exact fractional error
  in `v/(1−v)` is `e/[v × (1−v−e)]`. At either sign of the combined
  error, the largest magnitude is 0.674 % or less (at the high tap with
  positive error). Quantization alone contributes at most 0.332 %.
- Allow ±0.30 % resistance-scale error for the reference fit and departure
  of the complete resistor from the body drift below. For body ratio
  `b = Rbody(T)/Rbody(25 °C)`, require `b × Rref_cal/Rref(T)` to lie
  within 0.997–1.003. The combined readout factor lies between
  `0.997 × (1−0.00674)` and `1.003 × (1+0.00674)`, inside 0.99–1.01.
  This is the **entire ±1 % readout term**, including quantization. The
  separate board tolerance and body drift enter the corner table below.

Rref is the same high-poly film as the clock resistor, so its drift is a
separate decode term, and it moves the estimate in a direction that depends
on temperature. The stored calibration fixes Rref at its 25 °C value. The
pinned GF180 model gives the film a linear coefficient and a quadratic one:
`R(T)/R25 = 1 + TCR1 × ΔT + TCR2 × ΔT²`, with TCR2 = +2.51e-6 /K²
([model](https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_pr/blob/9f992d5a9186d1f7820c58f039c484ad35b2edea/models/ngspice/sm141064.ngspice#L38835-L38872)).
TCR1 is −1200 / −1000 / −800 ppm/K (min/typ/max) in the foundry table (the
model's own typical is −939 ppm/K, inside that span). Rref falls when hot
and rises when cold, and the quadratic term adds back 0.90 % at +60 K and
0.31 % at −35 K. A lower Rref raises the tap, and the estimate
`Rref_cal × v/(1−v)` becomes `Rset / (Rref(T)/Rref_cal)`: the decoder reads
**high** when hot and **low** when cold. The ±1 % readout allocation and ±1 %
board allowance are taken in the same direction as the drift:

| Corner | Body ratio b | Reading / nominal |
|---|---:|---:|
| 85 °C (+60 K), −1200 ppm/K | 0.937036 | 1.01² / 0.937036 = **1.0886** (high extreme) |
| 85 °C, −800 ppm/K | 0.961036 | 1.01² / 0.961036 = 1.0615 |
| −10 °C (−35 K), −800 ppm/K | 1.031075 | 0.99² / 1.031075 = 0.9506 |
| −10 °C, −1200 ppm/K | 1.045075 | 0.99² / 1.045075 = **0.9378** (low extreme) |

The hot reading stays above nominal and the cold reading below it, so the
two directions are checked against different edges. The upper edge is
0.995 × 10^(1/(2(n−1))), the lower edge of the up-switch band. The lower
edge is 1.005 × 10^(−1/(2(n−1))), the upper edge of the down-switch band.
Each is the geometric midpoint of adjacent settings moved by the 0.5 %
hysteresis in the direction that leaves less room.

| Profile (levels) | Upper edge | Hot margin (to 1.0886) | Lower edge | Cold margin (from 0.9378) |
|---|---:|---:|---:|---:|
| Target, 12 | 1.1048 | +1.61 pts | 0.9051 | +3.27 pts |
| Fallback, 8 | 1.1729 | +8.42 pts | 0.8526 | +8.52 pts |
| Stretch, 30 | 1.0353 | **−5.33 pts** | 0.9659 | **−2.81 pts** |

Under these allocations the 12-level target fits at both ends. The tighter
margin is 1.61 percentage points at the hot upward transition. The 8-level
fallback fits. The 30-level stretch requires a separate decision on Rref
drift cancellation. The quadratic term helps this
decode (it pulls both extremes toward nominal), but it hurts the clock
budget below, where it is applied in full. The ngspice RSET sweep includes the film TCR1 limits at −10 °C
and 85 °C, with the model's TCR2 left in, and checks the hot upward and cold
downward transitions of every profile. A wrong level is a row 2 failure.
Once latched, resistor tolerance contributes zero period error.

### Clock and time budget

Use an 8192 Hz nominal relaxation oscillator with a GF180 2 fF/µm² MIM
capacitor (`mim_2p0fF`). Its ramp time scales with `C × ΔV / I`. The
PDK scales this capacitor by 0.90 and 1.10 at its fast and slow corners.
Those are the ngspice model's corner multipliers, not the published spread.
The pinned PDK `elec_specs` tables give the selected 2.0 fF/µm² MIM as
1.8 / 2.0 / 2.2 fF/µm² (±10 %) and the 1 kΩ/□ resistor as 800 / 1000 / 1200 Ω
(±20 %). The ±15.33 % figure (1.27 / 1.50 / 1.73) belongs to the 1.5 fF/µm²
option, which this design does not use; the sibling gf180-rcosc sized its trim
from it. As additional design margin only, the sweep also adds ±15.33 %
capacitance. Planned coverage check: the 0.5–1.5 current range below is to be
shown by calculation and ngspice sweep to cover ±10 % capacitance with ±20 %
resistance together, then the margin case; this is not yet run.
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
| Period change with temperature at 5 V after trim (capacitor, bias, threshold and comparator delay), itemized below | 2.77 % |
| Additional period change with supply at **each** temperature, including interactions | 0.73 % |
| Count phase, rounding and output release combined | 0.5 % |
| **Total absolute allowance** | **5.0 %** |

All allowances use the same nominal-time denominator and add worst case.
The 0.5 % allowance gives 100 ms even at the shortest 20 s target.
The temperature item is 2.77 %: it rose from 2.5 % to 2.63 % when its
arithmetic was corrected, and to 2.77 % when the film's quadratic
coefficient and the −10 °C end were added (below). Each rise comes out of
the supply allowance (0.87 % to 0.73 %), so the total stays 5.0 %. The
supply item is an unmeasured allocation, so this is a tighter target for the
sweep to confirm, not new evidence. The main oscillator, comparator and
counter run from a local rail regulated from the main bandgap core, with
its setpoint below the 4.5 V operating minimum minus regulator dropout. The 0.73 % is then
the line-regulation residual over 4.5–5.5 V. It is not scaled from the
sibling gf180-rcosc, which measured −2.07 % / +1.17 % for ±10 % of an
unregulated rail ([budget](https://github.com/2AMLogic/gf180-rcosc/blob/fbee4fc3/README.md#L92-L95)),
and an unregulated oscillator would exceed it. If the sweep over the regulated
rail shows more than 0.73 %, widen it only through a decision-record
update, not silently.
Calibration is per die at one temperature. The same codes must meet the
budget at every operating point on that die. These are design allocations
for the ±5 % target. The ±2 % stretch requires its own end-to-end result.

### Temperature allowance: mechanism and arithmetic

The foundry's high-poly resistor (1 kΩ/□ typ) has TCR1 of −1200 / −1000 /
−800 ppm/K (min/typ/max) and, in the pinned model, a quadratic coefficient
TCR2 = +2.51e-6 /K² about 25 °C (see above). The selected 2.0 fF/µm² MIM
capacitor (`mim_2p0fF`) has TC1 of +18.8 ppm/K typical in the foundry table
and **no published maximum**
([resistor table](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/analog/spice/elec_specs/tables_clear/6_Passive_Elements1.csv),
[2.0 fF/µm² table](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/analog/spice/elec_specs/tables_clear/6_Passive_Elements6.csv)).
The +9.9 / +13.3 / +16.6 ppm/K figures belong to the 1.5 fF/µm² part and
are not used for the selected one.
A charging current of Vref/R from a flat reference makes the period
proportional to R. After a 25 °C trim it then shortens by 5.1 % typically at
85 °C (−6.3 % to −3.9 % across the TCR1 limits with curvature), well over
the 2.77 % allowance. The sibling gf180-rcosc accepts this drift (DR-0003, DR-0004,
+8.8 % / −10.8 % post-trim over −40…+85 °C) and relies on runtime
discipline against an external time reference. This chip has no such
reference (option 4), so the drift must cancel in the bias.

Bias and reference: derive the charging current from a bandgap-core
reference with a deliberately sloped tap, `Vref(T) = Vref25 × (1 + α(T−25))`,
through the same resistor film. `I = Vref(T)/R(T)` is then flat to first
order. The film is not linear: its quadratic term is positive on both sides
of 25 °C, so a linear tap cannot track it at both ends. α is therefore
**not** set to the typical TCR1. It is set to **−870 ppm/K**, the value that
equalizes the worst film-to-tap error at the two ends of the span with the
quadratic term included (the sweep below re-derives it from the final
model). The ramp swing ΔV comes from a separate flat tap of the same core, so
it does not follow the slope. The two taps are weights of one CTAT/PTAT
mix, as in the sibling gf180-bandgap block; this record does not claim that
block's results.

| Temperature item (hot end 60 K from the 25 °C trim; the −10 °C end spans −35 K) | Basis | Allowance |
|---|---|---:|
| Film and sloped bias, as a ratio R(T)/R25 over 1 + α(T−25), with TCR1 at its limits and TCR2 = +2.51e-6 /K². Hot: tap 0.9478, film 0.937036–0.961036, so −1.14 % to +1.40 %. Cold: tap 1.03045, film 1.031075–1.045075, so +0.06 % to +1.42 % | exact ratio, not a linear ppm/K × K product | 1.42 % |
| High-poly terminal resistance | At 25 °C the two terminals total ≤ 0.20 % of the full resistance. Include both terminal temperature coefficients and both film corners | 0.10 % |
| MIM TC1 | Stress the selected capacitor at 37.6 ppm/K. Its linear term contributes 0.226 % over 60 K (typical 18.8 ppm/K contributes 0.113 %) | 0.23 % |
| Sloped-tap error: slope tolerance (the film curvature is itemized in row 1, not here) | allocation, unmeasured | 0.60 % |
| Change in ramp swing and switching delay | allocation for their combined effect on period, unmeasured | 0.42 % |
| **Total** | | **2.77 %** |

For comparison, a linear tap with α = −1000 ppm/K (the earlier choice) gives
−0.32 % to +2.24 % at the hot end from the same film, because the
curvature moves the film's hot value away from a linear tap on one side
only. That tap would spend the 0.60 % tap-tolerance item and more. The
−870 ppm/K choice spends 1.42 % on the film and leaves the 0.60 % item for
slope tolerance alone. The sensitivity is 0.006 % of period error per
ppm/K of α error at 60 K, so ±0.60 % corresponds to roughly ±100 ppm/K of
slope error.

The high-poly terminal model has TC1 = −7920 ppm/K and
TC2 = +4.25e-5 /K² about 25 °C. Its resistance ratio `r_terminal` is
`1 + TC1 × ΔT + TC2 × ΔT²`. With terminal fraction `p` at trim, the full
resistor ratio is `r_film + p × (r_terminal − r_film)`. The terminal
contribution to the period ratio is therefore
`p × |r_terminal − r_film| / (1 + α × ΔT)`. At `p = 0.002`, taking the
larger contribution across the two film TCR1 limits gives the following
rounded-up bounds. [Pinned high-poly terminal model](https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_pr/blob/9f992d5a9186d1f7820c58f039c484ad35b2edea/models/ngspice/sm141064.ngspice#L38856-L38862) (accessed 2026-12-29).

| Temperature | Terminal resistance ratio | Worst terminal contribution to period |
|---|---:|---:|
| 85 °C | 0.6778 | 0.060 % |
| −10 °C | 1.3292625 | 0.058 % |

Both endpoints fit the 0.10 % allocation. Size the clock-bias and RSET
reference resistors to meet the terminal fraction limit at every calibration
corner. Verify the full model with both terminals and fit `α` again against
the combined film and terminal ratio. The 0.10 % allowance also fits within
both 12-level decoder margins.

The 2.0 fF/µm² capacitor has no published TC1 maximum. A 2× stress factor
on its 18.8 ppm/K typical value covers the ratio of the 1.0 fF/µm²
flavour's published 20 ppm/K maximum to its 10 ppm/K typical. Use
37.6 ppm/K as a sensitivity requirement and wafer probe to bound the
selected capacitor on silicon.
[1.0 fF/µm² table](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/analog/spice/elec_specs/tables_clear/6_Passive_Elements5.csv)

The capacitor and terminal allowances leave 0.42 % for swing and delay.
The total stays at 2.77 %. If the tests below exceed any allowance,
revisit the allocation or the circuit by decision record before claiming
±5 %. Options include a second trim temperature at probe or the ±10 %
fallback, subject to D-004's watchdog conditions.

#### Isolating the capacitor term

The stock MIM corners cannot exercise the assumed limit. The foundry `fast`,
`typical` and `slow` corners scale the capacitance (0.90 / 1.00 / 1.10) and share one set
of temperature coefficients. Running the pinned `mim_2p0fF` model at zero DC
bias, 1 kHz, 20 × 20 µm, 25 °C and 85 °C gave the same
+0.0676 % change at all three corners (`c_tc1` = 1.46e-5, `c_tc2` = −5.55e-8). A
stock corner sweep exercises capacitance spread with a single TC1.
Two independent checks cover the stress requirement:

1. **Coefficient sweep in ngspice.** Run the complete oscillator from a
   local copy of the model, pinned by hash, with `c_tc1` overridden to
   0, 14.6 (model), 18.8, 25, 37.6 and 47 ppm/K, with `c_tc2` held.
   Freeze the 25 °C trim and sweep −10 °C and 85 °C with the full resistor
   terminal model and the allocated slope, swing and delay errors.
   Require total temperature drift ≤ 2.77 % through 37.6 ppm/K, including
   that point. Record the response at 47 ppm/K as sensitivity data.
2. **Wafer-probe measurement on each clock.** On a sample of dice per lot,
   trim once at 5 V and 25 °C. Use TEST (D-006) to select the main clock,
   then the watchdog. At 5 V, repeat at 25, −10 and 85 °C with the same
   trim. For each clock force its nominal charging current and then twice
   that current. Capture the ramp voltage, the comparator trip reference
   and the current-switch edges with high-impedance wafer probes.

   Choose two calibrated voltages inside the uninterrupted charging ramp
   at all three temperatures. Use the same voltages for both currents.
   Integrate the net charging current between those crossings to obtain
   charge `Q`, and calculate `C = Q/(V₂ − V₁)`. Account for leakage and
   probe loading in the charge and capacitance estimates. The crossings
   occur before the comparator switches, so a change in switching delay
   cannot change the integration interval at a given ramp slope.
   For each die, clock and current, require
   `|C(T)/C(25 °C) − 1|` plus its measurement uncertainty to be at most
   0.23 % at 85 °C and 0.14 % at −10 °C. The cold limit includes the
   pinned quadratic term at 37.6 ppm/K.

   For the swing and delay allocation, record the voltage at ramp start
   and at the comparator input crossing. Time the rest of the cycle from
   that crossing to the next ramp start, marking the current-switch edge
   so propagation delay and reset time are visible at each slew. In TEST
   mode measure a 25 °C charge-versus-voltage trace spanning all observed
   start and trip voltages. For each temperature and current, calculate a
   period using the charge between its measured endpoints on that reference
   trace divided by the forced current, plus its measured delay and reset
   time. This holds capacitance fixed while allowing swing and delay to vary.
   At nominal current the absolute change from the 25 °C result plus
   uncertainty must fit 0.42 % of the clock's nominal period. Record the
   doubled-current result separately. Finally restore the normal bias and
   verify the 2.77 % total period-change limit with the trim frozen.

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
at both board tolerance limits and both sides of each converter transition.
Record the unloaded tap span, the displacement of code thresholds from the
ideal half-LSB boundaries after offset correction, and the reference-scale
factor above. Use the full resistor subcircuit including its two terminal
resistors with their own temperature coefficients. Check the three limits
(0.18–0.82, ±0.0005 and ±0.30 %) separately. Replay the measured codes
through the calibrated decoder in cocotb and check latched levels, count
endpoints and both hysteresis edges against the profile table.
For each process/mismatch sample calibrate once at probe conditions.
Freeze those codes across voltage and temperature. Cross the MOS, resistor
and MIM corners independently, with the film TCR1 set separately to −1200
and −800 ppm/K (override the model's temperature coefficient if its corners
do not span them; leave TCR2 in) at −10 °C and +85 °C, add the independent
`c_tc1` sweep above, then run Monte Carlo. Re-derive the sloped-tap α
with the terminal resistances included in the oscillator as well. Report code
saturation, decode errors, each period-error contribution and end-to-end time including
the D-003 release delay. A sweep that re-trims at each temperature cannot
verify this budget.
