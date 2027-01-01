# D-003: Hold-down driver

Status: proposed

Covers target-table row 5 (hold-down output).

## Context

A pop-up toaster holds the carriage down with a solenoid while toasting and
releases it when the time is out (or the lever is lifted). The chip must sink
the solenoid's hold current for the whole toast. The pre-ratification table
fixed the shape — a low-side driver, ≥ 50 mA target, ≥ 150 mA stretch, for a
"holding solenoid or an external transistor" — but not the device class, the
voltage bound, or the coil-clamp requirement.

## Options considered

1. **Low-side NMOS driver (6 V device class), on-chip, driving the solenoid
   directly** at the ≥ 50 mA target. The PDK's 6 V devices exist for exactly
   this kind of load (the gf180mcu spice model family is titled "0.18um
   3.3v/6v High Voltage MCU Process"; the specific output device's rating is
   confirmed from its PDK documentation at design time — see Verification).
2. **LED-class output + external transistor** (what the comparison part
   does: its pins sink or source tens of milliamps at most — absolute
   -maximum output current 20 mA — and its application circuit uses an
   external 8050 NPN with a 1N4148 clamp to drive the relay coil). Minimal
   chip risk, but makes the external transistor mandatory even at the target
   current, and an on-chip ≥ 50 mA sink is exactly the kind of integration
   this part exists to demonstrate.
3. **High-side PMOS driver.** This would put the switch between the coil
   supply and the winding. The specified DRV interface sinks winding current.

## Decision (kept, bounds made explicit)

Option 1. On-chip low-side driver on pin 2 (DRV): sinks ≥ 50 mA at
VOL ≤ 0.6 V across the `klt sim` corner grid (target); ≥ 30 mA fallback,
with the external transistor mandatory above that. Hold the ≥ 150 mA
stretch out until the chosen pad, device and board clamp pass the voltage,
pulse current and repetitive-stress checks below. The
driver is built from the PDK's 6 V device class; the selected output
device's absolute maximum is confirmed from its PDK device documentation at
design time, not from the process-family title. An external coil clamp
(flyback diode or snubber) is a board requirement, stated in the pin list
and repeated in the datasheet-to-be — the comparison part's application
circuit does the same (1N4148 across each relay coil). The device rating and
the clamp are reconciled by measurement, not assumed: at turn-off the DRV
pin settles at the coil supply plus the clamp's forward voltage, so the
release transient is checked against the device's absolute maximum in the
corner grid (Verification below).

### Load and release test

Qualify direct drive with a series R–L coil and a passive freewheel diode
across it. Use the maximum differential inductance and minimum winding
resistance over current, armature position and temperature. The common
test envelope is `Lmax/Rmin ≤ 1 ms` with initial current up to the rated
30 mA or 50 mA for the fallback or target profile, respectively. With
the low-drop clamp, a 100 Ω, 80 mH coil at 5 V draws at most 50 mA and
has a 0.8 ms time constant.
Use the following worst-case coil rails, including supply tolerance and
ripple. In both profiles `Vcoil ≤ min(VDD, coil rail cap)` at every
instant, including supply loss. The forward-drop budget is an acceptance
limit for the board clamp at the profile's full initial current and over
−10 to +85 °C. Both profiles need a component guarantee or a qualification
bounding lot variation and measurement uncertainty across that range. The
50 mA qualification must include the cold endpoint at −10 °C.

| Clamp profile | Maximum forward drop | Coil rail cap | Peak DRV at VDD = 4.5 V | Peak DRV at VDD = 5.5 V |
|---|---:|---:|---:|---:|
| Low-drop | 0.50 V | 5.20 V | 5.15 V | 5.85 V |
| Silicon | 1.00 V | 4.70 V | 5.65 V | 5.85 V |

Each peak is the bounded coil rail plus the worst clamp drop and up to
0.15 V of wiring overshoot. At the top of either rail this gives 5.85 V.
Allow up to 0.10 V for peak-voltage measurement uncertainty. The upper
bound is then 5.95 V, with 0.05 V still free below the 6.0 V board
ceiling. Lower pad or transistor operating limits take precedence.
A coil tied to 5.5 V with a 0.35 V diode drop and 0.15 V overshoot would
reach 6.00 V before uncertainty and fails this interface.

At 4.5 V the two peak excursions above VDD are 0.65 and 1.15 V. At 5.5 V
both are 0.35 V above VDD. Check DRV pad protection and current into VDD
throughout that envelope. The protection must return to GND and keep
backfeed below the row 11 leakage budget during release.

The 6.0 V figure is a board-interface ceiling derived from the DRM's DC
operating limit. Check the selected pad and device limits in addition to
that ceiling. Before admitting 150 mA, verify the clamp drop at 150 mA
through the full temperature span, winding current decay, pulse current,
and repetitive energy dissipation with the chosen pad and device limits.
At equal inductance the stretch stores nine times the target energy
(`L × I² / 2`). Both peak voltage and repetitive stress must pass.

Measure winding current in the freewheel loop. Operational zero is the
first time its magnitude falls to ≤ 0.10 mA and stays there until the next
start. Include measurement uncertainty in that upper bound. The winding
can still carry current after the DRV pin current drops to zero.
Budget ≤ 0.02 mA steady off-state current through the winding. With
nonnegative diode drop, a conservative decay envelope is
`Ioff + (Iinitial − Ioff) × exp(−t R/L)`. At 50 mA this bounds decay to
0.10 mA in 6.44 ms. D-004 retains a conservative 7.54 ms allowance, the
bound at the held-out 150 mA current with the same time constant.
For a slower coil, snubber or external transistor, qualify the actual
winding waveform, switch storage time and DRV peak together against the
D-004 budget before specifying that load.

## Rejected alternatives

- Option 2 as the only path: retained as the documented fallback (≥ 30 mA +
  external transistor) rather than the target.
- Option 3 would require a sourcing output in place of the specified sink.
- On-chip clamp: duplicates a commodity board diode and eats area at the
  stretch current (the coil's stored energy dumps into it on every release);
  the external clamp also protects the pin during board faults. Revisit only
  if board-BOM pressure demands it.

## Consistency with other groups

- Row 1 (D-005) allows 5.5 V at the IC. At that supply, direct coil drive
  needs a lower coil rail for either clamp profile. Include that board
  requirement when comparing cost and checking delivered winding current.
- Row 12 (D-006): one pin for the driver.
- Row 6 (D-004): the 50 ms cancel bound is measured to zero coil current,
  so it includes the driver's turn-off, not just the gate command.

## Sources

- gf180mcu PDK,
  <https://gf180mcu-pdk.readthedocs.io/en/latest/analog/Analog.html>
  (accessed 2026-11-19): "FAB3E Spice Model For 0.18um 3.3v/6v High Voltage
  MCU Process" — the process-family title confirming a 6 V device class
  exists in the PDK; individual device ratings live on the PDK's device and
  model subpages and are confirmed there at design time.
- PT8A2514A datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-11-19): absolute-maximum output current 20 mA; application circuit
  drives the relay coil through an external 8050 NPN with a 1N4148 clamp —
  the precedent for both the external-transistor fallback and the external
  clamp requirement.
- The GF180 reliability manual gives voltage limits for the 5 V and 6 V
  options and describes hot-carrier constraints. The 6.0 V test ceiling
  above is a board-interface limit. Check repetitive stress for the chosen
  device and pad. [Chip operating conditions, §14.1](https://github.com/google/gf180mcu-pdk/blob/de3240d7529a6970437ac3344820aaae7839f215/docs/physical_verification/design_manual/drm_14_1.rst)
  (accessed 2026-12-07).

## Verification

Driver characterization in ngspice across the `klt sim` corner grid: sink
current vs. VOL, gate-drive level, temperature. Release-transient check:
record peak V(DRV) and winding current with coil, diode, wiring
parasitics and off leakage modelled. Sweep load corners including the
largest time constant and maximum initial current. At −10 °C include
50 mA with each worst-case forward drop. Sweep VDD through 4.5 V, both
coil-rail cap crossovers and 5.5 V, then model turn-off during supply
loss. At every corner check the instantaneous coil-rail bound, modelled
peak ≤ 5.85 V, current into VDD and time to operational zero. On the
board capture the DRV peak including wiring overshoot. Record probe
bandwidth, loading and the peak-voltage uncertainty. Require measured
peak plus uncertainty ≤ 5.95 V, uncertainty ≤ 0.10 V, and compliance
with the chosen pad and device limits. Include the 6.00 V case above
as a failing control even if a raw peak reading is at the 6.0 V ceiling.
Check the pin map by LVS and the DRV pad stack by DRC and electromigration
analysis via `klt`.
