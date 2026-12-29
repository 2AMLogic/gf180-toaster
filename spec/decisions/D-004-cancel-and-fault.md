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
cancels. Use a Schmitt input and a resettable continuous-time high-dwell
filter in the always-on lever monitor, such as a capacitor ramp with a
comparator and an active reset on low. Power this path and the final
driver inhibit from the VDD-fed supervisor domain (D-005). Neither the
main nor watchdog oscillator, reference, local rail or counter may be
needed to qualify high or set the inhibit. There is one cancel path for
normal operation, a slow or stopped main clock, a stopped watchdog clock,
both clocks stopped, and standby with both clocks gated.

Start a fresh dwell at the Schmitt rising trip (VIH). A recognized
Schmitt low before qualification resets the dwell so successive short
highs cannot accumulate. For target and fallback, reject high pulses
shorter than 5 ms and guarantee qualification by 8 ms of continuous
Schmitt high. The stretch uses 1–1.5 ms. A pulse in the tolerance window
may qualify and release or reset the filter. The upper bound includes
input and filter delay across corners. After qualification, the filter
sets the release latch asynchronously. Measure time from the leading
rising trip of the qualifying high, including debounce and switch-off.

| Profile | Rising trip to qualified high | Qualification to switch off | Rising trip to switch off | Switch off to winding current ≤ 0.10 mA | Total |
|---|---:|---:|---:|---:|---:|
| Target | 5–8 ms | ≤ 2 ms | ≤ 10 ms | ≤ 40 ms | ≤ 50 ms |
| Fallback | 5–8 ms | ≤ 2 ms | ≤ 10 ms | ≤ 90 ms | ≤ 100 ms |
| Stretch | 1–1.5 ms | ≤ 0.5 ms | ≤ 2 ms | ≤ 8 ms | ≤ 10 ms |

D-003 defines the coil, clamp and measurement. These elapsed-time limits
apply while power-good is valid, over the operating rail and the degraded
band down to falling BOR (qualify the path at the 2.65 V design floor),
over −10 to +85 °C and across process and mismatch. For example, a 512 Hz
main clock would take about 80 ms to count the nominal 8192 Hz clock's
5 ms dwell. The independent filter must still command switch-off within
10 ms at target or fallback, even with the watchdog running normally.

The release latch has set priority over every start or hold command and
directly inhibits the driver without either clock. A qualified high that
sets it may also supply the high phase of re-arm. Clearing the inhibit
requires a subsequent new low qualified for 10 ms of elapsed time, valid
RSET and trim, both domains ready and the watchdog armed. Qualify the
low dwell in the lever monitor too, resetting it on a recognized high.
A sub-qualification bounce, clock recovery or a stale hold command cannot
clear the latch. Discard any old start request on release. In standby a
new low can wake the gated domains while the inhibit stays set. Only the
freshly qualified low can authorize a start when all domains are ready.
BOR, invalid lever monitor supply or loss of either timing domain's ready
signal during hold bypasses the filter, commands the driver off directly
and invalidates any partial re-arm. After recovery the high and subsequent
low must qualify anew. Include readiness of the always-on lever monitor
in the driver enable conditions.

For the D-006 fallback strap, power up with the lever released and TEST
connected to LEVER_N. Verify normal-mode entry, driver off and a qualified
lever high after POR. Press the lever with a valid RSET and verify that
the winding energizes. Stop the main clock during hold and open the lever
contact. Repeat with a supply sag from a valid operating voltage, opening
the contact during the fall and during dwells at 2.80 V and just above each
sample's falling BOR. Use D-006's connected pulls and leakage, with shared
node capacitance. When power-good stays valid, require a rising trip
crossing and at least 8 ms continuously high. Record the time from contact
opening to that crossing. Measure switch-off within 10 ms and D-003 winding
current ≤ 0.10 mA within 100 ms from the leading crossing. Run a separate
case where power-good drops before lever qualification and verify that the
monitor commands an earlier latched release, using the applicable monitor
trip to measure the release. Check that the hold cannot reassert on supply
or clock recovery and that the controller stays in normal mode.

Safety invariants, one per pre-ratification gap:

- **Power-on (row 7):** hold-down released until calibration is loaded,
  a qualified high has been seen, a new qualified low follows and RSET is
  decoded. A lever already low at power-up does not start: after POR the
  chip is in the latched-off state of the cancel rule above and needs the
  same re-arm. A cold power-up and a recovery from brown-out follow one
  rule, so the chip never has to tell them apart. Example: hold LEVER_N
  low, cycle VDD 5 V → 0 V → 5 V; DRV stays off after calibration reloads
  and the 10 ms low qualifies, and energizes only after the lever is
  released for at least 8 ms at target or fallback and pressed again (low
  for 10 ms and valid RSET). An open NTC starts at the selected time.
  A shorted NTC starts at maximum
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
- **Reference loss (row 9).** Power the watchdog directly from VDD with its own
  bandgap reference, startup circuit, bias and local regulator. Its ramp
  thresholds, charging current, counter supply and inhibit path must
  keep working if the main bandgap output or main local
  rail drifts, collapses or fails to start. Both domains share the package
  supply and ground and must qualify at the same die temperature and
  process corner. Use absolute reference voltages throughout the watchdog
  timing path over 5.5 V down to each die's falling BOR.

  Use the watchdog reference to monitor the main core output and main
  local rail against thresholds in volts. Loss of power-good sets the
  unclocked release latch even with both clocks stopped. Keep DRV off
  until both domains are ready and the watchdog is armed. Loss of either
  domain’s ready signal during hold must deassert the driver enable even
  if its local rail collapses. For a monitored voltage crossing its trip
  during hold, apply the row 6 bound from the crossing to winding current
  ≤ 0.10 mA, including detection, turn-off and decay. Latch off until a
  fresh start. Within the monitor window the watchdog enforces the same
  original-start deadline even if the main clock runs slow. The width of
  that window therefore does not set the maximum hold time.
- **Max-time limit (row 9):** any hold ends by 1.25 × the maximum settable
  time — 300 s at the target range — regardless of timing-core state,
  including a stalled clock or corrupted count. Arm a separate relaxation
  oscillator, counter and latched driver inhibit at the start of hold. Use
  its own timing capacitor and factory trim referenced to tester time.
  RSET, the main clock, counter writes and NTC events cannot reload or
  gate the watchdog. The comparison part ships an analogous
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

Use a 1024 Hz nominal watchdog clock and a 19-bit counter. The compare
counts below are elapsed watchdog ticks from hold assertion.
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

| Range and ceiling | Longest normal time at +5 % (+10 % fallback accuracy) | Compare count (ticks) | Nominal trip | Earliest–latest inhibit | Latest physical release |
|---|---:|---:|---:|---:|---:|
| Target, 240 s maximum, 300 s ceiling | 252 s (264 s) | 286,720 | 280 s | 266–294 s | 294.10 s |
| Fallback, 180 s maximum, fixed 300 s ceiling | 189 s (198 s) | 286,720 | 280 s | 266–294 s | 294.10 s |
| Stretch, 300 s maximum, 375 s ceiling | 315 s (330 s) | 358,400 | 350 s | 332.5–367.5 s | 367.60 s |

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
span. Power the watchdog oscillator and counter from its own regulator and
absolute reference described above. Set the local rail below 2.65 V minus
worst-case dropout, and qualify reference startup and line regulation to
that floor with the main reference disabled. The 1.03 % is the line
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
Exercise lever bounce around the high and low qualification limits.
Corrupt and stall the main counter at both ends of the watchdog window.

**Cancel independence regression (row 6).** Start a valid hold and keep
power-good asserted and the main terminal count suppressed. Lift LEVER_N
well before the watchdog deadline with (1) both clocks nominal,
(2) main clock at 512 Hz and watchdog nominal, (3) main clock stopped and
watchdog nominal, (4) watchdog stopped and main clock nominal, and (5) both
clocks stopped. Keep the other release sources inactive during the cancel
test so they cannot hide a missed deadline.

In ngspice exercise these five cases and measure the Schmitt trip,
qualification, switch-off and D-003 winding-current decay on the same
corner, including reference and clamp tolerances, temperature and
mismatch. Qualify the path at both operating supply extremes and down
to the 2.65 V design floor. Require the same qualification window,
switch-off by 10 ms (2 ms stretch) and winding current ≤ 0.10 mA by the
row 6 profile limit in every case, measured from the leading rising trip.
Inject repeated high pulses
shorter than the minimum dwell, with recognized Schmitt lows between
them, followed by a sustained high. A train of short pulses must not
qualify, and the sustained high must meet the full elapsed-time profile.
Exercise pulses inside the tolerance window and check that once qualified
the release stays latched even if the input returns low. Run the fallback
strap test above on D-006's extended supply grid. Keep BOR and readiness
monitoring active in the complete strapped release test, and qualify the
lever path separately at the 2.65 V design floor.

In cocotb replay the measured lever qualification events in all five
clock conditions and observe the asynchronous latch and driver command
against simulator elapsed time. Include the strapped sag traces with
power-good held valid and with an earlier monitor trip. Combine the actual
command delay with the D-003 switch-off and worst-case winding waveform to
check the full profile from the leading rising trip. Restore the clocks
and inject low bounces shorter than
10 ms and stale start/hold commands. Verify the inhibit remains set until
a new qualified low follows a qualified high and all the start conditions
have been met. With both clocks gated in standby, verify that
a high can qualify and a valid new press can wake the timing domains.

**Common-reference regression.** With the watchdog trim frozen, force the
main core output and main local rail separately and together. Include a
slow drift that lengthens the main period by 10 %, a stopped main clock,
and collapse before start and during hold. Sweep both sides of each
power-good trip. With power-good valid and the main terminal count
suppressed, a target run must inhibit at 266–294 s and winding current
must reach ≤ 0.10 mA by 294.10 s. Measure elapsed simulator time from
the original start. If that 10 % period increase reaches the watchdog,
release can take 280 × 1.10 + 0.10 = 308.10 s, beyond the 300 s ceiling.
Test a power-good trip just before watchdog expiry and check the latch. The
earlier release path wins. Observe the watchdog oscillator and counter
independently in ngspice so an early monitor trip cannot conceal coupling.
Replay the measured periods and trip events in cocotb. Run at 4.5 and
5.5 V and through the degraded band, with the main domain powered down
as an additional isolation check.

In ngspice sweep the independent oscillator with fixed per-die trim over
MOS, resistor and MIM corners, temperature and mismatch. Use each sample’s measured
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
