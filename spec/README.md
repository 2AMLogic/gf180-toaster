# Target specification

Status: proposed

Ratification path: this specification and the seven decision records under
`spec/decisions/` are ratified when the pull request carrying them is
reviewed and merged after two independent reviews (engineering and market)
by sessions that did not author them — at which point every `Status:` line
in this directory is flipped `proposed` → `RATIFIED` inside that same pull
request, never as a follow-up commit. Decision #39 also requires the
D-007 cold two-slice appliance qualification to pass before ratification.
Until then the values below are the working target table. Agents do not
relax a ratified value to make a result pass (CLAUDE.md).

Written 2026-11-19 from the pre-ratification README table (issue #1). Each
decision record states whether the pre-ratification value was kept or
changed, with evidence.

## Scope

One chip: the control side of a pop-up toaster — browning level set by an
external resistor, lever-latched hold-down, time shortened when the toaster
is already hot, cancel, and nothing else. Anything touching mains voltage is
outside the chip and outside this repo; the solenoid is an external
low-voltage load. Extra modes (defrost, reheat, bagel) and a microcontroller
are excluded until the basic timer, the temperature input and the hold-down
driver are verified (CLAUDE.md).

## Target table

Source of truth for every parameter. "Fallback" is the relaxed bound the
design ships with if the target proves unachievable; "Stretch" is attempted
only after the target is verified. A row marked "—" is a safety or interface
invariant with a single required value.

| # | Parameter | Target | Fallback | Stretch | Verification method |
|---|-----------|--------|----------|---------|---------------------|
| 1 | Supply voltage | 5 V ± 10 % (4.5 V–5.5 V), external low-voltage supply. Excludes the 3.5 V peer minimum and the PT8A2511 3.9 V board (D-007) | 5 V ± 5 % (regulated rail assumed) | 3.0 V–5.5 V single rail | ngspice supply grid via `klt sim`; supply-loss/BOR behaviour in cocotb |
| 2 | Browning time range | 20 s–240 s in 20 s steps (12 levels), set by one external resistor or potentiometer on RSET (47 kΩ–470 kΩ; a potentiometer is supported only once D-001 cites a part holding ±1 % over temperature). The [operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169) keeps the 240 s maximum. The D-007 bench records all 12 settings before ratification. Only the 240 s setting is graded for darkest usable shade, on a run timed to the shortest hold for the claimed row 3 accuracy grade (±5 % target or ±10 % fallback) | 40 s–180 s in 20 s steps (8 levels), same RSET interface, only for loads meeting the D-007 dark-shade bound | 10 s–300 s in 10 s steps (30 levels), held out until D-001's Rref drift-cancellation decision closes its decode margin (−5.33 / −2.81 pts at the 30-level edges) | RSET decode and count in cocotb. Sweep RSET transfer in ngspice (`klt sim`). On the cold two-slice bench, verify the measured hold and its uncertainty fit the D-007 release window, then grade all four faces from that run |
| 3 | Timing accuracy | Chip-only base time within ± 5 % of the correctly decoded setting, with compensation off, over −10 °C to +85 °C and the target supply range. Row 2 covers RSET selection errors | ± 10 % under the same conditions | ± 2 % | Calibrate once per simulated die, sweep the frozen trim over supply and temperature across MOS, resistor and MIM corners and mismatch in ngspice, then check base time with compensation disabled in cocotb (D-001) |
| 4 | Temperature compensation | Time shortened from an external NTC (10 kΩ at 25 °C class) with the compensation strength set by one board resistor; reduction is linear in the NTC tap fraction, 0 % at or below 0.30 VDD and 50 % at or above 0.70 VDD, sampled once at start (D-002); compensation never extends the time | Reduction span 0–25 % | Proportional compensation, no quantization | Sweep the D-002 reference divider over 25–75 °C and component and chip corners, plus Monte Carlo, in ngspice (`klt sim`). Verify the sampled linear law and reference times in cocotb |
| 5 | Hold-down output | Low-side driver sinking ≥ 50 mA at VOL ≤ 0.6 V across corners, for a holding solenoid or an external transistor; external coil clamp and D-003 coil-rail cap mandatory | ≥ 30 mA sink; external transistor mandatory above that | ≥ 150 mA sink, held out pending D-003 clamp and repetitive-stress qualification | Measure VOL and sink current in ngspice (`klt sim`). Sweep clamp drop, coil rail and wiring overshoot at release, including the cold 50 mA case. Check peak DRV with uncertainty against D-003 and the selected pad and device limits. Check the pad stack via `klt` |
| 6 | Cancel input | Hold released within 50 ms of LEVER_N crossing high on a qualifying cancel (zero coil current ≤ 0.10 mA on the D-003 load). Qualification and driver inhibit operate independently of both timing clocks (D-004) | Within 100 ms | Within 10 ms | Measure qualification, switch-off and winding-current decay in ngspice. In cocotb replay elapsed-time cancel and re-arm with power-good valid, main clock slowed to 512 Hz or stalled, watchdog running or stalled, and both clocks stopped. Include bounce and a lift during hold with TEST strapped to LEVER_N (D-004) |
| 7 | Power-on state | Hold-down released from POR release until a valid start: a qualified lever high followed by a new qualified low, with the browning level decoded. A lever already low at power-up does not start (D-004) | — | — | POR sequence in cocotb, including lever held low through power-up and normal-mode entry with the fallback TEST strap and lever released. Check POR threshold in ngspice (`klt sim`) |
| 8 | NTC fault behaviour | Open NTC uses the selected time unless a high-side event has latched. A short or hot tap at or above the upper trip (nominally 0.85 VDD) latches maximum cut and can only advance the deadline measured from the original start. The max-time limit still applies (D-002, D-004) | — | Low/high window class readable on TEST | Verify reference-divider and open/short margins and sweep the upper trip in ngspice (`klt sim`). In cocotb inject open, short and hot over-range at start and during hold. Verify original-start deadlines and immediate release if the maximum-cut deadline has elapsed |
| 9 | Max-time limit | Any hold ends by 1.25 × the maximum settable time (300 s for the 240 s range per the [operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169)). The watchdog has its own absolute reference, regulated rail, clock and counter. Main reference drift, clock stall or counter corruption cannot extend the ceiling (D-004). The browning-time row carries the D-007 bench gate | Fixed 300 s absolute ceiling | Ceiling follows the stretch range (375 s) | In ngspice force drift and loss of the main reference and rail while measuring watchdog time against elapsed seconds, through supply sag to the 2.65 V design floor. In cocotb replay those periods with the main counter stalled or corrupted and check inhibit, coil release and re-arm against D-004 |
| 10 | Supply-loss behaviour | Hold released at falling BOR (2.65–2.75 V). Rising recovery threshold 2.85–2.95 V, with hysteresis ≥ 150 mV per die. These three limits are conditional on joint corner and Monte Carlo qualification (D-005). Guaranteed for a fall through the trip at ≤ 2.30 mV/µs that stays below it ≥ 30 µs; a faster or shorter dip need not be detected, but never asserts DRV, and a dip that does trip latches the release. A valid start still needs a new qualified high then low after recovery (D-004, D-005) | — | — | Measure both BOR trip levels and per-die hysteresis over corners, Monte Carlo and supply ramps in ngspice (`klt sim`). In cocotb check a qualifying dip (release latched) and a short or fast unrecognized dip (no assert, no state change), BOR dip, full loss, trim reload and fresh re-arm with the lever held down through recovery (D-004, D-005) |
| 11 | Standby current (pin IDD) | ≤ 100 µA at the IC VDD pin with the lever up and driver off (external NTC divider measured separately). This row budgets idle drain only. Running pin IDD is characterized separately with no specified limit (D-005, D-007) | ≤ 250 µA | ≤ 20 µA | In ngspice measure pin 8, divider branch and board rail separately across the D-005 standby test grid, with Monte Carlo |
| 12 | Pin count | ≤ 8 signal and supply pins, one pin list shared by DIP-8 and SOIC-8 housings (separate board footprints, D-006) | 8 pins, TEST power-on-strapped to LEVER_N | 6 pins (TEST strap removed, NC dropped) | Bondpad/pin map in LVS via `klt`, fallback strap threshold margin in ngspice and pin behaviour in cocotb (D-006) |
| 13 | AREA | ≤ 0.25 mm² core, held out pending a bottom-up floorplan (D-006) | ≤ 0.50 mm² core, held out with target | ≤ 0.10 mm² core, held out with target | Estimate from first block floorplans (D-006), then confirm any adopted bound in the post-place-and-route area report via `klt` |

## Pin list (8-pin package)

| Pin | Name | Dir | Function |
|-----|------|-----|----------|
| 1 | GND | P | Ground |
| 2 | DRV | O | Hold-down low-side driver (solenoid or external transistor return); external coil clamp is a board requirement |
| 3 | RSET | I | Browning set resistor to GND, 47 kΩ–470 kΩ (D-001) |
| 4 | NTC | I | NTC from VDD to this pin; slope resistor from this pin to GND (D-002) |
| 5 | LEVER_N | I | Lever / cancel input, internal pull-up, active low (D-004) |
| 6 | TEST | I/O | Factory test entry; internal pull-down, so open and grounded are the same normal mode (D-006) |
| 7 | NC | — | Reserved, no internal connection |
| 8 | VDD | P | Supply, 4.5 V–5.5 V (D-005) |

## Cross-group reconciliations

- **Standby.** Both time bases, RSET excitation and NTC readout are gated
  with the lever up. Row 11 includes supervisor, the independent lever
  dwell filter and release latch, retention and leakage at pin 8. The
  external divider still draws board current
  (360 µA at 5 V for the D-002 reference divider; 250 µA with two 10 kΩ legs). Board standby is therefore well above the 100 µA pin figure in row 11, and any datasheet publishes both. D-005 gives the test connections.
- **Timing accuracy vs. compensation**: rows 3 and 4 are independent budgets
  — row 3 bounds the base time, row 4 may only multiply it downward (never
  extend), so compensation error cannot violate the max-time limit (row 9).
- **Driver release.** D-003 caps the coil rail at 5.20 V with a clamp
  qualified to 0.50 V forward drop, or 4.70 V with a clamp qualified to
  1.00 V. The coil rail must also stay at or below VDD throughout release. Including
  wiring overshoot, either profile budgets 5.85 V peak at DRV and leaves
  0.15 V below the 6.0 V ceiling for measurement uncertainty and margin.
  Row 6 times the winding current through freewheel decay after switch-off.
- **Supply sag vs. max-time ceiling**: row 3's accuracy holds over the
  target supply range only. Below 4.5 V down to BOR (row 10) the part is a
  specified degraded mode — outputs keep the safety semantics, but not the
  ± 5 % budget. The max-time ceiling (row 9) is a safety invariant across
  that whole band. The watchdog reference and regulator run from VDD
  independently of the main timing core (D-004). Its error budget spans
  5.5 V down to each die’s falling BOR, with a 2.65 V design floor. The
  target trip window is 266–294 s
  from start, after a valid slow 252 s run and allowing physical release
  by 294.10 s. D-004 gives the fallback and stretch windows and the tests
  for a sag, dwell and recovery above BOR.
- **Fallback strap vs. rows 6 and 11**: with the row-12 fallback strap fitted
  (TEST strapped to LEVER_N, D-004, D-006), rows 6 and 11 are held to their
  fallback bounds, not the targets in their target column: row 6 releases
  within the D-004 fallback profile (switch off ≤ 10 ms, winding ≤ 0.10 mA
  within 100 ms), and row 11 to the D-005 fallback standby limit (≤ 250 µA).
  The strapped run is measured as the row's verification method says; the
  fallback bound is not a relaxation of the unstrapped target.
- **Pin budget vs. compensation and cancel**: compensation needs exactly one
  pin (NTC; the slope resistor shares that pin to GND, D-002) and cancel
  shares LEVER_N (D-004); this is what keeps rows 4 and 6 inside the 8-pin
  target of row 12.

## Evidence status

No row has a bench behind it yet. Every row is an unmeasured target, and ratification does not change that:
the only recorded run is the harness self-check, one process corner at
2.97–3.63 V, which is not the 4.5–5.5 V rail. The first benches run on the
5 V rail. Rows 3, 4, 10 and 11 are statistical and need Monte Carlo as well
as corners (the gf180-trng precedent). Fallback ±10 % accuracy (row 3) is a
bound for the design to fall back to, not a shippable claim: it ships only
if the D-004 watchdog condition holds. Row 1's 4.5–5.5 V is narrower than
the 3.5–5.5 V of the comparison parts, so this part is not a drop-in on a
3.5 V board, and the datasheet-to-be states it. Row 1's 3.0 V stretch is
held out until row 10 has its own BOR window for that rail (D-005). Row 2's
30-level stretch is held out until D-001's separate Rref drift-cancellation
decision restores a positive decode margin at both edges.

## Verification harness mapping

Every verification method above names a concrete testbench class that the
verification harness (issue #2) hosts: cocotb testbenches (Icarus), ngspice
corner grids and Monte Carlo runs through `klt sim`, and layout checks
(DRC, LVS, EMIR, area) through `klt`.

## Decision records

| Record | Parameter group | vs. pre-ratification table |
|--------|-----------------|----------------------------|
| [D-001](decisions/D-001-timing-core.md) | Timing core (rows 2, 3) | kept, interface made explicit |
| [D-002](decisions/D-002-temperature-input.md) | Temperature input (row 4) | kept, wiring made explicit |
| [D-003](decisions/D-003-hold-down-driver.md) | Hold-down driver (row 5) | kept, bounds made explicit |
| [D-004](decisions/D-004-cancel-and-fault.md) | Cancel / fault (rows 6, 7, 8, 9, 10) | kept, safety semantics added |
| [D-005](decisions/D-005-supply.md) | Supply (rows 1, 10, 11) | kept, BOR added |
| [D-006](decisions/D-006-package-pins.md) | Package / pins / core area (rows 12, 13) | kept, pin list added |
| [D-007](decisions/D-007-comparison-basis.md) | Comparison basis | new |

## Sources

Selected primary sources cited by the decision records:

- PT8A2514A datasheet — Diodes Inc., document 12-03-0003 (PT0271-2,
  2012-03-28): <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf>
- PT8A2515 datasheet — Diodes Inc., document 2013-07-0010 (PT0272-3,
  2013-08-01): <https://www.diodes.com/assets/Datasheets/PT8A2515.pdf>
- gf180mcu PDK documentation: <https://gf180mcu-pdk.readthedocs.io/en/latest/>
  (analog device-model page:
  <https://gf180mcu-pdk.readthedocs.io/en/latest/analog/Analog.html>)
- gf180mcu PDK repository: <https://github.com/google/gf180mcu-pdk>
- Vishay NTCLE100E3 datasheet, document 29049 (D-002):
  <https://www.vishay.com/docs/29049/ntcle100.pdf>
- r/nicechips thread on the PT8A2514A (provenance of the idea, linked from
  the README):
  <https://www.reddit.com/r/nicechips/comments/mor0ze/diodespericom_pt8a2514a_toaster_controller_ic_all/>
