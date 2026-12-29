# gf180-toaster

A Toaster controller on the [gf180mcu](https://github.com/google/gf180mcu-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — cocotb + Icarus and Yosys/OpenROAD on the digital side, xschem + ngspice
on the analog side.

It is the whole control side of a pop-up toaster in one chip: set the browning level, push the lever down, and the chip holds the carriage for the right time, shortens that time when the toaster is already hot, and lets go.

**Where the idea came from.** A toaster is the plainest possible demonstration of open silicon: everyone owns one, the function fits in a sentence, and the result can be put on a kitchen counter. The prompt was a post on r/nicechips, a forum where engineers share parts they admire: [a toaster controller in a DIP8, "all your toaster timing needs"](https://www.reddit.com/r/nicechips/comments/mor0ze/diodespericom_pt8a2514a_toaster_controller_ic_all/). This repo is an original design of the same kind of part, not a copy of the one in the post.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Just opened, specification phase.** Nothing is designed yet, nothing has been
taped out, and nothing has been measured.

Not being built here: anything that touches mains voltage. The low-voltage supply, the heating elements, the solenoid or its power transistor, and every safety cut-out are outside the chip and outside this repo. Extra modes (defrost, reheat, bagel) wait until the basic timer is verified. No schematic, layout or silicon exists yet.

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using gf180mcu, not just this repo.

## Target specification

The target specification and its decision records live in
[`spec/README.md`](spec/README.md) — that file is the source of truth (its
`Status:` line records ratification); the table below mirrors its
target/fallback/stretch values. Per-row verification methods are in the spec.

| Parameter | Target | Fallback | Stretch |
|---|---|---|---|
| Supply voltage | 5 V ± 10 % (4.5 V–5.5 V), external low-voltage supply. Excludes the 3.5 V peer minimum and the PT8A2511 3.9 V board (D-007) | 5 V ± 5 % (regulated rail assumed) | 3.0 V–5.5 V single rail |
| Browning time range | 20 s–240 s in 20 s steps (12 levels), set by one external resistor or potentiometer on RSET (47 kΩ–470 kΩ; a potentiometer is supported only once D-001 cites a part holding ±1 % over temperature). The [operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169) keeps the 240 s maximum. The D-007 bench records all 12 settings before ratification. Only the 240 s setting is graded for darkest usable shade, on a run timed to the shortest hold for the claimed row 3 accuracy grade (±5 % target or ±10 % fallback) | 40 s–180 s in 20 s steps (8 levels), same RSET interface, only for loads meeting the D-007 dark-shade bound | 10 s–300 s in 10 s steps (30 levels), held out until D-001's Rref drift-cancellation decision closes its decode margin (−5.33 / −2.81 pts at the 30-level edges) |
| Timing accuracy | Chip-only base time within ± 5 % of the correctly decoded setting, with compensation off, over −10 °C to +85 °C and the target supply range. Row 2 covers RSET selection errors | ± 10 % under the same conditions | ± 2 % |
| Temperature compensation | Time shortened from an external NTC (10 kΩ at 25 °C class) with the compensation strength set by one board resistor; reduction is linear in the NTC tap fraction, 0 % at or below 0.30 VDD and 50 % at or above 0.70 VDD, sampled once at start (D-002); compensation never extends the time | Reduction span 0–25 % | Proportional compensation, no quantization |
| Hold-down output | Low-side driver sinking ≥ 50 mA at VOL ≤ 0.6 V across corners, for a holding solenoid or an external transistor; external coil clamp and D-003 coil-rail cap mandatory | ≥ 30 mA sink; external transistor mandatory above that | ≥ 150 mA sink, held out pending D-003 clamp and repetitive-stress qualification |
| Cancel input | Hold released within 50 ms of LEVER_N crossing high on a qualifying cancel (zero coil current ≤ 0.10 mA on the D-003 load). Qualification and driver inhibit operate independently of both timing clocks (D-004) | Within 100 ms | Within 10 ms |
| Power-on state | Hold-down released from POR release until a valid start: a qualified lever high followed by a new qualified low, with the browning level decoded. A lever already low at power-up does not start (D-004) | — | — |
| NTC fault behaviour | Open NTC uses the selected time unless a high-side event has latched. A short or hot tap at or above the upper trip (nominally 0.85 VDD) latches maximum cut and can only advance the deadline measured from the original start. The max-time limit still applies (D-002, D-004) | — | Low/high window class readable on TEST |
| Max-time limit | Any hold ends by 1.25 × the maximum settable time (300 s for the 240 s range per the [operator ruling on #39](https://github.com/2AMLogic/gf180-toaster/issues/39#issuecomment-8068569169)). The watchdog has its own absolute reference, regulated rail, clock and counter. Main reference drift, clock stall or counter corruption cannot extend the ceiling (D-004). The browning-time row carries the D-007 bench gate | Fixed 300 s absolute ceiling | Ceiling follows the stretch range (375 s) |
| Supply-loss behaviour | Hold released at falling BOR (2.65–2.75 V). Rising recovery threshold 2.85–2.95 V, with hysteresis ≥ 150 mV per die. These three limits are conditional on joint corner and Monte Carlo qualification (D-005). Guaranteed for a fall through the trip at ≤ 2.30 mV/µs that stays below it ≥ 30 µs; a faster or shorter dip need not be detected, but never asserts DRV, and a dip that does trip latches the release. A valid start still needs a new qualified high then low after recovery (D-004, D-005) | — | — |
| Standby current (pin IDD) | ≤ 100 µA at the IC VDD pin with the lever up and driver off (external NTC divider measured separately). This row budgets idle drain only. Running pin IDD is characterized separately with no specified limit (D-005, D-007) | ≤ 250 µA | ≤ 20 µA |
| Pin count | ≤ 8 signal and supply pins, one pin list shared by DIP-8 and SOIC-8 housings (separate board footprints, D-006) | 8 pins, TEST power-on-strapped to LEVER_N | 6 pins (TEST strap removed, NC dropped) |
| AREA | ≤ 0.25 mm² core, held out pending a bottom-up floorplan (D-006) | ≤ 0.50 mm² core, held out with target | ≤ 0.10 mm² core, held out with target |

## Repo layout

```
design/        schematics (xschem)
flow/          synthesis + place-and-route (Yosys, OpenROAD)
layout/        GDS + DRC/LVS reports (klayout-tools driven)
measurements/  silicon characterization (empty until tape-out)
rtl/           Verilog sources
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
verification/  cocotb testbenches
Makefile       verification gates (make smoke, make test-unit)
WORK_LOG.md    merged PRs / closed issues (maintained by Guide)
WORK_PLAN.md   backlog snapshot from label state (maintained by Guide)
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
