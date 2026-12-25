# D-007: Comparison basis

Status: proposed

New record — the pre-ratification README table had no comparison basis.
The target-spec issue (#1) asks for commercial toaster-timer parts from
current public datasheets, with the PT8A2514A family (the README's starting
point) listed first.

## Context

This part re-creates a category that exists commercially — the single-chip
toaster controller — and the market review needs to read, from primary
sources, what the incumbent parts actually do, so the target table can be
judged as competitive rather than invented. This record fixes what the
public datasheets say and where this specification deliberately departs.

## The parts

**PT8A2514A** — Diodes Inc. (Pericom lineage), "New Toaster Controller",
document 12-03-0003 (PT0271-2, 2012-03-28), lead-free DIP-8:

| Aspect | PT8A2514A (published) | gf180-toaster (this spec) |
|--------|------------------------|---------------------------|
| User interface | Button-driven: Defrost / Reheat / Bagel keys, key-scan circuit | Knob (RSET resistor) + mechanical lever latch |
| Load switch | Relay through an external 8050 NPN with a 1N4148 clamp; pins ≤ 20 mA absolute-maximum, LED-drive class | On-chip low-side driver, ≥ 50 mA at VOL ≤ 0.6 V (≥ 150 mA stretch held out). D-003 requires a Schottky-class clamp on the 5.5 V coil rail or a coil rail capped at 4.85 V with a silicon clamp, ≤ 6.0 V peak at DRV and coil L/R ≤ 1 ms |
| Time setting | External R/C oscillator (RX, CX pins), ≈ 8.192 kHz at 47 kΩ / 3.3 nF, adjustable 30 s–10 min | One external resistor (RSET), internal capacitor; 20–240 s in 20 s steps |
| Accuracy | 7808–8576 Hz about 8192 Hz gives −4.48 % to +4.92 % elapsed time for fixed count at 5 V, 47 kΩ / 3.3 nF and 0–85 °C | Proposed ± 5 % base elapsed time over −10 °C to +85 °C and 4.5–5.5 V |
| Temperature input | External NTC in the application circuit's resistor network (NTC1, R11 = 27 kΩ); effect documented at circuit level only | Proposed linear 0–50 % reduction from the tap. The D-002 reference divider gives 240 s at 25 °C and 120 s at 75 °C for a 240 s selection. An open restores the selected deadline unless a high-side event has latched maximum cut. Short and hot over-range both latch maximum cut |
| Safety | POR clears outputs. SW3 cancels and oscillator loss disables the relay. The datasheet gives no timed residual-current bound, independent hold ceiling or falling BOR limit | Proposed ≤ 50 ms cancel to winding current ≤ 0.10 mA, ≤ 300 s hold through timer faults, and bounded BOR with a fresh lever re-arm (D-004, D-005) |
| Supply | 3.5–5.5 V, ICC ≤ 500 µA running with unloaded outputs | Board rail at pin 8 must stay within 4.5–5.5 V during hold. Standby pin IDD is ≤ 100 µA. At 5 V the reference divider adds nominally 360 µA at 25 °C (D-005). |
| Modes | Defrost / Reheat / Bagel | None — excluded until the basic timer, temperature input and hold-down driver are verified (CLAUDE.md) |

**How to read the table.** Every figure in the right-hand column is a
proposed target. None has been measured, and none is a claimed edge over the
peer. For temperature compensation, cancel, power-on clear and oscillator-loss
inhibit (rows 4, 6, 7 and 9), the PT8A2514A datasheet documents the function
(an NTC in the application network, a cancel switch, POR clearing outputs,
relay disabled on oscillator loss) but publishes no compensation curve,
cancel-to-coil-current time, fresh-lever requirement or independent timeout.
The comparison is therefore of functions. The GF180 bounds are bounds this
part sets for itself, and the datasheet leaves the peer's values unstated.
For the NTC open/short disposition and the brownout thresholds and re-arm
(rows 8 and 10), the cited Diodes datasheets give no comparable
specification. The proposed
behaviour is published as a design choice, with no implied advantage
until the harness measures it.

**PT8A2515** — same family, "Simple Timer", document 2013-07-0010
(PT0272-3, 2013-08-01): 3.5–5.5 V, external R/C adjustable 30 s–20 min,
TO-94 and SOT23-5 packages. Cited as the family's low-pin-count anchor for
the 6-pin stretch (D-006).

**PT8A2511** — Diodes document 43094 Rev 3-4. The manufacturer marks the
part discontinued. Its 8-pin DIP application uses a 3.9 V controller
rail, below our 4.5 V minimum. The electrical table lists 100 µA maximum
supply current at 4.0 V with outputs floating. That condition differs
from our lever-up pin IDD measurement. A 100 µA standby target is no
basis for claiming a current advantage.

**Active discrete implementation** — TI's MSPM0C1104 is available in an
8-pin package and provides a 12-bit ADC for external taps and firmware
timing. Its 1.62–3.6 V rail needs regulation on a 5 V board. The implementation
also needs an external low-side switch and clamp. TI's active TPL5010
is a timer/watchdog component for such a design: 1.8–5.5 V and 35 nA
typical at 2.5 V. Those are component values for the companion timer.
Compare the implemented controller's total board current and release
behaviour with the corresponding complete gf180-toaster board.

## What this comparison establishes

- The category, the 8-pin cost class and the ~5 V rail are commercial
  reality, not aspirations (PT8A2514A).
- The incumbent uses an external transistor and a silicon diode. Row 5
  targets direct 50 mA drive. The board still needs the lower-drop clamp
  or separately bounded coil rail in D-003. Include those components
  when comparing BOMs.
- At 5 V and 25 °C the 100 µA pin target plus the reference divider is
  about 460 µA before other board loads. Running IDD has no budget in
  this specification. Quote its eventual result separately from standby.
- Both peer datasheets give the same oscillator band at 5 V with 47 kΩ /
  3.3 nF over 0–85 °C. At fixed count, `t/t_nom − 1 = 8192/f − 1`.
  The high frequency gives −4.48 % elapsed time and the low frequency
  gives +4.92 %. Row 3 proposes ±5 % elapsed time across the full target
  rail and temperature range, with ±10 % fallback.
- Mode functions (defrost / reheat / bagel) are a deliberate exclusion here,
  not an oversight: CLAUDE.md holds them out until the basic timer, the
  temperature input and the hold-down driver are verified.

## Cold-start browning range

Use two room-temperature slices of unfrozen plain white sandwich bread from
one loaf, one slice per slot of a two-slot pop-up toaster. Each setting is
a first-batch test. Let the toaster and sensor return to 25 ± 1 °C before
each run. The D-002 reference divider puts the sensor at the cold end of the
compensation curve. Record the slice thickness and compare both faces with
agreed light-through-dark reference photos. Test all 12 settings and record
the actual hold duration and the resulting shade. Check the darkest usable
result by the combined lower bound for the 240 s setting. The cold sensor
is not guaranteed zero shortening: D-002 allows the cut to be off by ±2
percentage points, and row 3 allows ±5 % base-time error. The shortest
permitted hold is therefore 240 × (1 − 0.02) × (1 − 0.05) = 223.44 s
(211.68 s at fallback ±10 % accuracy). The earlier 228 s assumed zero cut
on every die and is withdrawn. A load that needs more than 223.44 s to
reach the darkest usable shade fails this qualification and feeds the
range decision. At the 180 s fallback maximum the corresponding lower bound is 167.58 s
with ±5 % base accuracy (158.76 s with ±10 %). The fallback covers only
loads reaching the darkest usable shade by the applicable bound.
No appliance bench has been run. The
[operator ruling of 2026-12-25 on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169)
keeps the 240 s maximum: 12 settings and a 300 s watchdog ceiling. The
600 s option is not pursued. That choice is the operator's and is not
technically driven: the ruling states no technical discriminator, and no
analysis in these records shows a 600 s maximum to be infeasible.

**Pre-ratification gate:** run all 12 settings cold on the reference load
above and reach the darkest usable shade by 223.44 s at the 240 s setting.
The other 11 settings are recorded, with no shade pass criterion or shade
claim. The gate therefore qualifies the dark end of the range only; it does
not show that every step, the light end in particular, gives a usable or
distinct shade. The plan is the appliance-bench procedure in this section,
recorded as an append-only result. If the load needs longer, the result
feeds a new range decision that revises the D-001 setting map, D-004
watchdog limits and both target tables together; this record does not relax
the bound.

GearLab measured medium-shade cycles of 2.0–3.3 minutes (120–198 s) in
its published comparison. Its method describes tests with plain white
sandwich bread at low, medium and high settings. The time chart covers
medium shade. It supports the proposed range for that part of the scale.
Cold-start results through the dark end of the reference load are still
needed to ratify 240 s. The PT8A2514A and PT8A2515 datasheets give selectable
intervals up to 600 s and 1,200 s. Those intervals describe the timer ICs.
The #39 ruling keeps the 240 s maximum and qualifies it with the reference
load as a pre-ratification gate. The extension path, with a revised
watchdog ceiling and verification, is reached only if the load fails the
223.44 s cold-start bound.

## Sources

- PT8A2514A datasheet — Diodes Inc.,
  <https://www.diodes.com/assets/Datasheets/PT8A2514A.pdf> (accessed
  2026-12-07).
- PT8A2515 datasheet — Diodes Inc.,
  <https://www.diodes.com/assets/Datasheets/PT8A2515.pdf> (accessed
  2026-12-07).
- Diodes [PT8A2511 datasheet](https://www.diodes.com/assets/Datasheets/PT8A2511.pdf),
  document 43094 Rev 3-4 (accessed 2026-12-07).
- TI [MSPM0C1104 datasheet and part status](https://www.ti.com/product/MSPM0C1104)
  and [TPL5010 datasheet and part status](https://www.ti.com/product/TPL5010)
  (accessed 2026-12-07).
- GearLab original toaster measurements ([medium-shade time chart](https://www.techgearlab.com/topics/kitchen/best-toaster)
  and [test method](https://www.techgearlab.com/topics/kitchen/best-toaster/how-we-test),
  accessed 2026-12-07).
- r/nicechips thread that started this repo —
  <https://www.reddit.com/r/nicechips/comments/mor0ze/diodespericom_pt8a2514a_toaster_controller_ic_all/>
  (linked from the README; accessed 2026-11-19).

## Verification

Not a testable parameter row — this record is the market-review input. The
rows it grounds are verified by their own rows' methods.
