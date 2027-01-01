# D-005: Supply

Status: proposed

Covers target-table rows 1 (supply voltage), 10 (supply-loss behaviour) and
11 (standby current).

## Context

The pre-ratification table fixed 5 V ± 10 % and ≤ 100 µA standby (≤ 20 µA
stretch) but left the brown-out behaviour and the reasoning behind the rail
unstated — and the standby budget interacts with the oscillator choice
(D-001) and the driver's device class (D-003).

## Options considered

1. **5 V ± 10 % single rail** (pre-ratification value). Matches the
   appliance context: the low-voltage supply is an external board rail; the
   commercial comparison part runs 3.5–5.5 V, typ 5.0 V.
2. **3.3 V single rail.** The lower gate overdrive increases the output
   device width needed for the same sink current and VOL.
3. **Wide-range 3.0–5.5 V.** The stretch, not the target: wide-range biasing
   and a lower BOR window are unverified cost before the basic timer works.
4. **Dual rail** (5 V + 3.3 V). Two pins for power on an 8-pin part.

## Decision (kept, BOR added)

Row 1 kept: 5 V ± 10 % (4.5–5.5 V), fallback 5 V ± 5 % (a regulated rail
assumed), stretch 3.0–5.5 V single rail. The board must keep voltage at
pin 8 inside the selected operating range during hold, including load steps
and rail drop.

Row 11 budgets idle drain during the lever-up interval. The running state
powers the main clock, watchdog and their references and has no current
allocation in issue #1. Characterize running pin IDD separately across
the operating rail and temperature, recording the timer state, DRV load
and external coil and divider branch currents. Only the lever-up reading
is graded against row 11.

Row 11 keeps the ≤ 100 µA target, ≤ 250 µA fallback and ≤ 20 µA stretch.
All three apply to steady current entering the IC's VDD pin with the lever
up. Budget for the always-on POR/BOR supervisor, lever monitor including
the D-004 continuous-time dwell filter and release latch, retention and
all leakage. Gate both timing domains, including the dedicated watchdog
reference and regulator, the RSET excitation, trim sensing and NTC
readout in standby. The lever monitor and driver inhibit must operate
independently of those gated domains down to the 2.65 V design floor.
Include their readiness with both timing domains before energizing DRV.
The PT8A2514A publishes ≤ 500 µA running with unloaded outputs. It provides no equivalent lever-up figure.

Insert an ammeter only in the branch feeding pin 8. Tie GND to the return,
leave LEVER_N open on its internal pull-up, leave NC open, run the test
once with TEST open and once with TEST grounded. Both must meet the limit
and enter normal mode. The fallback profile adds a run with TEST strapped
to LEVER_N. Connect the set resistor from RSET to GND and keep DRV off
with its rated load on the board branch. With the strap fitted, include the
pull-up to pull-down current in pin IDD and require the D-006 high-level
margin on every sample used to check the fallback ≤ 250 µA limit. Feed the
top of the D-002 divider from the same supply upstream of the pin ammeter.
Connect its tap to NTC. After POR and after a completed run, wait for
standby to settle. Sweep supply, temperature, process, RSET and the NTC
tap including opens and shorts. Record pin IDD, divider-branch current
including input loading, and total board current.
With ideal input impedance the divider draws `VDD/(R_NTC + R_slope)`.
At 5 V and 10 kΩ per leg that contributes 250 µA, so a chip at the target
limit brings these two branches alone to 350 µA. The D-002 reference
divider (10 kΩ NTC at 25 °C, 3.90 kΩ slope) instead contributes nominally
360 µA at 5 V, or 460 µA with the IC at its target limit. Record its
temperature-dependent current separately from pin 8 IDD.

Row 10 requires a falling BOR trip of 2.65–2.75 V (nominal 2.70 V) and a
rising recovery trip of 2.85–2.95 V (nominal 2.90 V). Both intervals are
inclusive. On each die at each test condition, rising trip minus falling
trip must be at least 150 mV. For example, 2.75 V falling and 2.85 V rising
fail the hysteresis requirement even though both thresholds pass alone.
For a falling trip `F`, the same sample's hysteresis must land in
`[max(0.150 V, 2.85 V − F), 2.95 V − F]`. This is 200–300 mV at
2.65 V and 150–200 mV at 2.75 V. For example, 248 mV hysteresis allows
a falling trip no higher than 2.702 V.

Row 10's numerical limits are conditional on joint corner and Monte Carlo
qualification. The design must pass both trip windows and per-die
hysteresis on each sample. The sibling gf180-temp-por's rate-corrected
post-layout sweep found 169–216 mV across its own grid, broad enough that
some of that spread would miss the joint window here at 2.75 V falling.
If any sample fails, budget the reference, comparator offset and
hysteresis-feedback errors, trim the falling trip
and the hysteresis against the joint window, and rerun the campaign.
If trim cannot meet all three limits, return to this decision record
before adopting the window. Any change to the falling floor also requires
requalification of the D-004 watchdog and release path.
The 2.65 V falling limit sets the watchdog design floor. From 4.5 V down
to the actual falling trip the watchdog and release path still operate as
specified in D-004. Row 3 accuracy applies within the operating rail.
The 2.95 V recovery maximum leaves only 50 mV below the 3.0 V stretch minimum,
so a 50 mA load step at 3.0 V can re-trigger BOR. Row 10 gives no stretch
window, so the 3.0 V stretch of row 1 cannot be attempted until a second,
lower BOR window is added by a decision-record update. It is not
ratified with the target.
The row 10 levels hold under a stated envelope, not unconditionally: a
supply that falls through the trip at no more than 2.30 mV/µs and stays
below the falling trip for at least 30 µs. A faster or shorter dip is
outside the guarantee; the requirement there is only that DRV is never
asserted by a dip the monitor did not resolve, and that a dip which does
trip leaves the release latched. The envelope values are adopted from the
same-PDK sibling gf180-temp-por's ratified brownout clauses as a starting
point; the ramp-rate and dwell sweeps below measure this design and may
move them by a decision-record update, never silently. The sibling
documents dip-shaped threshold violations outside its monotonic-ramp
evidence. Its data cannot qualify this design. Require zero spurious
asserts above the rising trip in our Monte Carlo campaign, including dip
and recovery trajectories.
These are proposed design limits. On recovery the rising trip releases
BOR. DRV stays inhibited until reset is clear, trim is valid and the lever
completes the fresh high-then-low re-arm in D-004.

## Rejected alternatives

- Option 2 gives up driver gate overdrive. Qualifying the 3.0 V stretch
  likewise requires a sink-current and VOL sweep at the lower gate voltage.
- Option 3 as target: wide-range biasing is unverified cost; kept as stretch.
- Option 4: two power pins on an 8-pin part is a non-starter.

## Consistency with other groups

- D-003: the DRV release transient (coil rail plus clamp Vf), not the rail
  top alone, is what the driver device's absolute maximum must cover; that
  margin is verified in the corner grid (D-003), not assumed from the 6 V
  device class.
- D-001: oscillator and RSET-bias gating is what row 11's budget buys.
- D-004: row 10's behaviour is specified there; the threshold number is
  specified here, once.

## Sources

- PT8A2514A datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-11-19): recommended VCC 3.5–5.5 V (typ 5.0 V), ICC ≤ 500 µA while
  running, operating temperature 0–85 °C.
- gf180mcu PDK, <https://gf180mcu-pdk.readthedocs.io/en/latest/> (accessed
  2026-11-19): 3.3v/6v device families bound the rail choices.
- The GF180 5 V digital library includes 4.50 V slow, 5.00 V typical and
  5.50 V fast Liberty characterizations. These support the target digital
  supply choice. The degraded-band watchdog requires separate qualification.
  [7-track 5 V library](https://github.com/google/globalfoundries-pdk-libs-gf180mcu_fd_sc_mcu7t5v0/tree/43beb45e4d323a76239de436db2df6732e9a689b/liberty)
  (accessed 2026-12-07).
- [gf180-temp-por ratified brownout and hysteresis rows](https://github.com/2AMLogic/gf180-temp-por/blob/eab1664/spec/target-spec.md#por-brownout)
  (accessed 2026-12-07). The rate-corrected hysteresis results and the
  dip-shaped exception refer to that circuit and its ramp conditions.

## Verification

Supply grid (4.5–5.5 V, plus the fallback and stretch spans) across the
`klt sim` corner grid in ngspice: oscillator period, driver sink current,
IDD. In ngspice use falling and rising supply ramps across the MOS,
resistor and MIM corners, −10 °C to +85 °C and mismatch. Sweep ramp
rates from below to above 2.30 mV/µs and dip dwell from below to above 30 µs, and include plateaus bracketing each trip, to locate the envelope edges. Record both trip voltages
and their difference for each sample, and enforce all three limits above.
Row 10 (both BOR trips and per-die hysteresis) and row 11 (pin IDD on the
standby test grid) are statistical: run a Monte Carlo campaign with
mismatch in addition to the corner grid. Report paired BOR trips and
their hysteresis against the joint window, flagging any failing sample.
Report pin IDD separately against the row 11 limits.
With the main clock stopped, check that falling BOR commands DRV off.
In cocotb drive the measured reset events for a BOR dip and complete power
loss. Keep the lever low through supply recovery and trim reload, verify
DRV remains off, then verify that a qualified high followed by a new
qualified low with valid RSET allows a start.
