# D-007: Comparison basis

Status: proposed

New record — the pre-ratification README table had no comparison basis.
The target-spec issue (#1) asks for commercial toaster-timer parts from
current public datasheets, with the PT8A2514A family (the README's starting
point) listed first.

## Context

This part re-creates a category that exists commercially — the single-chip
toaster controller — and the market review needs to read, from primary
sources, what the incumbent parts actually do, so the target table can be
judged as competitive rather than invented. This record fixes what the
public datasheets say and where this specification deliberately departs.

## The parts

**PT8A2514A** — Diodes Inc. (Pericom lineage), "New Toaster Controller",
document 12-03-0003 (PT0271-2, 2012-03-28), lead-free DIP-8:

| Aspect | PT8A2514A (published) | gf180-toaster (this spec) |
|--------|------------------------|---------------------------|
| User interface | Button-driven: Defrost / Reheat / Bagel keys, key-scan circuit | Knob (RSET resistor) + mechanical lever latch |
| Load switch | Relay through an external 8050 NPN with a 1N4148 clamp; pins ≤ 20 mA absolute-maximum, LED-drive class | On-chip low-side driver, ≥ 50 mA at VOL ≤ 0.6 V (≥ 150 mA stretch held out). D-003 caps the coil rail at 5.20 V (0.50 V clamp) or 4.70 V (1.00 V clamp) and at instantaneous VDD in both cases, with coil L/R ≤ 1 ms |
| Time setting | External R/C oscillator (RX, CX pins), ≈ 8.192 kHz at 47 kΩ / 3.3 nF, adjustable 30 s–10 min | One external resistor (RSET), internal capacitor; 20–240 s in 20 s steps |
| Accuracy | 7808–8576 Hz about 8192 Hz gives −4.48 % to +4.92 % elapsed time for fixed count at 5 V, 47 kΩ / 3.3 nF and 0–85 °C | Proposed ± 5 % chip-only base elapsed time at a correctly decoded setting over −10 °C to +85 °C and 4.5–5.5 V (D-001) |
| Temperature input | External NTC in the application circuit's resistor network (NTC1, R11 = 27 kΩ); effect documented at circuit level only | Proposed linear 0–50 % reduction from the tap. The D-002 reference divider gives 240 s at 25 °C and 120 s at 75 °C for a 240 s selection. An open restores the selected deadline unless a high-side event has latched maximum cut. Short and hot over-range both latch maximum cut |
| Safety | POR clears outputs. SW3 cancels and oscillator loss disables the relay. The datasheet gives no timed residual-current bound, independent hold ceiling or falling BOR limit | Proposed ≤ 50 ms cancel to winding current ≤ 0.10 mA, ≤ 300 s hold through timer faults, and bounded BOR with a fresh lever re-arm (D-004, D-005) |
| Supply | 3.5–5.5 V, ICC ≤ 500 µA running with unloaded outputs | Board rail at pin 8 must stay within 4.5–5.5 V during hold. Standby pin IDD is ≤ 100 µA. At 5 V the reference divider adds nominally 360 µA at 25 °C (D-005). |
| Modes | Defrost / Reheat / Bagel | None — excluded until the basic timer, temperature input and hold-down driver are verified (CLAUDE.md) |

**How to read the table.** Every figure in the right-hand column is a
proposed target. None has been measured, and none is a claimed edge over the
peer. For temperature compensation, cancel, power-on clear and oscillator-loss
inhibit (rows 4, 6, 7 and 9), the PT8A2514A datasheet documents the function
(an NTC in the application network, a cancel switch, POR clearing outputs,
relay disabled on oscillator loss) but publishes no compensation curve,
cancel-to-coil-current time, fresh-lever requirement or independent timeout.
The comparison is therefore of functions. The GF180 bounds are bounds this
part sets for itself, and the datasheet leaves the peer's values unstated.
For the NTC open/short disposition and the brownout thresholds and re-arm
(rows 8 and 10), the cited Diodes datasheets give no comparable
specification. The proposed
behaviour is published as a design choice, with no implied advantage
until the harness measures it.

**PT8A2515** — same family, "Simple Timer", document 2013-07-0010
(PT0272-3, 2013-08-01): 3.5–5.5 V, external R/C adjustable 30 s–20 min,
TO-94 and SOT23-5 packages. Cited as the family's low-pin-count anchor for
the 6-pin stretch (D-006).

**PT8A2511** — Diodes document 43094 Rev 3-4. The manufacturer marks the
part discontinued. Its 8-pin DIP application uses a 3.9 V controller
rail, below our 4.5 V minimum. The electrical table lists 100 µA maximum
supply current at 4.0 V with outputs floating. That condition differs
from our lever-up pin IDD measurement. A 100 µA standby target is no
basis for claiming a current advantage.

**BCT5511** — Broadchip's Rev. 1.0 datasheet gives operating ICC ≤ 100 µA
at 4 V with its oscillator R/C connected and outputs floating, over 0–85 °C.
It also specifies a 300 s safety shutoff. Row 9 targets the same duration.
The datasheet gives no independent-clock error budget for that comparison.

**Active discrete implementation** — TI's MSPM0C1104 is available in an
8-pin package and provides a 12-bit ADC for external taps and firmware
timing. Its 1.62–3.6 V rail needs regulation on a 5 V board. The implementation
also needs an external low-side switch and clamp. TI's active TPL5010
is a timer/watchdog component for such a design: 1.8–5.5 V and 35 nA
typical at 2.5 V. Those are component values for the companion timer.
Compare the implemented controller's total board current and release
behaviour with the corresponding complete gf180-toaster board.

## What this comparison establishes

- The category, the 8-pin cost class and the ~5 V rail are commercial
  reality, not aspirations (PT8A2514A).
- The incumbent uses an external transistor and a silicon diode. Row 5
  targets direct 50 mA drive. Include the qualified clamp and the circuitry needed
  to meet the coil-rail limit when comparing boards at 5.5 V.
- At 5 V and 25 °C the 100 µA pin target plus the reference divider is
  about 460 µA before other board loads. Row 11 budgets only the idle
  interval between runs. Its 100 µA target and the BCT5511's 100 µA
  operating limit describe different states and rails. An operating-current
  comparison needs our separate running IDD result with the load conditions
  stated (D-005).
- The PT8A2514A and PT8A2515 give the same oscillator band at 5 V with 47 kΩ /
  3.3 nF over 0–85 °C. At fixed count, `t/t_nom − 1 = 8192/f − 1`.
  The high frequency gives −4.48 % elapsed time and the low frequency
  gives +4.92 %. For the BCT5511 the corresponding fixed-R/C band is
  −6.57 % to +7.56 % at 4 V (952–1096 Hz about 1024 Hz). Row 3 proposes
  ±5 % across the full target rail and temperature range at a correctly
  decoded setting. The ±10 % fallback allows more error than either peer band and
  forfeits any claim to matching their fixed-R/C accuracy.
- Mode functions (defrost / reheat / bagel) are a deliberate exclusion here,
  not an oversight: CLAUDE.md holds them out until the basic timer, the
  temperature input and the hold-down driver are verified.

## Cold-start browning range

Use two room-temperature slices of unfrozen plain white sandwich bread from
one loaf, one slice per slot of a two-slot pop-up toaster. Each setting is
a first-batch test. Let the toaster and sensor return to 25 ± 1 °C before
each run. The D-002 reference divider puts the sensor at the cold end of the
compensation curve. Record all 12 settings, with the actual hold duration
and shade on each of the four bread faces. The 11 settings below 240 s
are recorded without a shade pass criterion.

### Deadline by timing-accuracy grade

Use the shortest permitted hold for the selected maximum. The D-002 cold
cut can be as large as 2 percentage points and combines multiplicatively
with the fastest base time in row 3. The deadline is the nominal maximum
multiplied by 0.98 and by one minus the row 3 accuracy allowance. Each
bench release window covers the final 0.10 s up to and including that
deadline. The earlier 228 s figure assumed zero cut on every die and is
withdrawn.

| Nominal maximum setting | Row 3 target accuracy (±5 %) | Row 3 fallback accuracy (±10 %) |
|---|---:|---:|
| 240 s | 223.34–223.44 s | 211.58–211.68 s |
| 180 s | 167.48–167.58 s | 158.66–158.76 s |

The 180 s row applies only to qualification of the eight-setting fallback
range. The 240 s range at ±10 % accuracy still requires D-004's watchdog
margin for that accuracy grade.

### Setting and measuring the qualification hold

Keep the maximum setting selected. Start a bench timer when the carriage
latches and have it actuate the appliance's normal cancel control.
Measure the delay from the cancel command to carriage release in setup
runs. Send the command that far ahead of the midpoint of the selected
window. Measure the actual hold independently, using one calibrated
optical trace to timestamp the carriage entering and leaving its latched
position.

Let T be the tabulated deadline, t the measured hold and U the absolute
error bound on that duration. Include timebase error, timestamp resolution
and the uncertainty in detecting both carriage transitions. Accept the
timing only when the full interval [t − U, t + U] lies within [T − 0.10 s, T],
including the boundaries. For example, a 210.00 s hold at the 240 s
setting is too early for either grade, whatever the shade.
See the [reference timing check](../cold_start.py).

### Reference shade and pass criterion

This specification proposes a CIE L* reference for this load. A face is
darkest usable at a mean L* from 35 to 45 inclusive. Higher means grade
lighter and lower means grade too dark. Treat the band as the project
definition of the endpoint for this test.

Use a calibrated 45°/0° colorimeter with an 8 mm aperture, D65 illuminant
and 2° observer. Within five minutes of release, measure each face at the
center of the crumb and halfway from that center to the crust in each of
four directions (up, down, left and right). Grade each face by the
arithmetic mean of its five readings.

The operator selected 240 s, 12 settings and the 300 s watchdog ceiling.
[Operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169)

Before ratification, each claimed grade requires its own cold two-slice run
at the selected maximum. If the timing check fails, record the run and
repeat from cold. To pass, all four face means from a run that meets the
timing check must fall in the 35–45 band.

In the append-only appliance-bench result, record the grade, deadline,
toaster model, setting, bread and slice thickness, start temperatures and
measured hold for each run. For each endpoint run include the carriage
trace, timestamps, timing calibration, error budget U and timing verdict.
Keep the colorimeter identification and calibration, raw readings and four
face means with the run they came from.
No appliance result has been recorded. If the reference load fails, revisit
the range, D-001 setting map, D-004 watchdog and both target tables together.

GearLab measured medium-shade cycles of 2.0–3.3 minutes (120–198 s) in
its published comparison. Its method describes tests with plain white
sandwich bread at low, medium and high settings. The time chart covers
medium shade. It supports the proposed range for that part of the scale.
Cold-start results through the dark end of the reference load are still
needed to ratify 240 s. The PT8A2514A and PT8A2515 datasheets give selectable
intervals up to 600 s and 1,200 s. Those intervals describe the timer ICs.
The #39 ruling keeps the 240 s maximum and makes the reference-load result
a condition of ratification. These records establish no technical limit
that rules out 600 s under a revised range and watchdog design.

## Sources

- PT8A2514A datasheet — Diodes Inc.,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-12-07).
- PT8A2515 datasheet — Diodes Inc.,
  <https://www.diodes.com/assets/Datasheets/PT8A2515.pdf> (accessed
  2026-12-07).
- Broadchip [BCT5511 datasheet, Rev. 1.0](https://datasheet4u.com/pdf/1341639/BCT5511.pdf),
  pp. 1 and 3 (accessed 2026-12-29).
- Diodes [PT8A2511 datasheet](https://www.diodes.com/assets/Datasheets/PT8A2511.pdf),
  document 43094 Rev 3-4 (accessed 2026-12-07).
- TI [MSPM0C1104 datasheet and part status](https://www.ti.com/product/MSPM0C1104)
  and [TPL5010 datasheet and part status](https://www.ti.com/product/TPL5010)
  (accessed 2026-12-07).
- GearLab original toaster measurements ([medium-shade time chart](https://www.techgearlab.com/topics/kitchen/best-toaster)
  and [test method](https://www.techgearlab.com/topics/kitchen/best-toaster/how-we-test),
  accessed 2026-12-07).
- r/nicechips thread that started this repo —
  <https://www.reddit.com/r/nicechips/comments/mor0ze/diodespericom_pt8a2514a_toaster_controller_ic_all/>
  (linked from the README; accessed 2026-11-19).

## Verification

Link the append-only appliance-bench record here when it is available.
The cold-start procedure above defines the duration, readings and grading
required for the row 2 gate. Circuit evidence follows the verification
method for each row.
