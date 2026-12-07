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
reads the tap. The 10 kΩ-at-25 °C class is a common appliance-board
convention carried into this spec, not a value cited to a fetched primary
source; the datasheet-to-be names a specific part. Row 4 kept: compensation
only shortens — 0–50 % of the selected time at target, 0–25 % fallback —
never extends. The slope resistor is chosen at board build time by the
selection rule below; the chip guarantees the transfer is bounded and
monotonic, so the same board part always yields the same compensation.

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
percentage points of the selected time at every corner.

The divider draws board current even when the chip sleeps. At 5 V with
10 kΩ in each leg the tap is at half supply and the board draws 250 µA
through the divider. D-005 measures the chip and divider on separate
supply branches.

An open NTC leaves the tap at GND. A shorted NTC pulls it to VDD. Both
cross the window edges (≈ 15 % and ≈ 85 % of VDD). Either fault at start
permits a run with zero shortening. During hold, latch zero shortening
for the rest of that run and use the uncompensated deadline measured
from its original start. Sensor recovery takes effect at the next start.
Cancel, BOR, prior release and watchdog expiry all take priority (D-004).

Window-vs-cavity reconciliation: a hotter cavity lowers the NTC's
resistance and raises the tap, so the hot end of the compensation span
pushes toward the ≈ 85 % shorted-sensor edge — in exactly the condition
compensation exists to serve. The board therefore selects the slope
resistor by the divider rule: with tap fraction f = R_slope / (R_NTC +
R_slope) and the declared cavity span from its coldest compensated
temperature to its hottest, choosing
0.18 × R_NTC(cold end) < R_slope < 5.6 × R_NTC(hot end) keeps the tap
inside the window (0.15 < f < 0.85) at both ends of the span. Boards pick
inside those bounds for margin at both edges; the hot end is the binding
edge, since heating only raises the tap. The chip guarantees the window
edges and publishes this selection rule (repeated in the datasheet-to-be);
the ngspice sweep verifies the declared span's hot end stays clear of the
85 % edge.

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

## Verification

Row 4 expected values: cold, intermediate and hot taps (f = 0.30, 0.50,
0.70) give 240, 180 and 120 s for a 240 s setting, to within one tick in
cocotb. NTC behavioural model (beta-parameter) swept in ngspice across the `klt sim`
corner grid: tap voltage vs. cavity-temperature proxy, window edges,
compensation span and monotonicity; hot-end margin to the ≈ 85 % edge for
the declared cavity span under the slope-resistor selection rule. Fault
injection (open/short) in ngspice for the window edges, and in cocotb for
the fallback-to-selected-time behaviour and the span bounds.
