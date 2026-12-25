# D-004: Cancel and fault behaviour

Status: proposed

Covers target-table rows 6 (cancel input), 7 (power-on state), 8 (NTC fault
behaviour), 9 (max-time limit) and 10 (supply-loss behaviour).

## Context

The pre-ratification table had one fault-flavoured row (cancel within 50 ms)
and left the rest of the safety picture unstated. Ratification requires the
full picture: power-on state, open/shorted-NTC behaviour, a maximum-time
limit that releases regardless of the timing core, and behaviour at supply
loss. This record fixes those semantics; these rows are the safety
invariants of the part and carry a single required value each.

## Options considered

1. **Separate cancel pin and separate lever-latch pin.** Two pins; the 8-pin
   budget (row 12) is already fully allocated (D-006).
2. **Lever input doubles as cancel** — down = valid start and hold; up =
   cancel. On a mechanical pop-up toaster the lever coming up IS the cancel
   gesture; a separate pin buys nothing at this architecture level.
3. **Button-matrix cancel** (comparison-part style). Rejected with the
   button modes: excluded until the basic timer is verified (CLAUDE.md).

## Decision (kept, safety semantics added)

Choose option 2. LEVER_N (pin 5) has an internal pull-up. A stable low
for 10 ms plus a valid RSET decode qualifies a start. A return to high
cancels. Use a Schmitt input and an independent release path that operates
with the main oscillator stopped. At target, qualify high after 5 ms
continuously above VIH. A shorter pulse can bounce and restarts the filter.
Budget another 5 ms for threshold, filter tolerance, synchronization and
driver turn-off. Measure the full 50 ms from the leading VIH crossing
of the qualifying high, including the qualification interval.

| Profile | From LEVER_N crossing to switch off, including debounce | From switch off to winding current ≤ 0.10 mA | Total |
|---|---:|---:|---:|
| Target | ≤ 10 ms | ≤ 40 ms | ≤ 50 ms |
| Fallback | ≤ 10 ms | ≤ 90 ms | ≤ 100 ms |
| Stretch | ≤ 2 ms (1 ms high qualification) | ≤ 8 ms | ≤ 10 ms |

D-003 defines the coil, clamp and measurement. Once released, the hold
latches off. Re-arm on a qualified high followed by a new qualified low,
so bounce or a lever held down after timeout cannot restart the timer.
BOR overrides the filter and immediately commands the driver off.

Time bases for the release path. The 5 ms qualification and the 10 ms
switch-off bound are timed by the main clock while it runs. No timer survives
both oscillators stopping, so the degraded release names none: with the main
oscillator and the watchdog both stopped, the first VIH crossing of the
Schmitt input sets an unclocked, level-sensitive release latch that turns the
driver off directly, with no qualification interval. Bounce can therefore
only release, never hold, and the latch stays set until the fresh re-arm
above. The 10 ms bound in the table then reduces to Schmitt, latch and
driver delay (verified in ngspice at 4.5 V and −10 °C, and across the
degraded supply band). The same unqualified path serves the lever-up
standby entry (D-005), where both oscillators are gated off by design.

For the D-006 fallback strap, power up with the lever released and TEST
connected to LEVER_N. Verify normal-mode entry, driver off and a qualified
lever high after POR. Press the lever with a valid RSET and verify that
the winding energizes. Stop the main clock during hold and open the lever
contact. Let the connected pulls, leakage and capacitance determine the
voltage rise. Require a rising trip crossing followed by at least 5 ms
continuously above the trip. Measure the time from contact opening to
the crossing. Apply the fallback profile to the leading crossing of the
qualifying high. The switch must turn off within 10 ms and the D-003
winding current must fall to ≤ 0.10 mA within 100 ms of that crossing.
Verify that the hold stays released with the lever up and the controller
stays in normal mode.

Safety invariants, one per pre-ratification gap:

- **Power-on (row 7):** hold-down released until calibration is loaded,
  a qualified high has been seen, a new qualified low follows and RSET is
  decoded. A lever already low at power-up does not start: after POR the
  chip is in the latched-off state of the cancel rule above and needs the
  same re-arm. A cold power-up and a recovery from brown-out follow one
  rule, so the chip never has to tell them apart. Example: hold LEVER_N
  low, cycle VDD 5 V → 0 V → 5 V; DRV stays off after calibration reloads
  and the 10 ms low qualifies, and energizes only after the lever is
  released for 5 ms and pressed again (low for 10 ms with valid RSET). An
  open NTC starts at the selected time. A shorted NTC starts at maximum
  cut, the same as hot over-range (D-002). The comparison part also keeps
  its output off at power-on: "Power on reset
  circuit ... will reset all the logic circuit and the timer; it will clear
  all output pins when power on."
- **NTC fault (row 8):** a low-side open sets the deadline to the original
  start plus the selected time unless a high-side event has latched. A
  high-side event, from a short or a hot tap above the upper trip, latches
  maximum cut. Use the earlier of the current deadline and the maximum-cut
  deadline measured from the original start. If it has already elapsed,
  release immediately. The watchdog keeps its original deadline.
  Recovery and a later open cannot undo maximum cut in that run. A sensor
  event after release cannot reassert hold. Re-evaluate at the next valid
  start (D-002).
- **Reference loss (row 9):** the watchdog's bias and regulated local rail
  come from the same bandgap core as the main clock, so the oscillator is
  independent of the main counter and clock but **not** of that core. The core
  is declared a common-cause element and handled by release, not by a
  second reference. A power-good monitor on the core output and the
  regulated local rail commands the driver off through the independent
  release path (the same path as cancel, which works with both oscillators
  stopped and is unclocked, see "Time bases for the release path") whenever either leaves its window.
  The monitor's own reference is **not** the bandgap: it compares the core
  output and the local rail against fixed fractions of VDD from a
  resistor-ratio divider, so the bandgap cannot be both the thing watched and
  the yardstick. Its trip levels are therefore ratiometric to VDD and are
  swept against the 4.5–5.5 V range and down to the 2.65 V floor in
  verification. Each side of the monitor window has its own ceiling and
  action. **Outside the window** (core output or local rail beyond a
  power-good level): the driver is commanded off through the release path and
  zero coil current is reached within the row 6 cancel bound plus the D-003
  decay time; the hold stays released until a fresh re-arm. **Inside the
  window**: no release and no power-good event exists. Drift of the core there
  moves the watchdog and main clock together and is not detected, so the
  ceiling carries the full row 3 / D-004 timing error, not an independent one.
  Row 9's ceiling is a bound on counter and clock failure, not on bandgap
  drift. A reference failure that leaves the window therefore releases the
  coil instead of holding it with no ceiling. Verification: cocotb injects a
  power-good loss at every point of a run (before start, early, past the
  earliest watchdog trip) and passes only if the driver is off within the
  bound above and stays off. ngspice drifts the core to each monitor window
  edge over corners, with the monitor's trip levels swept. Pass criterion
  outside the window: release within the bound above. Pass criterion at the
  window edge, inside it: the clock error there is no more than the 5 %
  watchdog budget, so earliest inhibit and latest release stay inside the
  table below. If the edge error is larger, the window is narrowed by a
  decision-record update.
- **Max-time limit (row 9):** any hold ends by 1.25 × the maximum settable
  time — 300 s at the target range, per the [operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169) — regardless of timing-core state,
  including a stalled clock or corrupted count. Arm a separate relaxation
  oscillator, counter and latched driver inhibit at the start of hold. Use
  a separate bias, timing capacitor and factory trim referenced to tester
  time. RSET, the main clock, counter writes and NTC events cannot reload
  or gate the watchdog. The comparison part ships an analogous
  monitor ("Relay output disable without external oscillator").
- **Supply loss (row 10):** hold released when BOR asserts. D-005 requires
  2.65–2.75 V falling, 2.85–2.95 V rising and ≥ 150 mV hysteresis per die,
  and guarantees assertion only for a fall at ≤ 2.30 mV/µs that stays below
  the falling trip for ≥ 30 µs (a qualifying dip). The raw voltage crossing is
  not the requirement: a shorter or faster dip the monitor does not resolve
  is unrecognized, asserts nothing, leaves state unchanged, and DRV is never
  asserted by it. A qualifying dip releases immediately and latches the
  release. The released state persists until a valid start. With the supply gone the low-side driver is off and the coil
  de-energizes — release is the unpowered state, not an active drive.
  Whether VDD dips below BOR and recovers with state preserved or is lost
  entirely, the hold stays released through recovery and the next start
  needs a qualified high then a new qualified low, with the lever held
  down through the whole event changing nothing.

### Watchdog trip window

Use a 1024 Hz nominal watchdog clock and a 19-bit counter. The target
and fallback trip at 286,720 ticks and the stretch at 358,400 ticks.
The ±5 % elapsed-time allowance from hold assertion to watchdog inhibit
includes 1 % for period error after trim at 5 V and 25 °C, 3.8 % for the combined
change across voltage and temperature with that code, and 0.2 % for
startup, count phase and propagation. All three use nominal trip time as
the denominator. Verify the watchdog logic as well as its oscillator at
the lowest pre-BOR supply.
Reserve a further 0.10 s from inhibit through driver turn-off to zero
winding current. The following limits apply at −10 to +85 °C and from
5.5 V down to the actual falling BOR threshold on each die. Qualify the
watchdog and its inhibit path to the 2.65 V design floor from D-005.

| Range and ceiling | Longest normal time at +5 % (+10 % fallback accuracy) | Nominal trip | Earliest–latest inhibit | Latest physical release |
|---|---:|---:|---:|---:|
| Target, 240 s maximum, 300 s ceiling | 252 s (264 s) | 280 s | 266–294 s | 294.10 s |
| Fallback, 180 s maximum, fixed 300 s ceiling | 189 s (198 s) | 280 s | 266–294 s | 294.10 s |
| Stretch, 300 s maximum, 375 s ceiling | 315 s (330 s) | 350 s | 332.5–367.5 s | 367.60 s |

Thus an uncompensated slow run finishes before the earliest watchdog
trip. Select the 375 s ceiling together with the 300 s stretch range.

#### Basis for the 3.8 % and the fallback gap

The 3.8 % combined allowance is unchanged. Only its split moved: temperature
2.77 % and supply 1.03 % (it was 2.63 % and 1.17 %), so the trip window and the
table above stand. The split is a D-001 correction, not a relaxation. The
earliest-trip and longest-normal-hold figures in the table depend only on the
5.0 % total, so the 2.0 s gap is unchanged.

The watchdog oscillator uses its own copy of the D-001 sloped-tap bias,
so its temperature term is the D-001 itemization: 2.77 % over −10…+85 °C
after a 25 °C trim (film-to-bias ratio 1.42 % with the film's quadratic
coefficient included, resistor terminals 0.10 %, MIM 0.23 %, sloped-tap
error 0.60 %, ramp swing and switching delay 0.42 %). Apply the same
terminal sizing requirement and run D-001's independent `c_tc1` sweep
through the 37.6 ppm/K stress point on the watchdog. At wafer probe
select its capacitor and measure charge between the same two ramp voltages at each
temperature, at both forced currents. Relative to 25 °C, the drift magnitude
including uncertainty must fit 0.23 % at 85 °C and 0.14 % at −10 °C.
Apply D-001's swing and delay check using the watchdog's waveforms and
nominal period. Restore its normal bias and verify the 2.77 % total on
this clock with its own trim frozen. That leaves 1.03 % for supply across 5.5 V
down to the 2.65 V design floor, a 2:1 span. The sibling gf180-rcosc
measured −2.07 % / +1.17 % for ±10 % of VDD, about 3.2 % per 20 % of
rail ([budget](https://github.com/2AMLogic/gf180-rcosc/blob/fbee4fc3/README.md#L92-L95)).
An unregulated oscillator would exceed 1.03 % several-fold over this
span, so the oscillator and counter run from a local rail regulated from
the bandgap core, with its setpoint below 2.65 V minus the regulator's
dropout so it stays in regulation to the floor. The 1.03 % is the line
regulation residual and an unmeasured allocation. The ngspice sweep to
2.65 V verifies it, together with the logic at that supply.

The 2 s gap is not an allocation. At fallback accuracy (±10 %) the
longest valid 240 s run ends at 264 s and the earliest inhibit is
280 × (1 − 0.05) = 266 s, a gap of 2.0 s (0.71 % of nominal trip). It
exists only if the watchdog closes at its 5.0 % budget and the main clock
at ±10 %; neither has margin to give. Condition for shipping fallback
accuracy: the simulated worst-case earliest inhibit minus 1.10 × the
selected maximum time is at least 2 s. If the watchdog's measured
worst case is a_w, the main accuracy permitted at fallback is
(280 × (1 − a_w) − 2)/240 − 1. Ship ±10 % only if that value is at
least 10 %; otherwise the fallback accuracy tightens to it. At the stretch, 315 s (330 s fallback) against 332.5 s leaves 2.5 s
under the same condition.
In the degraded band below 4.5 V the main timer may miss its accuracy
target. The watchdog must still meet both limits as VDD sags, dwells or
recovers above BOR. A qualifying dip (D-005 envelope) below BOR releases the hold immediately
through the supply-loss path; a short or fast dip outside the envelope is not guaranteed to. Recovery alone cannot restart that hold.

## Rejected alternatives

- Option 1: spends a pin the budget does not have; the mechanical lever is
  already the user's cancel gesture.
- Option 3: button-driven control is out of scope until the basic timer, the
  temperature input and the hold-down driver are verified.

## Consistency with other groups

- The watchdog trim is fixed per die. Verify its trip window with the
  main timing core stopped and with both clocks at opposing extremes.
- Row 10's threshold lives in D-005 (supply) so BOR and POR thresholds are
  specified once; this record owns the behaviour, D-005 owns the number.

## Sources

- PT8A2514A datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-11-19): POR clearing all outputs at power-on; "Relay output disable
  without external oscillator" (their fault monitor); "when timer is out,
  it will pull down Defrost, Reheat pins to release relay".

## Verification

In cocotb cover power-up with the lever low and NTC valid/open/short
(row 7: DRV stays off until a qualified high and new qualified low), a
BOR dip and a full supply loss with the lever held down throughout (row
10: DRV stays off after recovery and calibration reload, and starts only
after the re-arm),
open, short and hot over-range during and after a shortened run, including
a high-side event after the maximum-cut deadline and a later open.
Exercise lever bounce around both dwell times and cancel with a stalled
main clock. Combine the worst logic delay with the D-003 ngspice
winding-current waveform. Corrupt
and stall the main counter at both ends of the watchdog window. In ngspice
sweep the independent oscillator with fixed per-die trim over MOS, resistor
and MIM corners, temperature and mismatch. Use each sample’s measured
falling trip from the D-005 sweep. Exercise VDD sags, dwells just above
that trip and recovery without crossing it, then check earliest inhibit
and latest coil release. Include the 2.65 V design floor when qualifying
the watchdog path independently of BOR. With BOR connected, exercise a
qualifying dip (2 mV/µs fall, 30 µs below the falling trip) and recovery past
the corresponding rising trip: pass only if BOR releases the hold and a fresh
lever high then low is required to re-arm. Also exercise a 10 µs dip at
2 mV/µs: pass if either BOR asserts and latches the release, or it does not
assert and the hold and all state are unchanged. DRV must not be newly
asserted in either case.
