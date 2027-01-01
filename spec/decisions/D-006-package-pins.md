# D-006: Package and pins

Status: proposed

Covers target-table rows 12 (pin count) and 13 (core area), and the pin list.

## Context

The pre-ratification table fixed ≤ 8 signal and supply pins but no pin list.
Every other group had to fit behind those 8 pins: the RSET interface
(D-001), the NTC divider (D-002), the driver (D-003), the lever/cancel
(D-004), power (D-005) and test access.

## Options considered

1. **8 pins, DIP-8 pin-numbering compatible** — the comparison part's
   package (lead-free DIP-8). A SOIC-class 8-pin housing can carry the same
   pin numbering and function, but not the same board footprint: the DIP-8
   drawing uses through-hole leads on a 2.54 mm pitch and SOIC-8 uses
   surface-mount pads on a 1.27 mm pitch. A board carries one footprint or
   the other.
2. **10–14 pins.** Room for a separate cancel pin, a slope-resistor pin, a
   button matrix — and outside the pre-ratification bound and the cost class
   the comparison part defined.
3. **5 pins** — the comparison family's PT8A2515 ships TO-94 and SOT23-5
   packages. Possible for a knobless timer variant; not enough for
   RSET + NTC + lever + driver + power with test access.

## Decision (kept, pin list added)

Row 12 kept: ≤ 8 signal and supply pins. Fallback: 8 pins with TEST
externally strapped to LEVER_N before power-up. Pins 5 and 6 retain
separate bonds and die pads. The stretch omits TEST and NC for a
6-pin package. The comparison family ships a 5-pin timer variant.

Pin list (source of truth for the bondpad map and LVS):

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

TEST has an internal pull-down. Open, grounded and fallback-strapped
wiring must all boot in normal mode. Factory entry requires TEST driven
high and LEVER_N held low concurrently for 10 ms after POR release.
Use nonoverlapping voltage ranges for these two entry conditions across
corners so a shared pad voltage cannot qualify both, including during
power ramps and lever transitions. TEST can drive its pad only after
factory entry.

With the fallback strap fitted and the lever open, the LEVER_N pull-up
works against the TEST pull-down and leakage on the shared node. Require
the settled voltage to exceed that sample's LEVER_N rising Schmitt trip by
at least 150 mV at every corner while power-good remains valid, including
in the degraded band down to falling BOR. Compute the margin as
`V(strap, lever open) − V(LEVER_N rising trip)`. The 150 mV is reserved
for noise after the pull and leakage tolerances. The same samples must
meet the fallback standby pin-current limit in D-005. For example, two
100 kΩ pulls at 5 V give 2.5 V with no leakage and draw 25 µA. With a
3.5 V rising trip, the margin is −1.0 V and the node cannot qualify high.

Supplies sit at the package ends (pins 1 and 8) — this spec's own choice,
for a clean bondpad map and a symmetric pinout. No convention precedent is
claimed: the comparison part assigns its supplies differently (VCC at pin
4, GND at pin 8), so the pin choice here is justified by layout
convenience, not by the incumbent's example.

## Core area (row 13)

Hold out all three row 13 budgets pending a bottom-up floorplan estimate:
≤ 0.25 mm² target, ≤ 0.50 mm² fallback and ≤ 0.10 mm² stretch. They are
planning figures for the 8-pin cost class. The estimate must account for
the main and watchdog oscillators, their separate absolute references and local
regulators, MIM capacitors and two eFuse code fields (D-001, D-004),
22-bit and 19-bit counters, one shared 10-bit ratiometric converter
for RSET and NTC (D-001, D-002), the NTC window comparator, a 6 V low-side
driver sized for ≥ 50 mA (D-003), the POR/BOR supervisor (D-005), the
always-on lever dwell filter and asynchronous release latch (D-004),
routing and whitespace.

"Core" is the bounding rectangle of all placed logic, analog blocks, eFuse
macros, driver devices and fill inside the pad ring, as reported by the
post-place-and-route `klt` area report. It excludes bondpads, the pad ring
and the seal ring, and includes unused whitespace. A bottom-up estimate
from the first block floorplans is due before layout. Record that estimate
and the supported planning figures in a decision update for engineering
review before adopting row 13. Confirm any adopted bound against the
post-place-and-route area report.

## Rejected alternatives

- Option 2: outside the pre-ratification bound and the commercial cost class.
- Option 3 as the target: drops test access or the NTC feature.

## Consistency with other groups

- The pin list is the only compatibility claim: it is common to DIP-8 and
  SOIC-8 housings. Each housing has its own board footprint (2.54 mm
  through-hole against 1.27 mm surface-mount pitch).
- Every interface decision cites this record; the count closes at 8 with one
  NC pin spare, which is also the recovery path if a later decision needs a
  ninth function — it must come back here first.

## Sources

- PT8A2514A datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-11-19): lead-free DIP-8 package; full pin configuration and
  description table (8 pins: Defrost, Reheat, Bagel, VCC, RX, OSC, CX,
  GND).
- PT8A2515 datasheet,
  <https://www.diodes.com/assets/Datasheets/PT8A2515.pdf> (accessed
  2026-11-19): TO-94 and SOT23-5 packages — the family's 5-pin timer
  variant, the credibility anchor for the 6-pin stretch.

## Verification

Check bondpad names, directions and count in LVS via `klt`. In ngspice
(`klt sim`), sweep the pull-up and pull-down strengths, both pads' leakage,
board and open-switch leakage, shared-node capacitance, lever contact
resistance, temperature (−10 °C to +85 °C), process and mismatch. Start in
the 4.75–5.25 V fallback supply range and extend the strap margin and lift
sweep through the sag band down to each sample's falling BOR. Measure the
settled lever-up voltage and the rising Schmitt trip on the same sample
with power-good valid. Check the minimum 150 mV margin and a qualified low
with the lever down. Measure pin IDD on the same samples in the fallback
operating range as in D-005. Capture the shared-node transitions and input
events during power ramps and lever press, bounce and release. With the
D-003 load connected, run D-004's strapped lift sequence and measure the
crossing, switch-off and winding current on the same corners. Measure the
factory-entry thresholds with TEST driven independently on the unstrapped
board.

Replay the corner input events in cocotb to check boot, test-entry
qualification and driver commands. Boot with TEST open, grounded and
strapped to LEVER_N. With the strap fitted, use the released-lever
power-up, valid start and lift sequence in D-004, including the stalled
main clock and supply sag. Check that TEST stays in input mode throughout
and the controller stays in normal mode. With the strap removed, check
that driving TEST high with LEVER_N high leaves the controller in normal
mode, and that the qualified factory-entry sequence enters test mode.
