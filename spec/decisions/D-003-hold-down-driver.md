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
30 mA or 50 mA for the fallback or target profile, respectively. For example, 100 Ω and 80 mH
at a 5 V coil supply give at most 50 mA and a 0.8 ms time constant.
At each supply and temperature require
`Vcoil + Vf(max at initial current) + wiring overshoot ≤ 6.0 V` at DRV,
and compliance with the selected pad and transistor operating limits.
A board sharing the 5.5 V rail has at most 0.5 V for diode drop and
overshoot together. A 1N4148-class diode (Vf up to 1.0 V at current) cannot
meet that sum: 5.5 V + 1.0 V = 6.5 V at DRV. The board clamp is therefore a
Schottky or peak-capping part with a guaranteed maximum drop of 0.35 V at
the profile's initial current over temperature, including −10 °C. Reserve
0.15 V for wiring overshoot. With a 1N4148-class clamp rated at no more than
1.0 V under those same conditions, use a coil supply bounded by
`Vcoil ≤ min(VDD, 4.85 V)` to retain the same overshoot allowance. In
either option the coil supply must stay at or below VDD at the same
instant, including during supply loss.

At VDD = 4.5 V the Schottky and silicon cases peak at 5.00 V and
5.65 V at DRV (0.50 V and 1.15 V above VDD). At VDD = 5.5 V they both
peak at 6.00 V (0.50 V above VDD), with the silicon case using a coil rail
no higher than 4.85 V. Between those endpoints the maximum silicon-clamp
excursion is `min(VDD, 4.85 V) + 1.15 V − VDD`. DRV pad protection must
return to GND and keep current into VDD below the row 11 leakage budget
over that envelope. Measure current into VDD during release because coil
energy entering the rail could corrupt the BOR and standby results.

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
largest time constant and maximum initial current. At 4.5 V test the
0.50 V and 1.15 V above-VDD excursions. At 5.5 V test a 0.50 V
excursion for each clamp option. Sweep the silicon-clamp rail limit
through the 4.85 V crossover as well. Include wiring overshoot at each
point and require DRV ≤ 6.0 V with current entering VDD through DRV below
the row 11 leakage budget at every corner. Check the voltage limits
and time to operational zero at each corner. Layout: device rating and pin map in DRC/LVS,
electromigration check on the DRV pad stack via `klt`.
