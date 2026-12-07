# D-002: Temperature input

Status: proposed

Covers target-table row 4 (temperature compensation).

## Context

A toaster that is already hot browns faster; the chip must shorten the
timing when the interior is preheated. The pre-ratification table fixed the
shape — time shortened from an external NTC input, slope set by one
resistor — but not how one resistor sets the slope while the NTC and the
resistor share a pin budget the 8-pin target (row 12) already fully spends.

## Options considered

1. **Dedicated compensation pin pair** (NTC and slope resistor each on a
   pin). Spends two pins; the 8-pin target cannot afford it (D-006).
2. **Divider on one pin**: the NTC goes from VDD to the NTC pin, the slope
   resistor goes from the NTC pin to GND; the pin voltage is the divider
   tap. The slope resistor's value sets the divider ratio — i.e. how
   strongly the NTC's resistance change moves the tap, which is the
   compensation strength — with one resistor on one pin.
3. **On-chip temperature sensor** (parasitic-device based). Measures the
   chip, not the toaster cavity; the preheated-cavity information is lost.

## Decision (kept, wiring made explicit)

Option 2. NTC pin 4: an NTC of the 10 kΩ-at-25 °C class from VDD to pin 4,
and a board slope resistor from pin 4 to GND. An internal window comparator
flags the tap as healthy or faulted, and a 10-bit ratiometric converter
reads its magnitude (below). The reference circuit below specifies the thermistor and
slope resistor for verification. Row 4 keeps the 0–50 % target cut and
0–25 % fallback cut. The board selects the slope resistor; the chip
bounds the cut and makes it monotonic in the tap fraction.

Compensation law (linear in the tap). Let f be the tap voltage divided by
VDD, sampled once when a start qualifies (after the 10 ms low
qualification and RSET decode) and latched for the run. Healthy readings
during hold are ignored; only a fault changes the run (below). With
f_lo = 0.30, f_hi = 0.70 and a maximum cut of R_max (0.50 at target, 0.25
at fallback):

    x = clamp((f − f_lo) / (f_hi − f_lo), 0, 1)
    reduction = R_max × x
    compensated count = floor(selected count × (1 − reduction))

The cut is linear in f, not quadratic, and has no table. It is monotonic
in cavity temperature because heating raises f. Expected results at target
for a 240 s setting: f ≤ 0.30 (cold) 240 s; f = 0.50 (intermediate) 180 s;
f ≥ 0.70 (hot) 120 s. At fallback with a 180 s setting: 180 s, 157.5 s and
135 s. A reading between a window edge (0.15 or 0.85) and f_lo or f_hi is
healthy and takes the clamped end value. The thresholds are nominal;
ngspice records the comparator error, and the cut must stay within ±2
percentage points of the selected time at every corner. So the cold
240 s figure is nominal: a unit at the cold end may cut up to 2 points,
and D-007 qualifies the combined lower bound (223.44 s at target
accuracy), not 240 s.

The divider draws board current even when the chip sleeps. At 5 V with
10 kΩ in each leg the tap is at half supply and the board draws 250 µA
through the divider. The D-002 reference divider below (10 kΩ NTC at 25 °C,
3.90 kΩ slope) draws 360 µA instead; D-005 uses that figure. D-005 measures the chip and divider on separate
supply branches.

An open NTC leaves the tap at GND. A shorted NTC pulls it to VDD. Both
cross the window edges (≈ 15 % and ≈ 85 % of VDD). Either fault at start
permits a run with zero shortening. During hold, latch zero shortening
for the rest of that run and use the uncompensated deadline measured
from its original start. Sensor recovery takes effect at the next start.
Cancel, BOR, prior release and watchdog expiry all take priority (D-004).

### Reading the tap magnitude

The window comparator (thresholds 0.15 and 0.85 VDD) only says healthy or
faulted: 0.30, 0.50 and 0.70 VDD all read "in window" yet need 240, 180 and
120 s, so it cannot set the deadline. The magnitude comes from a converter:

- **Converter.** The NTC and RSET taps share one 10-bit successive-approximation
  converter with a resistor ladder referenced to VDD (D-001, D-006).
  Its ideal code is `k = clamp(floor(1024 × f + 0.5), 0, 1023)`.
  One LSB is 1/1024 of VDD. The NTC law uses the raw code and its error
  budget below includes converter offset. Only the RSET decoder applies
  the stored offset correction to meet D-001's tighter transfer requirement.
- **When.** One conversion after the 10 ms low qualification and the RSET
  decode, with at least 1 ms of settling for the source impedance
  (slope resistor in parallel with the NTC, up to 20 kΩ), then
  latched for the run. A code at the end of the window is clamped
  by the law above. The window comparator result is latched with it.
- **Arithmetic.** Substituting `f = k/1024` into the law gives
  `u = clamp(5k − 1536, 0, 2048)`. The cut is exactly `u/4096` at target
  and `u/8192` at fallback. Round down once, at the final tick count.
- **Error budget.** The cut error is `R_max × Δf / (f_hi − f_lo)`, which is
  1.25 × Δf at target. The ±2 point limit therefore allows Δf = ±1.6
  percentage points of VDD at target (±3.2 at fallback). Across the healthy
  window, half an LSB costs ≤0.05 point of VDD. Allow ±0.8 for converter
  offset and nonlinearity, ±0.2 for ladder and reference ratio drift, and
  ±0.2 for input loading and leakage. The sum is 1.25 points of VDD, or
  1.5625 points of cut at target, before the final rounding of less than
  one tick. These are NTC-channel allocations for verification. They are not
independent of D-001: the converter is shared, so its nonlinearity (INL)
must meet the tighter RSET limit, and the stored offset trim removes offset
only, not INL. The ±0.8 point NTC allowance for offset and nonlinearity is
therefore a ceiling that is met only if the converter's INL stays within
D-001's ±0.0005 VDD residual (0.05 point); the NTC budget is derived from
that limit, and a converter whose offset-trimmed INL exceeds it fails row 2
regardless of this allowance. Verification measures INL once, against the
tighter limit.

The test path matches this: the cocotb bench no longer injects a decoded
fraction at the chip boundary. It drives the tap as a real-valued voltage
ratio into a behavioural model of the converter, ladder and comparator, so
the whole voltage-to-count path runs. In ngspice the converter transfer is
measured at each chip corner, supply and temperature, with the loaded
divider and input leakage, and the measured code error table is replayed in
cocotb as that model's corner. The ±2 point limit is checked on the output
time, not on the code.

### Reference circuit and temperature span

Connect a Vishay `NTCLE100E3103GB0` (10 kΩ at 25 °C, ±2 % R25,
B25/85 = 3977 K ±0.75 %) from board VDD to pin 4 and a 3.90 kΩ ±1 %
slope resistor from pin 4 to GND. The resistor tolerance includes drift
over the test span. Use thermistor body temperatures of 25 °C (cold),
45 °C (intermediate) and 75 °C (hot). These are reference sensor
conditions for qualification. The appliance must place the sensor where
its body stays in that span for this circuit’s compensated starts.

Compute `f = R_slope / (R_NTC + R_slope)` using Vishay’s resistance table.
For each temperature, bound `R_NTC` by multiplying its nominal value by
`(1 ± 0.02)` and `(1 ± d_B)`, with `d_B` the tabulated resistance deviation
due to B tolerance. The lowest tap uses the lowest slope resistor and
highest NTC resistance. The highest tap uses the opposite extremes. The
times below apply the continuous target law and round the count down at
8192 Hz for a 240 s setting. They isolate component tolerance at fixed
sensor temperature. The verification below compares the digitized result
with these reference values.

| Sensor temperature | Nominal R_NTC | d_B | Nominal f (min–max) | Tap at 5.0 V, nominal (min–max) | Time, nominal (min–max) | Worst margin above 0.15 / below 0.85 (fraction of VDD) |
|---|---:|---:|---:|---:|---:|---:|
| 25 °C | 10,000 Ω | 0.00 % | 0.2806 (0.2746–0.2867) | 1.403 V (1.373–1.434 V) | 240 s (240–240 s) | 0.1246 / 0.5633 |
| 45 °C | 4,372 Ω | 0.63 % | 0.4715 (0.4625–0.4806) | 2.357 V (2.312–2.403 V) | 188.56 s (185.83–191.26 s) | 0.3125 / 0.3694 |
| 75 °C | 1,481 Ω | 1.44 % | 0.7248 (0.7159–0.7336) | 3.624 V (3.579–3.668 V) | 120 s (120–120 s) | 0.5659 / 0.1164 |

The tap rises monotonically, so the cold lower margin and the hot upper
margin bound the whole span. For another sensor span, a slope resistor
between `(0.15/0.85) × R_NTC,cold` and `(0.85/0.15) × R_NTC,hot`
keeps the nominal tap inside the nominal fault window. Use the highest
cold NTC resistance and lowest hot NTC resistance to evaluate the available
window, including the slope resistor tolerance and actual chip trip levels.
For the reference circuit the chip corner sweep must retain positive margin
at both actual fault thresholds with input loading modelled. The reference
endpoints exercise the full nominal compensation span even with component
tolerances. Board standby current at 25 °C for this divider is in D-005.

## Rejected alternatives

- Option 1: two pins is outside the 8-pin budget; the slope resistor is a
  calibration, not an interface — it does not need its own pin.
- Option 3: measures the wrong temperature; a chip-level sensor cannot see a
  preheated toaster cavity.

## Consistency with other groups

- Row 9 (D-004): a compensation fault can only fall back to the selected
  time, never extend it, so the max-time limit is unaffected.
- Row 12 (D-006): one pin for the whole feature; the pin list holds.

## Sources

- PT8A2514A datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-11-19): its typical application circuit includes an external NTC
  (NTC1 with R11 = 27 kΩ, marked as adjusted) in the resistor network
  feeding the oscillator — circuit-level evidence that a board NTC carries
  the cavity-temperature information into the timing path (D-007); it is
  not a divider-tap precedent for option 2's window-comparator readout.

- Vishay NTCLE100E3 datasheet, [document 29049, electrical data, tolerance
  method and 3977 K resistance table](https://www.vishay.com/docs/29049/ntcle100.pdf)
  (accessed 2026-12-07). Suffix `G` specifies ±2 % R25. The 10 kΩ column
  supplies the nominal resistances and the B-tolerance deviations above.

## Verification

In cocotb apply tap voltage ratios 0.30, 0.50 and 0.70 as real values
through the ideal 10-bit transfer at the qualified start. For 240 s target
and 180 s fallback selections, check 240/180/120 s and 180/157.5/135 s,
respectively, to within one tick. Also
apply the nominal fractions and tolerance endpoints from the reference
table. Check the count exactly against the integer law for the returned
code. Compare the resulting cut to the continuous law at the applied
fraction within ±2 percentage points, including when replaying measured
corner codes. Verify that a healthy change during hold leaves the latched
count intact.

In ngspice with `klt sim`, model the vendor R/T table, component tolerance,
input loading and comparator drift over the supply and chip corner grid.
Sweep 25–75 °C sensor temperature independently of chip temperature. Check
both endpoint margins against the measured thresholds, monotonic shortening
and cut error within ±2 percentage points of selected time at every corner.
Measure converter transfer (offset, nonlinearity, source-impedance and
supply sensitivity) and check it against the ±1.25 point NTC input budget.
Run a Monte Carlo campaign (mismatch and component tolerance, per the row 4
statistical classification) over the converter transfer and the cut error
at the supply limits, and report the spread against the ±2 point limit.
Test open and short at both supply limits and across the chip corners.
In cocotb inject both faults before start and during a shortened run.
Verify that the full selected time is measured from the original start
and that recovery or a fault after release cannot reassert hold.
