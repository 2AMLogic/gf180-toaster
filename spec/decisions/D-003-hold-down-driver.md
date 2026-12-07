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
with the external transistor mandatory above that; ≥ 150 mA stretch. The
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
30, 50 or 150 mA for the profile under test. For example, 100 Ω and 80 mH
at a 5 V coil supply give at most 50 mA and a 0.8 ms time constant.
At each supply and temperature require
`Vcoil + Vf(max at initial current) + wiring overshoot ≤ 6.0 V` at DRV,
and compliance with the selected pad and transistor operating limits.
A board sharing the 5.5 V rail has at most 0.5 V for diode drop and
overshoot together. A 1N4148-class diode (Vf up to 1.0 V at current) cannot
meet that sum: 5.5 V + 1.0 V = 6.5 V at DRV. The board clamp is therefore a
Schottky or peak-capping part with Vf (max, at the initial current and
−10 °C) ≤ 0.35 V, leaving 0.15 V for overshoot; or the coil runs from a
separately bounded rail of at most 5.0 V with a 1N4148-class clamp (5.0 V +
1.0 V = 6.0 V, no margin, so the coil rail must be lower if overshoot is
nonzero). In every case the coil supply must not exceed the chip's own VDD
(`Vcoil ≤ VDD` at the same instant, a board requirement): the 5.0 V coil
rail above is therefore allowed only with VDD at or above 5.0 V, and a
separate coil rail is otherwise tied to or below VDD. DRV carries no
VDD-referenced clamp or ESD diode; its pad protection returns to GND only,
so the freewheel excursion above VDD, which with `Vcoil ≤ VDD` is at most
the clamp Vf (max) plus overshoot, does not conduct into the supply. The
worst cases the two permitted clamp options allow are 0.35 V + 0.15 V =
0.50 V above VDD (coil on VDD, Schottky-class clamp) and 1.15 V above VDD
(separate rail with `Vcoil ≤ VDD`, 1N4148-class clamp at 1.0 V, 0.15 V wiring
overshoot). The 1.15 V case applies at any VDD, including 4.5 V, where
`Vcoil = VDD = 4.5 V` gives a 5.65 V pin peak; no minimum VDD is assumed for
the separate-rail option beyond `Vcoil ≤ VDD` and the 6.0 V peak limit. The
release sweep qualifies at the 1.15 V level, at VDD = 4.5 V and at 5.5 V, and
also at the 0.50 V level. That is a design
requirement, confirmed in the release-transient sweep by recording
the current into VDD with DRV above VDD (Verification). Such a path would
also corrupt rows 10 and 11, since a BOR event or an IDD reading on release
would then reflect coil energy. The datasheet-to-be states this as a board
requirement. The 6.0 V
figure is a board-interface ceiling taken from the DRM's DC operating limit,
not a confirmed rating of the selected output device. The device's own
absolute-maximum and repetitive-stress ratings are still confirmed at
design time (Verification). Verify pulse-current and repetitive energy
ratings at the maximum stored energy, `L × I² / 2`.

Measure winding current in the freewheel loop. Operational zero is the
first time its magnitude falls to ≤ 0.10 mA and stays there until the next
start. Include measurement uncertainty in that upper bound. The winding
can still carry current after the DRV pin current drops to zero.
Budget ≤ 0.02 mA steady off-state current through the winding. With
nonnegative diode drop, a conservative decay envelope is
`Ioff + (Iinitial − Ioff) × exp(−t R/L)`. From 150 mA to 0.10 mA this
takes at most 7.54 time constants, or 7.54 ms in the common envelope.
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

- Row 1 (D-005): a 5 V ± 10 % rail tops at 5.5 V; the binding case for the
  device rating is the release transient — coil supply plus clamp Vf, not
  the rail alone — so the transient is measured in the corner grid against
  the selected device's absolute maximum (Verification below), with the
  board clamp escalated (lower-Vf or peak-capping clamp) or the coil supply
  moved off the rail top if the margin comes out negative.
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
largest time constant and maximum initial current, with VDD at its minimum
(4.5 V) and DRV 0.50 V and 1.15 V above it (including wiring overshoot); the
pass criterion is no measurable current into VDD
through DRV (below the row 11 leakage budget) at every corner. Check the voltage limits
and time to operational zero at each corner. Layout: device rating and pin map in DRC/LVS,
electromigration check on the DRV pad stack via `klt`.
